import json

import numpy as np

from scripts import evaluate_shhs1_recalibrated as ev
from scripts import report_ahi


def synthetic_report(computable=True):
    rng = np.random.default_rng(0)
    truth = rng.random(300) < 0.35
    c = truth ^ (rng.random(300) < 0.3)
    b = truth ^ (rng.random(300) < 0.1)
    a = truth ^ (rng.random(300) < 0.12)
    return {
        "kind": report_ahi.RECALIBRATED_KIND,
        "nights": {"sample": 800, "evaluated": 300, "with_odi": 300, "positive_15": int(truth.sum()), "excluded": 500},
        "thresholds": {"C": 2.597, "A": 11.538, "B": 0.358},
        "C_recalibrated_threshold": ev.judge(truth, c),
        "B_embeddings_and_odi": ev.judge(truth, b),
        "A_odi_alone": ev.judge(truth, a),
        "B_versus_A": ev.added_value(truth, b, a) if computable else ev.added_value(np.ones(5, bool), b[:5], a[:5]),
        "secondary_reading": {"auc_C_estimated_ahi": 0.71, "auc_A_odi": 0.95, "auc_B_probability": 0.96},
    }


def test_recalibrated_report_shows_three_verdicts_and_gain(tmp_path):
    path = tmp_path / "shhs1_recalibree.json"
    path.write_text(json.dumps(synthetic_report()), encoding="utf-8")
    text = report_ahi.render(path)
    assert text.startswith("# Seuil recalé et ODI")
    for label in ("C : seuil recalé", "B : embeddings et ODI", "A : ODI seul"):
        assert label in text
    assert "IAH estimé ≥ 2.60" in text and "ODI ≥ 11.54" in text
    assert "Apport des embeddings" in text
    assert "seconde lecture" in text.lower() and "0.95" in text
    assert "shhs1-" not in text  # aucun identifiant de nuit


def test_recalibrated_report_when_gain_not_computable(tmp_path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps(synthetic_report(computable=False)), encoding="utf-8")
    assert "non calculable" in report_ahi.render(path)


def test_recalibrated_report_tolerates_missing_blocks(tmp_path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps({"kind": report_ahi.RECALIBRATED_KIND}), encoding="utf-8")
    text = report_ahi.render(path)
    assert report_ahi.NOT_COMPUTED in text and "non calculable" in text


def test_negative_interval_stays_readable():
    assert report_ahi.ci([-0.007, 0.014], percent=False) == " [-0.01 ; 0.01]"
    assert report_ahi.ci([0.66, 0.77]) == " [66 ; 77]"
