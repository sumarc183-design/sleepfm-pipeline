"""Stades avec l'ECG seul à La Haye (HMC) : durée de sommeil face au temps d'enregistrement, un seul passage.

Réplication, sur un second centre, de la variante ECG seul de l'étude d'Athènes du 26 décembre. Mêmes trois plis par
patient que la comparaison HMC du 17 décembre ; chaque nuit est prédite par une sonde apprise sans elle.
Plan : docs/plans/Plan stades ECG seul La Haye 26-12.md.

    python scripts/evaluate_staging_ecg_hmc.py --precheck-only   # aucun stade lu
    python scripts/evaluate_staging_ecg_hmc.py                   # passage unique, après le gel du plan
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import compare_tools_hmc as hmc  # noqa: E402
from scripts import evaluate_staging_polygraphy_psgaudio as athens  # noqa: E402
from scripts.compare_osf_sleepfm import SEED  # noqa: E402
from scripts.compare_tools_psgaudio import private_output_blocker  # noqa: E402
from scripts.embed_osf_ecg_hmc import VARIANTS, code_sha256  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.paired_draws import paired_draws_diff  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan stades ECG seul La Haye 26-12.md"
MARKER = MARKER_DIR / "stades_ecg_la_haye_26-12.json"
OUT = ROOT / "results/staging_ecg_hmc.json"
PRIVATE = ROOT / "prive/resultats/staging_ecg_hmc.npz"
FOLDS_SHA256 = "022059eae21ef3277cf01dbc19f604c84f9336e82e86080b41f89afcfb8f581e"  # plis du 17 décembre
N_NIGHTS = 151
CANDIDATE = "ecg"
METHODS = ("ecg", "complet")
SIZES = {25: (1, 2, 3, 4, 5), 50: (1, 2, 3, 4, 5), 100: (1,)}
PRIMARY_SIZE = 100
N_BOOT = 1000


def folders(embeddings: Path) -> dict[str, Path]:
    return {"complet": embeddings / "hmc", "ecg": embeddings / "hmc_ecg"}


def manifest_problems(folder: Path, subjects: list[str]) -> list[str]:
    path = folder / "nuits.json"
    if not path.exists():
        return ["ecg : manifeste absent"]
    stored = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if stored.get("variante") != "ecg" or stored.get("voies_gardees") != list(VARIANTS["ecg"]):
        problems.append("ecg : autre variante")
    if stored.get("code_sha256") != code_sha256():
        problems.append("ecg : calculé avec un autre code")
    if stored.get("refus"):
        problems.append(f"ecg : {len(stored['refus'])} nuit(s) refusée(s)")
    nights = stored.get("nuits", {})
    absent = [s for s in subjects if s not in nights]
    altered = [s for s in subjects if s in nights and nights[s].get("cache_sha256") != file_sha256(folder / f"{s}.npz")]
    if absent:
        problems.append(f"ecg : {len(absent)} nuit(s) absente(s)")
    if altered:
        problems.append(f"ecg : {len(altered)} cache(s) modifié(s)")
    return problems


def load_night(dirs: dict[str, Path], subject: str) -> dict:
    inputs, onsets = {}, None
    for method in METHODS:
        with np.load(dirs[method] / f"{subject}.npz") as stored:
            onset, epoch = stored["onset_s"], stored["epoch_idx"]
            inputs[method] = stored["X_osf"].astype(np.float32)
        if onsets is None:
            onsets, epochs = onset, epoch
        elif not (np.array_equal(onset, onsets) and np.array_equal(epoch, epochs)):
            raise ValueError(f"{method} : fenêtres différentes de embeddings/hmc")
    return {"onset": onsets, "epoch": epochs, "inputs": inputs}


def evaluate(y: np.ndarray, subjects: np.ndarray, fitted: dict, n_boot: int = N_BOOT) -> dict:
    order = sorted(set(subjects.tolist()))
    true_sleep = athens.per_night_minutes(y, subjects, order, lambda s: s > 0)
    recording = athens.per_night_minutes(y, subjects, order, lambda s: s >= 0)
    by_size = {
        str(size): {
            "methods": {m: athens.describe(y, subjects, order, fitted[m][size]) for m in METHODS},
            "kappa_ecg_minus_complet": paired_draws_diff(
                y, fitted["ecg"][size], fitted["complet"][size], subjects, n_boot=n_boot, seed=SEED
            ),
        }
        for size in SIZES
    }
    sleep = np.mean(
        [athens.per_night_minutes(p, subjects, order, lambda s: s > 0) for p in fitted[CANDIDATE][PRIMARY_SIZE]], axis=0
    )
    gap = athens.paired_mean_ci(np.abs(sleep - true_sleep), np.abs(recording - true_sleep), n_boot=n_boot)
    return {
        "primary": {
            "nights": len(order),
            "adaptation_nights": PRIMARY_SIZE,
            "ecg_abs_error_min": float(np.mean(np.abs(sleep - true_sleep))),
            "recording_time_abs_error_min": float(np.mean(np.abs(recording - true_sleep))),
            "gap_min": gap,
            "margin_min": athens.MARGIN_MIN,
            "reading": athens.verdict(gap).replace("sans EEG", "avec l'ECG seul"),
        },
        "by_size": by_size,
    }


def precheck(args) -> dict:
    dirs = folders(args.embeddings)
    subjects = sorted(p.stem for p in dirs["complet"].glob("SN*.npz"))
    problems = [] if len(subjects) == N_NIGHTS else [f"{len(subjects)} nuits, {N_NIGHTS} attendues"]
    split = hmc.folds(subjects)
    sha = hmc.folds_sha256(split)
    if sha != FOLDS_SHA256:
        problems.append(f"plis différents du 17 décembre : {sha}")
    problems += manifest_problems(dirs["ecg"], subjects)
    if not problems:
        for subject in subjects:
            try:
                load_night(dirs, subject)
            except (OSError, ValueError, KeyError) as error:
                problems.append(f"{type(error).__name__} {error}")
    if problems:
        raise SystemExit(f"{len(problems)} problème(s) :\n" + "\n".join(problems[:8]))
    manifest = file_sha256(dirs["ecg"] / "nuits.json")
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    blockers = [b for b in [athens.freeze_blocker(text, [sha, manifest])] if b]
    if uncommitted([PLAN]):
        blockers.append("plan non commité")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        blockers.append("code non commité")
    if MARKER.exists() or args.out.exists():
        blockers.append("passage déjà fait ou commencé")
    blocker = private_output_blocker(args.private, [args.out, MARKER])
    if blocker:
        blockers.append(blocker)
    return {
        "subjects": subjects,
        "folds": split,
        "sha256": sha,
        "manifest": manifest,
        "dirs": dirs,
        "environment": environment,
        "blockers": blockers,
    }


def run(args, checked: dict) -> dict:
    subjects, split, dirs = checked["subjects"], checked["folds"], checked["dirs"]
    nights = {s: load_night(dirs, s) for s in subjects}
    labels = {s: hmc.read_stages(args.annotations / f"{s}_sleepscoring.txt", len(nights[s]["onset"])) for s in subjects}
    _, y, groups = hmc.ct.assemble(nights, labels, subjects, CANDIDATE)
    fitted = {m: {size: [] for size in SIZES} for m in METHODS}
    fit_seconds = {m: {size: [] for size in SIZES} for m in METHODS}
    began = time.perf_counter()
    for size, seeds in SIZES.items():
        for seed in seeds:
            for method in METHODS:
                start = time.perf_counter()
                predicted = hmc.cross_predictions(nights, labels, split, method, size, seed)
                fit_seconds[method][size].append(time.perf_counter() - start)
                fitted[method][size].append(np.concatenate([predicted[s] for s in subjects]))
        print(f"{size} nuits : terminé ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
    args.private.parent.mkdir(parents=True, exist_ok=True)
    flat = {f"{m}_{size}_{i}": p for m, d in fitted.items() for size, ps in d.items() for i, p in enumerate(ps, 1)}
    np.savez_compressed(args.private, y=y, subject=groups[0], epoch=groups[1], **flat)
    stored = json.loads((dirs["ecg"] / "nuits.json").read_text(encoding="utf-8"))
    seconds = np.array([n["secondes"] for n in stored["nuits"].values()])
    report = {
        "kind": "staging_ecg_hmc",
        "plan_sha256": file_sha256(PLAN),
        "folds_sha256": checked["sha256"],
        "manifest_sha256": checked["manifest"],
        "nights": len(subjects),
        "windows": int(len(y)),
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "variants": {m: list(VARIANTS[m]) for m in METHODS},
        **evaluate(y, groups[0], fitted),
        "cost": {
            "representations_per_night_s": {"median": float(np.median(seconds)), "max": float(seconds.max())},
            "probe_per_cross_fit_s": {
                m: {str(n): round(float(np.median(v)), 1) for n, v in d.items()} for m, d in fit_seconds.items()
            },
        },
        "private_sha256": file_sha256(args.private),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings")
    parser.add_argument("--annotations", type=Path, default=ROOT / "data/raw/hmc/recordings")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    print(f"{len(checked['subjects'])} nuits, plis {checked['sha256']}, manifeste {checked['manifest']}")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun stade lu.")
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
