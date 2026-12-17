"""Répétition exploratoire de la comparaison aux outils existants, sur 100 nuits PhysioNet 2018 déjà lues.

Cinq plis croisés par patient : notre sonde et les deux témoins sont adaptés avec 10 à 80 nuits, puis comparés aux
outils non adaptés. Aucun verdict. Plan : docs/plans/Plan répétition outils existants PhysioNet 17-12.md.

    python scripts/rehearse_tools_physionet2018.py
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import compare_tools_psgaudio as ct
from scripts.compare_osf_sleepfm import SEED, scores
from scripts.staging_learning_curve_mesa import draw_nights
from src.data.cache_contract import file_sha256, write_json_atomic
from src.data.tool_predictions import TOOLS
from src.models.linear_probe import subject_folds
from src.models.paired_draws import paired_draws_diff
from src.models.probe_export import run_environment

PLAN = ROOT / "docs/plans/Plan répétition outils existants PhysioNet 17-12.md"
OUT = ROOT / "results/tools_rehearsal_physionet2018.json"
SIZES = {10: (1, 2, 3), 25: (1, 2, 3), 50: (1, 2, 3), 80: (1,)}
N_FOLDS = 5
METHODS = (ct.CANDIDATE, *ct.CONTROLS)


def load(embeddings: Path, tools: Path, subjects: list[str]) -> tuple[dict, dict]:
    """Nuits lues par le code de la comparaison PSG-Audio, qui attend les représentations OSF sous le nom `X_osf`."""
    nights, labels = {}, {}
    with tempfile.TemporaryDirectory() as folder:
        source = argparse.Namespace(embeddings=Path(folder), tools=tools)
        for subject in subjects:
            with np.load(embeddings / f"{subject}.npz") as stored:
                np.savez(
                    source.embeddings / f"{subject}.npz",
                    onset_s=stored["onset_s"],
                    epoch_idx=stored["epoch_idx"],
                    X_osf=stored["X"],
                )
                labels[subject] = stored["y"].astype(np.int8)
            nights[subject] = ct.load_night(source, subject)
    return nights, labels


def cross_predictions(nights: dict, labels: dict, subjects: list[str], method: str, size: int, seed: int) -> dict:
    """Prédiction de chaque nuit par un modèle appris sans elle, sur `size` nuits des autres plis."""
    predicted = {}
    names = np.array(subjects)
    for train_rows, test_rows in subject_folds(names, N_FOLDS, SEED):
        drawn = draw_nights(names[train_rows].tolist(), size, seed)
        test = ct.assemble(nights, labels, names[test_rows].tolist(), method)
        result = ct.fit_predict(method, ct.assemble(nights, labels, drawn, method), test)
        predicted |= {s: result[test[2][0] == s] for s in names[test_rows].tolist()}
    return predicted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/physionet2018_osf")
    parser.add_argument("--tools", type=Path, default=ROOT / "data/outils/physionet2018")
    parser.add_argument("--split", type=Path, default=ROOT / "configs/split_physionet2018.json")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Sortie existante : aucun résultat n'est écrasé")
    subjects = sorted(json.loads(args.split.read_text(encoding="utf-8"))["test"])
    plan_sha, environment = file_sha256(PLAN), run_environment(ROOT)
    nights, labels = load(args.embeddings, args.tools, subjects)
    _, y, groups = ct.assemble(nights, labels, subjects, ct.CANDIDATE)
    tools = {t: np.concatenate([nights[s]["tools"][t][labels[s] >= 0] for s in subjects]) for t in TOOLS}

    def gap(a: list[np.ndarray], b: list[np.ndarray]) -> dict:
        return paired_draws_diff(y, a, b, groups[0], n_boot=ct.N_BOOT, seed=SEED)

    by_size, began = {}, time.perf_counter()
    for size, seeds in SIZES.items():
        fitted = {}
        for method in METHODS:
            draws = [cross_predictions(nights, labels, subjects, method, size, seed) for seed in seeds]
            fitted[method] = [np.concatenate([d[s] for s in subjects]) for d in draws]
            kappas = [round(scores(y, p)["cohen_kappa"], 3) for p in fitted[method]]
            print(f"{size} nuits, {method} : κ {kappas} ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
        by_size[str(size)] = {
            "methods": {m: [scores(y, p) for p in predictions] for m, predictions in fitted.items()},
            "osf_minus_tools": {t: gap(fitted[ct.CANDIDATE], [p]) for t, p in tools.items()},
            "osf_minus_controls": {c: gap(fitted[ct.CANDIDATE], fitted[c]) for c in ct.CONTROLS},
        }
    report = {
        "kind": "tools_rehearsal_physionet2018",
        "reading": "exploratoire, nuits déjà lues, aucun verdict",
        "plan_sha256": plan_sha,
        "nights": len(subjects),
        "windows": int(len(y)),
        "folds": N_FOLDS,
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "tools": {t: scores(y, p) for t, p in tools.items()},
        "by_size": by_size,
        "environment": environment,
    }
    write_json_atomic(args.out, report)
    for t, s in report["tools"].items():
        print(f"{t} (non adapté) : κ {s['cohen_kappa']:.3f}")


if __name__ == "__main__":
    main()
