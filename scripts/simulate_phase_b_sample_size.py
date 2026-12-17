"""Phase B : chance d'atteindre le critère selon l'effectif, sur scores fictifs (aucune donnée de patient).

Deux lois normales d'écart-type 1, séparées selon l'AUC voulue. Deux façons de fixer le seuil : plis croisés
(chaque nuit testée une fois) ou une moitié pour apprendre, l'autre pour tester. Ordres de grandeur : la borne
basse vient d'un calcul binomial, pas du bootstrap du projet. Environ 2 min 30.
"""

import sys
from pathlib import Path

import numpy as np
from scipy.stats import binom, norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation import SUCCESS_LOWER_BOUND, best_threshold

DRAWS = 1000
SEED = 42
AUCS = (0.76, 0.85, 0.92)
# (IAH >= 15, IAH < 15) : Séoul analysés, CSEM publié, puis effectifs visés
SIZES = ((28, 25), (113, 57), (80, 80), (160, 160), (200, 200), (400, 400))


def lower_bound(correct: int, n: int) -> float:
    return binom.ppf(0.025, n, correct / n) / n


def passes(true_positive: int, positives: int, true_negative: int, negatives: int) -> bool:
    return (
        lower_bound(true_positive, positives) > SUCCESS_LOWER_BOUND
        and lower_bound(true_negative, negatives) > SUCCESS_LOWER_BOUND
    )


def threshold(positive, negative) -> float:
    truth = np.r_[np.ones(len(positive), bool), np.zeros(len(negative), bool)]
    return best_threshold(np.r_[positive, negative], truth)


def chances(auc: float, positives: int, negatives: int, rng, draws: int = DRAWS) -> tuple[float, float]:
    """Part des tirages où le critère est atteint : (plis croisés, une seule moitié testée)."""
    gap = np.sqrt(2) * norm.ppf(auc)
    crossed = half = 0
    for _ in range(draws):
        pos, neg = rng.normal(gap, 1, positives), rng.normal(0, 1, negatives)
        p1, p2 = np.split(pos, [positives // 2])
        n1, n2 = np.split(neg, [negatives // 2])
        first, second = threshold(p1, n1), threshold(p2, n2)
        tp, tn = (p2 >= first).sum(), (n2 < first).sum()
        half += passes(tp, len(p2), tn, len(n2))
        crossed += passes(tp + (p1 >= second).sum(), positives, tn + (n1 < second).sum(), negatives)
    return crossed / draws, half / draws


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    for auc in AUCS:
        for positives, negatives in SIZES:
            crossed, half = chances(auc, positives, negatives, rng)
            print(f"AUC {auc} | {positives} / {negatives} nuits | plis croisés {crossed:.0%} | une moitié {half:.0%}")
