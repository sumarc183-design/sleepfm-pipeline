"""Montre simulée, plusieurs tirages : contrôles sur signaux et fichiers synthétiques."""

import json
import sys

import numpy as np
import pytest

from scripts import evaluate_wearable_draws as wd
from scripts import evaluate_wearable_odi as ev


def save_night(folder, subject, events_per_hour, hours=5):
    spo2 = np.full(hours * 3600, 96.0, np.float32)
    for start in np.linspace(300, len(spo2) - 300, events_per_hour * hours).astype(int):
        spo2[start : start + 25] -= 6
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / f"{subject}.npz", spo2=spo2, rate=1.0, unit="%")


def test_first_draw_is_the_published_one_and_the_others_differ(tmp_path):
    save_night(tmp_path, "n", 12)
    draws = wd.night_draws("n", tmp_path, 3)
    assert draws[0] == ev.night_odis("n", ev.load_spo2(tmp_path / "n.npz"))["A2"]
    assert len(set(draws)) == 4
    np.testing.assert_array_equal(draws, wd.night_draws("n", tmp_path, 3))


@pytest.mark.parametrize(
    ("share", "expected"),
    [(1, "ne dépend pas"), (0.95, "ne dépend pas"), (0.949, "en partie"), (0.5, "en partie"), (0.499, "favorable")],
)
def test_reading_follows_the_plan(share, expected):
    assert expected in wd.reading(share)


def lots(noise, draws=20, nights=300):
    rng = np.random.default_rng(0)
    truth, scores = {}, {}
    for group in wd.GROUPS:
        truth[group] = np.arange(nights) % 2 == 0
        scores[group] = truth[group][:, None] * 2.0 + rng.normal(0, noise, (nights, draws + 1))
    return truth, scores


def test_summary_separates_clear_and_hopeless_signals():
    clear, hopeless = wd.summarize(*lots(0.5)), wd.summarize(*lots(20))
    assert clear["draws"] == 20
    assert clear["shhs1_test"]["success_share"] == 1
    assert hopeless["shhs1_test"]["success_share"] == 0
    assert "favorable" in hopeless["reading"]
    low, high = clear["shhs1_test"]["wide_interval95"]["specificity"]
    assert low < clear["shhs1_test"]["specificity"]["median"] < high


@pytest.fixture
def study(monkeypatch, tmp_path):
    rng = np.random.default_rng(1)
    private, arrays = tmp_path / "nuits.npz", {}
    for group in wd.GROUPS:
        folder = tmp_path / "data" / group.split("_")[0] / "spo2"
        subjects = [f"{group}-{i}" for i in range(6)]
        rates = [2, 30] * 3
        for subject, rate in zip(subjects, rates, strict=True):
            save_night(folder, subject, rate)
        arrays[f"{group}/subject"] = np.array(subjects)
        arrays[f"{group}/ahi_a0h3"] = np.array(rates) + rng.uniform(0, 1, 6)
        arrays[f"{group}/A2"] = np.array([wd.night_draws(s, folder, 0)[0] for s in subjects])
    np.savez(private, **arrays)
    published = tmp_path / "faisabilite.json"
    published.write_text(json.dumps({"private_sha256": ev.file_sha256(private)}), encoding="utf-8")
    monkeypatch.setattr(ev, "PRIVATE", private)
    monkeypatch.setattr(ev, "OUT", published)
    monkeypatch.setattr(wd, "OUT", tmp_path / "out.json")
    monkeypatch.setattr(wd, "MARKER", tmp_path / "marker.json")
    monkeypatch.setattr(wd, "DRAWS", 3)
    monkeypatch.setattr(wd, "uncommitted", lambda paths: [])
    monkeypatch.setattr(sys, "argv", ["x", "--data", str(tmp_path / "data"), "--workers", "1"])
    return tmp_path, arrays


def test_single_pass_publishes_aggregates_only(study):
    wd.main()
    text = wd.OUT.read_text(encoding="utf-8")
    assert json.loads(text)["draws"] == 3
    assert "shhs1_test-" not in text
    assert json.loads(wd.MARKER.read_text(encoding="utf-8"))["state"] == "completed"
    with pytest.raises(SystemExit, match="un seul passage"):
        wd.main()


def test_stops_when_the_published_draw_is_not_reproduced(study):
    root, arrays = study
    arrays["mesa_test/A2"] = arrays["mesa_test/A2"] + 1
    np.savez(ev.PRIVATE, **arrays)
    with pytest.raises(SystemExit, match="différent"):
        wd.main()
    ev.OUT.write_text(json.dumps({"private_sha256": ev.file_sha256(ev.PRIVATE)}), encoding="utf-8")
    with pytest.raises(ValueError, match="identique"):
        wd.main()
    assert not wd.OUT.exists()
    assert json.loads(wd.MARKER.read_text(encoding="utf-8"))["state"] == "failed"
