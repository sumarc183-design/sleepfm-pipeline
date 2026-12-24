"""ODI recalé à Athènes et oxymètre grand public : dégradations, plis croisés, lectures, passage à blanc."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_odi_local_consumer as ev  # noqa: E402
from src.data.cache_contract import file_sha256  # noqa: E402
from tests.test_odi_end_to_end import isolate, nsrr_group, strict_report  # noqa: E402


def test_the_trailing_mean_looks_back_only_and_needs_half_the_window():
    spo2 = np.array([90.0, 92.0, np.nan, 94.0, np.nan, np.nan, np.nan, 96.0])
    out = ev.trailing_mean(spo2, 4)
    assert out[1] == pytest.approx(91.0) and out[3] == pytest.approx(92.0)
    assert out[4] == pytest.approx(93.0) and np.isnan(out[6]) and np.isnan(out[7])


def test_each_variant_keeps_the_length_and_the_consumer_one_rounds_the_smoothed_signal():
    rng = np.random.default_rng(0)
    spo2 = 95 + rng.normal(0, 1, 600)
    for variant in ev.VARIANTS:
        assert ev.degrade(spo2, variant).shape == spo2.shape
    consumer = ev.degrade(spo2, "grand_public")
    assert np.array_equal(consumer[np.isfinite(consumer)], np.round(consumer[np.isfinite(consumer)]))
    assert np.array_equal(ev.degrade(spo2, "echantillon_4s")[4:8], np.repeat(spo2[4], 4))
    with pytest.raises(ValueError):
        ev.degrade(spo2, "autre")


def test_every_night_is_estimated_by_a_scale_learned_on_the_other_half(monkeypatch):
    rng = np.random.default_rng(1)
    raw = rng.uniform(1, 60, 40)
    ahi = raw * 1.5
    seen = []
    real_fit = ev.fit

    def spy(odi_values, ahi_values):
        seen.append(set(np.round(odi_values, 9)))
        return real_fit(odi_values, ahi_values)

    monkeypatch.setattr(ev, "fit", spy)
    out = ev.local_predictions(raw, ahi, 10, 0)
    assert np.isfinite(out).all() and len(seen) == 2 and all(len(s) == 10 for s in seen)
    assert np.array_equal(out, ev.local_predictions(raw, ahi, 10, 0))
    assert not np.array_equal(out, ev.local_predictions(raw, ahi, 10, 1))
    fixed = ev.local_predictions(raw, ahi, 10, 0, intercept_only=True)
    assert np.isfinite(fixed).all()


def test_the_readings_follow_the_interval_and_the_margin():
    assert ev.reading_local([0.01, 0.05]).startswith("Recaler")
    assert ev.reading_local([-0.01, 0.05]).startswith("Aucun gain")
    assert ev.reading_consumer([-0.03, 0.01]).startswith("L'ODI appris résiste")
    assert ev.reading_consumer([-0.08, -0.06]).startswith("Un oxymètre grand public fait perdre")
    assert ev.reading_consumer([-0.07, -0.01]).startswith("Non concluant")


def test_identical_draws_give_a_zero_gap():
    ahi = np.array([2.0, 8, 20, 40] * 10)
    gap = ev.mean_kappa_gap_ci(ahi, np.stack([ahi, ahi]), ahi)
    assert gap["gap"] == 0 and gap["ci95"] == [0.0, 0.0]


def test_the_pass_runs_to_a_completed_marker(monkeypatch, tmp_path):
    rng = np.random.default_rng(2)
    data = tmp_path / "nsrr"
    train, shhs1 = nsrr_group(data / "shhs1/spo2", "shhs1", 200001, 24, rng)
    mesa_nights, mesa = nsrr_group(data / "mesa/spo2", "mesa-sleep", 1, 24, rng)
    isolate(monkeypatch, tmp_path, ev, {"shhs1_train": train, "mesa_test": mesa_nights})
    monkeypatch.setattr(ev, "official_values", lambda path, cohort: {"shhs1": shhs1, "mesa": mesa}[cohort])
    ahi = np.array([2.0, 8, 20, 40] * 53)
    athens = tmp_path / "athenes.npz"
    np.savez(athens, **{"psgaudio/reference_ahi": ahi, "psgaudio/odi": ahi * 0.6, "psgaudio/learned": ahi * 0.7})
    monkeypatch.setattr(ev, "ATHENS", athens)
    monkeypatch.setattr(ev, "ATHENS_SHA256", file_sha256(athens))
    monkeypatch.setattr(ev, "DRAWS", 50)
    monkeypatch.setattr(ev, "SPLITS", 3)
    coef = ev.fit(np.array([ev.odi(ev.load_spo2(data / "shhs1/spo2" / f"{s}.npz")) for s in train]),
                  np.array([shhs1[int(s.split("-")[1])][0] for s in train]))  # fmt: skip
    monkeypatch.setattr(ev, "SHHS1_COEFFICIENTS", tuple(coef))
    argv = ["x", "--data", str(data), "--shhs1-csv", "absent", "--mesa-csv", "absent"]
    monkeypatch.setattr(sys, "argv", argv)
    ev.main()
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    report = strict_report(tmp_path / "rapport.json")
    assert set(report["local_recalibration_athens"]["sizes"]) == {"10", "25", "50", "100"}
    assert set(report["consumer_oximeter_mesa"]["gaps_vs_as_is"]) == set(ev.VARIANTS)
    assert report["local_recalibration_athens"]["primary"]["reading"]
    assert report["cost_per_night"]["nights"] == 20
