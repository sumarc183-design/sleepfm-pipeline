"""ODI appris à Athènes et Dublin : exclusions, lecture et constantes du plan, sur des données synthétiques."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_odi_external as ev  # noqa: E402
from scripts.extract_spo2_nsrr import save_night  # noqa: E402


def night(folder: Path, subject: str, hours: float) -> None:
    spo2 = np.full(int(hours * 3600), 96.0, dtype=np.float32)
    save_night(folder, subject, {"spo2": spo2, "rate": 1.0, "unit": "%"})


def test_a_night_is_excluded_for_an_unreadable_channel_or_less_than_four_hours(tmp_path):
    night(tmp_path, "long", 5)
    night(tmp_path, "short", 3)
    (tmp_path / "bad.skipped").write_text("voie absente\n", encoding="utf-8")
    assert ev.usable(tmp_path / "long.npz", tmp_path / "long.skipped") is None
    assert ev.usable(tmp_path / "short.npz", tmp_path / "short.skipped") == "moins de 4 h de SpO2 valide"
    assert ev.usable(tmp_path / "bad.npz", tmp_path / "bad.skipped") == "voie SpO2 illisible"


def test_a_night_never_extracted_stops_the_precheck(tmp_path):
    with pytest.raises(SystemExit):
        ev.usable(tmp_path / "absent.npz", tmp_path / "absent.skipped")


def test_the_reading_follows_the_interval():
    assert ev.reading([0.01, 0.05]).startswith("L'échelle apprise sur SHHS-1 améliore")
    assert ev.reading([-0.01, 0.05]) == "Aucun gain démontré à Athènes"
    assert ev.reading([-0.05, -0.01]).endswith("dégrade l'ODI à Athènes")


def test_athens_is_primary_and_both_references_are_pinned():
    assert ev.PRIMARY == "psgaudio" and ev.TRAIN == "shhs1_train"
    assert set(ev.REFERENCES) == set(ev.REFERENCES_SHA256) == {"psgaudio", "ucddb"}
    assert all(len(h) == 64 for h in ev.REFERENCES_SHA256.values())
