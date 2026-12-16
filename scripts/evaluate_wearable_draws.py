"""Montre simulée (A2) avec 500 tirages du bruit (plan du 16 décembre 2026, exploratoire).

Mêmes nuits, paramètres et critère que la phase A ; seul le tirage du bruit change. Un seul passage ; sortie
agrégée seulement.

    python scripts/evaluate_wearable_draws.py --precheck-only
    python scripts/evaluate_wearable_draws.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import evaluate_wearable_odi as phase_a  # noqa: E402
from src.data.ahi import AHI_CUTOFF  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import degrade, odi  # noqa: E402
from src.evaluation import SUCCESS_LOWER_BOUND, auc_or_none, best_threshold, judge  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan montre simulée plusieurs tirages 16-12.md"
MARKER = MARKER_DIR / "montre_tirages_16-12.json"
OUT = ROOT / "results/montre_tirages.json"
SCENARIO = phase_a.PRIMARY
DRAWS = 500
RESAMPLES = 2  # par tirage, pour l'intervalle élargi
GROUPS = (phase_a.TRAIN, *phase_a.TESTS)
CODE = (*phase_a.CODE, "scripts/evaluate_wearable_draws.py")
MEASURES = ("sensitivity", "specificity", "sensitivity_lower", "specificity_lower", "auc")


def draw_key(draw: int) -> str:
    """Le tirage 0 est celui de la phase A ; les autres ont chacun leur clé."""
    return SCENARIO if draw == 0 else f"{SCENARIO}/tirage-{draw}"


def night_draws(subject: str, folder: Path, draws: int) -> np.ndarray:
    """ODI de la nuit dégradée, pour le tirage publié (indice 0) puis les nouveaux."""
    spo2 = phase_a.load_spo2(folder / f"{subject}.npz")
    scenario = phase_a.SCENARIOS[SCENARIO]
    return np.array(
        [odi(degrade(spo2, scenario, phase_a.night_rng(subject, draw_key(k)))) for k in range(draws + 1)], float
    )


def read_draw(train: tuple, tests: dict) -> dict:
    """Seuil réappris sur l'apprentissage, puis lecture des lots de test ; chaque lot est (positif, ODI)."""
    threshold = best_threshold(train[1], train[0])
    out = {"threshold": threshold}
    for group, (truth, score) in tests.items():
        result = judge(truth, score >= threshold)
        out[group] = {
            "sensitivity": result["sensitivity"],
            "specificity": result["specificity"],
            "sensitivity_lower": result["success_criterion"]["sensitivity_lower"],
            "specificity_lower": result["success_criterion"]["specificity_lower"],
            "auc": auc_or_none(truth, score),
            "success": result["success_criterion"]["success"],
        }
    return out


def spread(values, published: float) -> dict:
    values = np.asarray(values, float)
    low, median, high = np.percentile(values, [2.5, 50, 97.5])
    return {
        "median": float(median),
        "p2_5": float(low),
        "p97_5": float(high),
        "published": float(published),
        "share_below_published": float((values < published).mean()),
    }


def wide_interval(train: tuple, tests: dict, rng: np.random.Generator) -> dict:
    """Sensibilité et spécificité des lots de test, sur nuits d'apprentissage et de test rééchantillonnées."""
    while True:
        rows = rng.integers(0, len(train[0]), len(train[0]))
        if train[0][rows].any() and not train[0][rows].all():
            break
    threshold = best_threshold(train[1][rows], train[0][rows])
    out = {}
    for group, (truth, score) in tests.items():
        rows = rng.integers(0, len(truth), len(truth))
        picked, positive = truth[rows], score[rows] >= threshold
        out[group] = (positive[picked].mean(), (~positive[~picked]).mean())
    return out


def reading(share: float) -> str:
    if share >= 0.95:
        return "ne dépend pas du tirage"
    return "dépend en partie du tirage" if share >= 0.5 else "le tirage publié était favorable"


def summarize(truth: dict, scores: dict) -> dict:
    """`scores[groupe]` : nuits en lignes, tirages en colonnes, le tirage publié en premier."""
    train, tests = phase_a.TRAIN, phase_a.TESTS

    def lots(k):
        return (truth[train], scores[train][:, k]), {g: (truth[g], scores[g][:, k]) for g in tests}

    count = scores[train].shape[1]
    published, *rest = (read_draw(*lots(k)) for k in range(count))
    rng = np.random.default_rng(phase_a.SEED)
    wide = [wide_interval(*lots(k), rng) for k in range(1, count) for _ in range(RESAMPLES)]
    out = {"draws": len(rest), "threshold": spread([r["threshold"] for r in rest], published["threshold"])}
    for group in tests:
        pairs = np.array([w[group] for w in wide])
        out[group] = {
            "published": published[group],
            "success_share": float(np.mean([r[group]["success"] for r in rest])),
            **{m: spread([r[group][m] for r in rest], published[group][m]) for m in MEASURES},
            "wide_interval95": {
                name: np.percentile(pairs[:, i], [2.5, 97.5]).tolist()
                for i, name in enumerate(("sensitivity", "specificity"))
            },
        }
    out["reading"] = reading(out["shhs1_test"]["success_share"])
    return out


def precheck(data: Path) -> dict:
    """Plan et code commités, fichier privé de la phase A intact, SpO2 présentes. Aucun ODI."""
    if MARKER.exists() or OUT.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if dirty := uncommitted([*CODE, PLAN.relative_to(ROOT)]):
        raise SystemExit(f"Code ou plan non commités : {dirty}")
    report = json.loads(phase_a.OUT.read_text(encoding="utf-8"))
    if file_sha256(phase_a.PRIVATE) != report["private_sha256"]:
        raise SystemExit("Fichier privé de la phase A différent de celui du rapport publié")
    with np.load(phase_a.PRIVATE) as nights:
        lots = {
            g: {
                "subjects": nights[f"{g}/subject"].tolist(),
                "ahi": nights[f"{g}/{phase_a.REFERENCE}"],
                "published": nights[f"{g}/{SCENARIO}"],
                "folder": data / g.split("_")[0] / "spo2",
            }
            for g in GROUPS
        }
    missing = sum(not (lot["folder"] / f"{s}.npz").exists() for lot in lots.values() for s in lot["subjects"])
    if missing:
        raise SystemExit(f"{missing} nuit(s) sans SpO2")
    return lots


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data/nsrr")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    lots = precheck(args.data)
    print("Précontrôle réussi :", {g: len(lot["subjects"]) for g, lot in lots.items()})
    if args.precheck_only:
        return
    environment = run_environment(ROOT)
    state = {"plan_sha256": file_sha256(PLAN), "code_commit": environment["code_commit"]}
    with single_pass(MARKER, state, OUT):
        scores = {}
        with ProcessPoolExecutor(args.workers) as pool:
            for group, lot in lots.items():
                work = partial(night_draws, folder=lot["folder"], draws=DRAWS)
                scores[group] = np.stack(list(pool.map(work, lot["subjects"], chunksize=4)))
                if not np.array_equal(scores[group][:, 0], lot["published"]):
                    raise ValueError("Le tirage publié n'est pas retrouvé à l'identique")
                print(f"{group} : {DRAWS} tirages calculés", flush=True)
        report = {
            "kind": "wearable_draws_exploratory",
            **state,
            "scenario": vars(phase_a.SCENARIOS[SCENARIO]),
            "lower_bound": SUCCESS_LOWER_BOUND,
            "nights": {g: len(lot["subjects"]) for g, lot in lots.items()},
            **summarize({g: lot["ahi"] >= AHI_CUTOFF for g, lot in lots.items()}, scores),
            "environment": environment,
        }
        write_json_atomic(OUT, report)
    print(f"Critère atteint sur SHHS-1 : {report['shhs1_test']['success_share']:.1%} ; {report['reading']}")


if __name__ == "__main__":
    main()
