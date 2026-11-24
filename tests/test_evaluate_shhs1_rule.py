import json

import joblib
import numpy as np
import pytest

from scripts import evaluate_shhs1_rule as ev
from src.data.cache_contract import file_sha256


def test_shhs_demography_maps_gender_coding():
    # SHHS : 1 = homme, 2 = femme ; MESA : 1 = homme, 0 = femme
    assert ev.shhs_demography({"age_s1": 60.0, "gender": 1.0, "bmi_s1": 30.0}) == [60.0, 1.0, 30.0]
    assert ev.shhs_demography({"age_s1": 60.0, "gender": 2.0, "bmi_s1": 30.0})[1] == 0.0
    assert np.isnan(ev.shhs_demography({"age_s1": 60.0, "gender": np.nan, "bmi_s1": 30.0})[1])


def test_shhs_odi_per_hour_of_sleep():
    assert ev.shhs_odi({"ndes3ph": 60.0, "slpprdp": 360.0}) == pytest.approx(10.0)
    assert np.isnan(ev.shhs_odi({"ndes3ph": 60.0, "slpprdp": 0.0}))
    assert np.isnan(ev.shhs_odi({"ndes3ph": np.nan, "slpprdp": 360.0}))


def test_proportions():
    out = ev.proportions([1, 1, 0, 0], [1, 0, 1, 0])
    assert out["sensitivity"] == 0.5 and out["specificity"] == 0.5
    assert (out["true_positive"], out["false_positive"]) == (1, 1)


def test_verdict_rules():
    good = {"sensitivity": [0.65, 0.8], "specificity": [0.61, 0.7]}
    assert ev.verdict(good, 100, 100)["verdict"] == "réussi"
    low = {"sensitivity": [0.55, 0.8], "specificity": [0.61, 0.7]}
    assert ev.verdict(low, 100, 100)["verdict"] == "échoué"
    assert ev.verdict(good, 50, 100)["verdict"] == "non concluant (effectif insuffisant)"


def test_bootstrap_primary_intervals_bracket_point_estimate():
    rng = np.random.default_rng(0)
    truth = rng.random(300) < 0.5
    estimate = np.where(truth, 25.0, 5.0) + rng.normal(0, 8, 300)
    ci = ev.bootstrap_primary(truth, estimate, ev.bootstrap_draws(300, 200, 42))
    sensitivity = ((estimate >= 15) & truth).sum() / truth.sum()
    assert ci["sensitivity"][0] <= sensitivity <= ci["sensitivity"][1]
    assert ci["valid_draws"] == 200


def test_load_rule_refuses_other_rule(tmp_path):
    path = tmp_path / "regle_mesa.json"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="différente"):
        ev.load_rule(path, "0" * 64)


def test_load_rule_checks_model_and_threshold(tmp_path):
    joblib.dump({"model": None, "threshold": 0.5}, tmp_path / "regle_mesa.joblib")
    rule = {
        "model_sha256": file_sha256(tmp_path / "regle_mesa.joblib"),
        "window_threshold": 0.5,
        "calibration": {"a": -3.0, "b": 0.8},
    }
    path = tmp_path / "regle_mesa.json"
    path.write_text(json.dumps(rule), encoding="utf-8")
    loaded = ev.load_rule(path, file_sha256(path))
    assert (loaded["threshold"], loaded["a"], loaded["b"]) == (0.5, -3.0, 0.8)
    rule["window_threshold"] = 0.6
    path.write_text(json.dumps(rule), encoding="utf-8")
    with pytest.raises(ValueError, match="Seuil"):
        ev.load_rule(path, file_sha256(path))


def test_sample_is_drawn_from_frozen_list():
    subjects, sha = ev.sample_subjects(ev.SAMPLE)
    assert len(subjects) == 1600 and len(sha) == 64


def test_sample_coverage_requires_every_night(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "expected_contract", lambda *a, **k: {"cohort": "shhs1"})
    (tmp_path / "manifest.json").write_text(json.dumps({"cohort": "shhs1"}), encoding="utf-8")
    (tmp_path / "shhs1-200001.skipped").write_text("voie absente", encoding="utf-8")
    with pytest.raises(ValueError, match="incomplète"):
        ev.check_sample_embeddings(tmp_path, ["shhs1-200001", "shhs1-200002"], {"sleepfm": "", "osf": ""})
    out = ev.check_sample_embeddings(tmp_path, ["shhs1-200001"], {"sleepfm": "", "osf": ""})
    assert out["rejected"] == {"shhs1-200001": "voie absente"} and out["done"] == []
