"""Les outils comparés sont-ils bien installés ? Contrôle sur les 100 nuits de test PhysioNet 2018.

Ces nuits ont déjà été lues : aucun verdict entre outils. Seule question : l'ensemble SLEEPYLAND retrouve-t-il
le F1 macro moyen par nuit publié par ses auteurs (69,4 %, 994 nuits), à 5 points près ?

    python scripts/check_tools_physionet2018.py
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.cache_contract import write_json_atomic
from src.data.tool_predictions import TOOLS, night_probabilities, window_index

PUBLISHED_MACRO_F1 = 0.694  # arXiv 2506.08574, tableau 2, ligne PHYS : 69,4 ± 9,7
PUBLISHED_KAPPA = 0.679  # même article, tableau supplémentaire 7 : 0,679 ± 0,123
TOLERANCE = 0.05


def night_scores(y: np.ndarray, predicted: np.ndarray) -> tuple[float, float]:
    """F1 macro et κ d'une nuit, comme dans le code des auteurs (stades présents, vrais ou prédits)."""
    return float(f1_score(y, predicted, average="macro")), float(cohen_kappa_score(y, predicted))


def check(data: Path, labels: Path, subjects: list[str]) -> dict:
    scores = {tool: [] for tool in TOOLS}
    for subject in subjects:
        with np.load(labels / f"{subject}.npz") as stored:
            y, onsets = stored["y"], stored["onset_s"]
        probabilities = night_probabilities(data, subject)
        index = window_index(onsets, len(probabilities["yasa"]))
        for tool, p in probabilities.items():
            scores[tool].append(night_scores(y, p[index].argmax(axis=1)))
    tools = {}
    for tool, values in scores.items():
        f1, kappa = np.array(values).T
        tools[tool] = {
            "macro_f1_mean": float(f1.mean()),
            "macro_f1_sd": float(f1.std(ddof=1)),
            "kappa_mean": float(kappa.mean()),
            "kappa_sd": float(kappa.std(ddof=1)),
        }
    gap = tools["sleepyland_ensemble"]["macro_f1_mean"] - PUBLISHED_MACRO_F1
    return {
        "kind": "tools_check_physionet2018",
        "nights": len(subjects),
        "reading": "contrôle d'installation sur des nuits déjà lues, aucun verdict",
        "tools": tools,
        "published_macro_f1": PUBLISHED_MACRO_F1,
        "published_kappa": PUBLISHED_KAPPA,
        "gap_to_published": gap,
        "installed_correctly": bool(abs(gap) <= TOLERANCE),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data/outils/physionet2018")
    parser.add_argument("--labels", type=Path, default=ROOT / "embeddings/physionet2018_v2")
    parser.add_argument("--split", type=Path, default=ROOT / "configs/split_physionet2018.json")
    parser.add_argument("--out", type=Path, default=ROOT / "results/tools_check_physionet2018.json")
    args = parser.parse_args()
    report = check(args.data, args.labels, json.loads(args.split.read_text(encoding="utf-8"))["test"])
    write_json_atomic(args.out, report)
    for tool, s in report["tools"].items():
        print(f"{tool:20} F1 {s['macro_f1_mean']:.3f} ± {s['macro_f1_sd']:.3f}   κ {s['kappa_mean']:.3f}")
    print("Installation conforme" if report["installed_correctly"] else "Écart trop grand : revoir l'installation")


if __name__ == "__main__":
    main()
