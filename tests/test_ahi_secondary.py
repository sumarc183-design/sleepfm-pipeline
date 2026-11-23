"""Seconde lecture de l'IAH (20-11) : comptes, IC, AUPRC, compromis, calibration."""

import numpy as np
import pytest
from sklearn.metrics import average_precision_score

from src.data.ahi_secondary import average_precision, binary_table, clopper_pearson, secondary_reading


def test_binary_table_counts_and_ratios():
    truth = np.array([1, 1, 1, 0, 0, 0, 0], dtype=bool)
    predicted = np.array([1, 1, 0, 1, 0, 0, 0], dtype=bool)
    t = binary_table(predicted, truth)
    assert (t["true_positive"], t["false_positive"], t["false_negative"], t["true_negative"]) == (2, 1, 1, 3)
    assert t["sensitivity"] == pytest.approx(2 / 3) and t["specificity"] == pytest.approx(3 / 4)
    assert t["ppv"] == pytest.approx(2 / 3) and t["npv"] == pytest.approx(3 / 4)
    assert t["f1"] == pytest.approx(2 * 2 / (2 * 2 + 1 + 1))
    assert t["ppv_ci95"] == clopper_pearson(2, 3)


def test_empty_denominator_gives_none():
    t = binary_table(np.zeros(4, dtype=bool), np.array([1, 1, 0, 0], dtype=bool))
    assert t["ppv"] is None and t["ppv_ci95"] is None and t["f1"] == 0.0


def test_average_precision_matches_sklearn_with_ties():
    rng = np.random.default_rng(0)
    for _ in range(20):
        truth = rng.random(40) < 0.4
        truth[0], truth[1] = True, False
        score = rng.integers(0, 6, 40).astype(float)  # nombreux ex æquo
        assert average_precision(score, truth) == pytest.approx(average_precision_score(truth, score))


def test_reading_matches_plan_metrics_and_flags_constant_estimate():
    reference = np.array([2, 8, 12, 18, 25, 40, 3, 16, 33, 9], dtype=float)
    good = reference + np.array([1, -2, 4, -5, 3, -6, 0, 2, -3, 1], dtype=float)
    constant = np.full(10, 2.0)
    r = secondary_reading(reference, {"osf": good, "sleepfm": constant}, {"osf": good, "sleepfm": constant})
    truth = reference >= 15
    osf = r["models"]["osf"]
    assert osf["at_15"]["sensitivity"] == pytest.approx(((good >= 15) & truth).sum() / truth.sum())
    assert [row["estimated_cutoff"] for row in osf["tradeoff_target_15"]] == [5, 10, 15, 20, 25, 30]
    assert osf["calibration"]["line"]["slope"] > 0 and osf["auc_rate_ci95"] is not None
    assert r["models"]["sleepfm"]["calibration"]["constant_estimate"] is True
    assert r["models"]["sleepfm"]["auprc_rate"] == pytest.approx(truth.mean())
    assert "hors plan" in r["status"] and "non applicable" in r["brier"]


def test_single_class_reading_has_no_ranking_metrics():
    reference = np.array([20.0, 30.0, 40.0])
    r = secondary_reading(reference, {"osf": reference}, {"osf": reference})
    assert r["models"]["osf"]["auc_rate"] is None and r["models"]["osf"]["auc_rate_ci95"] is None


def test_calibration_reasons_and_used_draws_are_explicit():
    """Audit indépendant 8 : effectif insuffisant, estimation constante et tirages réels distingués."""
    two = secondary_reading(np.array([10.0, 20.0]), {"osf": np.array([5.0, 25.0])}, {"osf": np.array([5.0, 25.0])})
    calibration = two["models"]["osf"]["calibration"]
    assert calibration["not_computable"].startswith("effectif insuffisant") and not calibration["constant_estimate"]
    one_class = secondary_reading(np.array([20.0, 30.0, 40.0]), {"osf": np.ones(3)}, {"osf": np.ones(3)})
    assert one_class["bootstrap"]["used_draws"] == 0 and "aucun tirage" in one_class["bootstrap"]["note"]


def test_average_precision_is_fast_on_shhs_size():
    """Audit indépendant 5 : AUPRC par tri, rapide à la taille de SHHS-1."""
    import time

    rng = np.random.default_rng(1)
    truth, score = rng.random(5793) < 0.5, rng.random(5793)
    start = time.perf_counter()
    value = average_precision(score, truth)
    assert time.perf_counter() - start < 0.05
    assert value == pytest.approx(average_precision_score(truth, score))
