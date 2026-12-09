import json

import numpy as np
import pytest

from scripts import evaluate_shhs1_recalibrated as ev


def test_best_threshold_maximises_balanced_accuracy():
    score = np.array([1, 2, 3, 4, 5, 6], float)
    truth = np.array([0, 0, 0, 1, 1, 1], bool)
    assert ev.best_threshold(score, truth) == 4.0


def test_best_threshold_ties_take_lowest():
    # 2 et 3 séparent aussi bien les classes : le plus bas est retenu
    score = np.array([1, 2, 3, 3], float)
    truth = np.array([0, 1, 1, 1], bool)
    assert ev.best_threshold(score, truth) == 2.0


def test_best_threshold_needs_both_classes():
    with pytest.raises(ValueError, match="deux classes"):
        ev.best_threshold([1.0, 2.0], [True, True])


def synthetic(n=400, seed=0):
    rng = np.random.default_rng(seed)
    truth = rng.random(n) < 0.35
    odi = np.where(truth, rng.gamma(4, 6, n), rng.gamma(2, 3, n))
    estimated = np.where(truth, rng.normal(12, 6, n), rng.normal(6, 6, n))  # IAH estimé parfois négatif
    odi[:5] = np.nan
    return estimated, odi, truth


def test_fit_rules_ignores_missing_odi_and_is_reproducible():
    estimated, odi, truth = synthetic()
    first, second = ev.fit_rules(estimated, odi, truth), ev.fit_rules(estimated, odi, truth)
    assert first == second
    assert first["calibration_nights"] == {"all": 400, "with_odi": 395, "positive_15": int(truth.sum())}
    assert set(first) >= {"A", "B", "C"}
    json.dumps(first)  # règle sérialisable telle quelle


def test_predict_masks_nights_without_odi():
    estimated, odi, truth = synthetic()
    rules = ev.fit_rules(estimated, odi, truth)
    decisions = ev.predict(rules, estimated, odi)
    assert decisions["C"].shape == (400,)
    assert decisions["A"].shape == decisions["B"].shape == (395,)
    assert not decisions["with_odi"][:5].any()
    # B sépare mieux que le hasard sur des données où l'ODI est informatif
    ok = decisions["with_odi"]
    assert ev.balanced(truth[ok], decisions["B"]) > 0.6


def test_added_value_identical_predictors_is_zero():
    estimated, odi, truth = synthetic()
    ok = np.isfinite(odi)
    predicted = odi[ok] >= 15
    out = ev.added_value(truth[ok], predicted, predicted)
    assert out["difference_b_minus_a"] == 0.0
    assert out["difference_ci95"] == [0.0, 0.0]
    assert out["embeddings_add_value"] is False


def test_judge_reports_counts_and_verdict():
    truth = np.array([1] * 100 + [0] * 100, bool)
    predicted = truth.copy()
    out = ev.judge(truth, predicted)
    assert out["sensitivity"] == out["specificity"] == 1.0
    assert out["success_criterion"]["verdict"] == "réussi"


@pytest.mark.nsrr_lists
def test_eval_subjects_matches_frozen_list_and_is_disjoint():
    subjects, sha = ev.eval_subjects(ev.SAMPLE)
    assert len(subjects) == 800 and sha == ev.SAMPLE_SHA256
    calibration = json.loads(ev.CALIBRATION_SAMPLE.read_text(encoding="utf-8"))["subjects"]
    assert not set(subjects) & set(calibration)


def test_eval_subjects_rejects_other_file(tmp_path):
    other = tmp_path / "liste.json"
    other.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="différente"):
        ev.eval_subjects(other)


def test_unfrozen_rule_is_refused(tmp_path):
    with pytest.raises(ValueError, match="non figée"):
        ev.load_recalibrated(tmp_path / "regle.json", None)


def test_fit_refuses_existing_rule(tmp_path):
    rule = tmp_path / "regle.json"
    rule.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="un seul ajustement"):
        ev.fit(rule)


@pytest.mark.parametrize("truth", [np.array([], bool), np.ones(50, bool), np.zeros(50, bool)])
def test_judge_empty_or_single_class_is_inconclusive(truth):
    out = ev.judge(truth, truth.copy())
    assert out["bootstrap_ci95"]["valid_draws"] == 0
    assert out["success_criterion"]["verdict"].startswith("non concluant")


def test_added_value_single_class_is_not_computable():
    truth = np.ones(30, bool)
    out = ev.added_value(truth, truth.copy(), truth.copy())
    assert out == {"computable": False, "nights": 30, "embeddings_add_value": False}


def test_fmt_handles_missing_values():
    assert ev.fmt(None) == "n.c." and ev.fmt(0.5) == "0.500"


def test_auc_or_none_single_class():
    assert ev.auc_or_none(np.ones(5, bool), np.arange(5.0)) is None
    assert ev.auc_or_none(np.array([0, 1], bool), np.array([0.0, 1.0])) == 1.0
