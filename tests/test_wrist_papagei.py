"""Pouls optique DREAMT : tranches, étiquettes et lecture, sur des données synthétiques (sans PaPaGei)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_wrist_papagei as ev  # noqa: E402
from scripts import extract_papagei_dreamt as ex  # noqa: E402


def test_a_patch_takes_the_mean_of_its_three_segments_and_drops_an_incomplete_one():
    per_segment = np.arange(7 * 2, dtype=float).reshape(7, 2)
    per_segment[4] = np.nan
    x, complete = ex.to_patches(per_segment)
    assert complete.tolist() == [True, False]  # le 7e segment, sans tranche entière, est ignoré
    assert x[0].tolist() == [2.0, 3.0] and x[1].tolist() == [0.0, 0.0]


def test_stage_classes_need_a_strict_majority_and_follow_the_clock_of_the_events():
    stages = np.array(["W"] * 30 + ["N2"] * 30 + ["N3"] * 15 + ["R"] * 15 + ["P"] * 30)
    assert ex.patch_stages(stages, 4).tolist() == [0, 1, -1, -1]
    assert ex.patch_stages(np.array(["R"] * 30), 2).tolist() == [3, -1]  # hors de la PSG : aucun stade


def test_incomplete_patches_enter_neither_the_detector_nor_the_score():
    stored = {
        "x": np.ones((3, 2)),
        "valid": np.array([True, False, True]),
        "asleep": np.array([True, True, False]),
        "event": np.array([False, True, False]),
    }
    night = ev.apnea_night(stored)
    assert len(night["x"]) == 2 and night["event"].tolist() == [False, False]


@pytest.mark.parametrize(
    ("ci", "expected"),
    [((0.01, 0.2), "fait mieux"), ((-0.1, 0.1), "aucun gain"), ((-0.3, -0.01), "moins bien")],
)
def test_reading_follows_the_plan(ci, expected):
    assert expected in ev.reading(ci)


def test_staging_kappa_reads_each_night_once_with_the_other_half():
    rng = np.random.default_rng(0)
    stages = [rng.integers(-1, 4, 200).astype(np.int8) for _ in range(6)]
    features = [np.eye(4)[np.maximum(s, 0)] + rng.normal(0, 0.05, (200, 4)) for s in stages]
    fold = np.array([0, 1, 0, 1, 0, 1])
    assert ev.staging_kappa(features, stages, fold) > 0.95
    noise = [rng.normal(size=(200, 4)) for _ in stages]
    assert abs(ev.staging_kappa(noise, stages, fold)) < 0.1


def test_the_single_pass_refuses_an_uncommitted_plan(monkeypatch, tmp_path):
    monkeypatch.setattr(ev, "MARKER", tmp_path / "marqueur.json")
    monkeypatch.setattr(ev, "OUT", tmp_path / "sortie.json")
    monkeypatch.setattr(ev, "PRIVATE", tmp_path / "prive.npz")
    monkeypatch.setattr(ev, "uncommitted", lambda paths: ["docs/plans/plan.md"])
    monkeypatch.setattr(ev, "ignored_by_git", lambda path: True)
    with pytest.raises(SystemExit, match="non commités"):
        ev.precheck()
