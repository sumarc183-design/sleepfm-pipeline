"""Valeur ajoutée face aux outils existants : second centre, HMC (La Haye), un seul passage.

Même question et même règle que `compare_tools_psgaudio.py`, en trois plis par patient.
Plan : docs/plans/Plan réplication valeur ajoutée HMC 17-12.md.

    python scripts/compare_tools_hmc.py --precheck-only   # aucun score
    python scripts/compare_tools_hmc.py                   # passage unique, après le gel du plan
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import compare_tools_psgaudio as ct
from scripts.compare_osf_sleepfm import SEED
from scripts.staging_learning_curve_mesa import draw_nights
from src.data.cache_contract import file_sha256, write_json_atomic
from src.data.tool_predictions import TOOLS
from src.models.linear_probe import subject_folds
from src.models.probe_export import run_environment
from src.single_pass import MARKER_DIR, single_pass, uncommitted

PLAN = ROOT / "docs/plans/Plan réplication valeur ajoutée HMC 17-12.md"
MARKER = MARKER_DIR / "outils_hmc_17-12.json"
OUT = ROOT / "results/tools_comparison_hmc.json"
PRIVATE = ROOT / "prive/resultats/tools_comparison_hmc.npz"
N_NIGHTS = 151
N_FOLDS = 3
SIZES = {10: (1, 2, 3, 4, 5), 25: (1, 2, 3, 4, 5), 50: (1, 2, 3, 4, 5), 100: (1,)}
METHODS = (ct.CANDIDATE, *ct.CONTROLS)
STAGES = {f"Sleep stage {name}": i for i, name in enumerate(("W", "N1", "N2", "N3", "R"))}


def read_stages(path: Path, n_windows: int) -> np.ndarray:
    """Stade (0 à 4) de chaque fenêtre de 30 s depuis le début de l'enregistrement, -1 si elle n'est pas notée."""
    stages = np.full(n_windows, -1, dtype=np.int8)
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file, skipinitialspace=True):
            label = row["Annotation"].strip()
            if not label.startswith("Sleep stage"):
                continue  # « Lights off », « Lights on »
            onset = float(row["Recording onset"])
            if label not in STAGES or float(row["Duration"]) != 30 or onset < 0 or onset % 30:
                raise ValueError(f"Stade hors format : {label!r} à {onset} s")
            k = int(onset // 30)
            if k < n_windows:
                if stages[k] >= 0:
                    raise ValueError(f"Deux stades pour la même fenêtre, à {onset} s")
                stages[k] = STAGES[label]
    return stages


def folds(subjects: list[str]) -> list[dict[str, list[str]]]:
    names = np.array(subjects)
    return [
        {"adaptation": names[train].tolist(), "test": names[test].tolist()}
        for train, test in subject_folds(names, N_FOLDS, SEED)
    ]


def folds_sha256(split: list[dict[str, list[str]]]) -> str:
    return hashlib.sha256(json.dumps(split, sort_keys=True).encode("utf-8")).hexdigest()


def cross_predictions(nights: dict, labels: dict, split: list, method: str, size: int, seed: int) -> dict:
    """Prédiction de chaque nuit par un modèle appris sans elle, sur `size` nuits des autres plis."""
    predicted = {}
    for fold in split:
        drawn = draw_nights(fold["adaptation"], size, seed)
        test = ct.assemble(nights, labels, fold["test"], method)
        result = ct.fit_predict(method, ct.assemble(nights, labels, drawn, method), test)
        predicted |= {s: result[test[2][0] == s] for s in fold["test"]}
    return predicted


def precheck(args) -> dict:
    """Vérifie tout ce qui peut l'être sans calculer un score ; les stades ne sont lus qu'une fois le gel vérifié."""
    subjects = sorted(p.stem for p in args.embeddings.glob("SN*.npz"))
    if len(subjects) != N_NIGHTS:
        raise SystemExit(f"{len(subjects)} nuits prêtes, {N_NIGHTS} attendues")
    split = folds(subjects)
    sha, problems, names = folds_sha256(split), [], None
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    frozen = ct.freeze_blocker(text, sha)
    for subject in subjects:
        try:
            night = ct.load_night(args, subject)
            names = names or night["feature_names"]
            if names != night["feature_names"]:
                raise ValueError("caractéristiques de YASA différentes d'une nuit à l'autre")
            if frozen is None:  # avant le gel, aucune annotation n'est ouverte
                stages = read_stages(args.annotations / f"{subject}_sleepscoring.txt", len(night["onset"]))
                if not (stages >= 0).any():
                    raise ValueError("aucune fenêtre stadifiée")
        except (OSError, ValueError, KeyError) as error:
            problems.append(f"{subject} : {type(error).__name__} {error}")
    if problems:
        raise SystemExit(f"{len(problems)} nuit(s) inutilisable(s) :\n" + "\n".join(problems[:5]))
    blockers = [frozen] if frozen else []
    if uncommitted([PLAN]):
        blockers.append("plan non commité")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        blockers.append("code non commité")
    if MARKER.exists() or args.out.exists():
        blockers.append("passage déjà fait ou commencé")
    for blocker in (ct.yasa_control_blocker(), ct.private_output_blocker(args.private, [args.out, MARKER])):
        if blocker:
            blockers.append(blocker)
    return {"subjects": subjects, "folds": split, "sha256": sha, "environment": environment, "blockers": blockers}


def run(args, checked: dict) -> dict:
    subjects, split = checked["subjects"], checked["folds"]
    nights = {s: ct.load_night(args, s) for s in subjects}
    labels = {s: read_stages(args.annotations / f"{s}_sleepscoring.txt", len(nights[s]["onset"])) for s in subjects}
    _, y, groups = ct.assemble(nights, labels, subjects, ct.CANDIDATE)
    tools = {t: np.concatenate([nights[s]["tools"][t][labels[s] >= 0] for s in subjects]) for t in TOOLS}
    fitted = {method: {size: [] for size in SIZES} for method in METHODS}
    fit_seconds = {method: {size: [] for size in SIZES} for method in METHODS}
    began = time.perf_counter()
    for size, seeds in SIZES.items():
        for seed in seeds:
            for method in METHODS:
                start = time.perf_counter()
                predicted = cross_predictions(nights, labels, split, method, size, seed)
                fit_seconds[method][size].append(time.perf_counter() - start)
                fitted[method][size].append(np.concatenate([predicted[s] for s in subjects]))
        print(f"{size} nuits : terminé ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
    args.private.parent.mkdir(parents=True, exist_ok=True)
    flat = {f"{m}_{size}_{i}": p for m, d in fitted.items() for size, ps in d.items() for i, p in enumerate(ps, 1)}
    np.savez_compressed(args.private, y=y, subject=groups[0], epoch=groups[1], **tools, **flat)
    report = {
        "kind": "tools_comparison_hmc",
        "plan_sha256": file_sha256(PLAN),
        "folds_sha256": checked["sha256"],
        "nights": len(subjects),
        "night_counts": ct.night_counts(args.tools, sorted(p.stem for p in args.embeddings.glob("SN*.npz")), subjects),
        "compute_seconds": ct.compute_report(args.tools, subjects, fit_seconds),
        "folds": N_FOLDS,
        "windows": int(len(y)),
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "margin": ct.MARGIN,
        **ct.evaluate(y, groups[0], tools, fitted),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/hmc")
    parser.add_argument("--annotations", type=Path, default=ROOT / "data/raw/hmc/recordings")
    parser.add_argument("--tools", type=Path, default=ROOT / "data/outils/hmc")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    print(f"{len(checked['subjects'])} nuits, {N_FOLDS} plis, empreinte {checked['sha256']}")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun score calculé.")
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "folds_sha256": checked["sha256"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, args.out):
        report = run(args, checked)
    print(report["primary"]["reading"])


if __name__ == "__main__":
    main()
