"""IAH estimé par l'oxymètre seul : échelle du passage du 24 décembre, ODI, lecture d'un EDF."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import estimate_ahi_oximeter as cli  # noqa: E402
from src import oximeter_estimate as ox  # noqa: E402


def night(hours: float, events_per_hour: float) -> np.ndarray:
    signal = np.full(int(hours * 3600), 96.0)
    step = int(3600 / events_per_hour) if events_per_hour else signal.size
    for start in range(120, signal.size - 60, step):
        signal[start : start + 20] = 91.0
    return signal


def write_spo2_edf(path: Path, spo2: np.ndarray, label: str = "SpO2", unit: str = "%") -> None:
    """EDF d'une seule voie à 1 Hz, enregistrements de 1 s."""
    n = spo2.size
    head = b"0".ljust(8) + b"".ljust(160) + b"01.01.01".ljust(8) + b"00.00.00".ljust(8)
    head += b"512".ljust(8) + b"".ljust(44) + str(n).encode().ljust(8) + b"1".ljust(8) + b"1".ljust(4)
    head += label.encode().ljust(16) + b"".ljust(80) + unit.encode().ljust(8) + b"0".ljust(8) + b"100".ljust(8)
    head += b"-32768".ljust(8) + b"32767".ljust(8) + b"".ljust(80) + b"1".ljust(8) + b"".ljust(32)
    digital = np.round(spo2 * 65535 / 100 - 32768).astype("<i2")
    path.write_bytes(head + digital.tobytes())


def test_the_scale_is_the_one_published_by_the_single_pass():
    report = json.loads((ROOT / ox.SOURCE).read_text(encoding="utf-8"))
    assert list(ox.COEFFICIENTS) == report["coefficients"]["A0"]


def test_the_learned_scale_raises_a_low_odi_and_never_goes_below_zero():
    assert ox.learned_ahi(20.0) > 20.0
    assert ox.learned_ahi(0.0) == 0.0
    assert np.diff([ox.learned_ahi(v) for v in (0, 5, 15, 30, 60)]).min() > 0


def test_a_night_with_twenty_desaturations_per_hour_is_moderate_to_severe():
    result = ox.estimate(night(6, 20), 1.0)
    assert result.valid_hours == pytest.approx(6.0)
    assert result.interpretable and result.evaluable_hours == pytest.approx(6.0, abs=0.05)
    assert 18 <= result.odi <= 21
    assert result.severity in ("15-30", "≥ 30")
    assert "évaluables sur 6 h 00 min de SpO2 valide" in result.warnings[0]


def cycles(hours: float, pattern: list[tuple[int, float]]) -> np.ndarray:
    one = np.concatenate([np.full(length, value) for length, value in pattern])
    return np.tile(one, int(np.ceil(hours * 3600 / one.size)))[: int(hours * 3600)]


def test_a_regular_night_of_thirty_desaturations_per_hour_is_counted():
    result = ox.estimate(cycles(8, [(105, 97.0), (15, 89.0)]), 1.0)
    assert result.interpretable and result.odi == pytest.approx(30, abs=0.5)
    assert result.severity == "≥ 30"


@pytest.mark.parametrize(
    "spo2",
    [
        cycles(320 * 120 / 3600, [(30, 97.0), (15, 89.0), (75, np.nan)]),  # aucune référence sur 120 s
        cycles(8, [(1, 96.0), (1, np.nan), (1, 95.0), (1, np.nan)]),  # jamais dix secondes d'affilée
    ],
    ids=["trouee", "alternee"],
)
def test_a_night_where_no_desaturation_can_be_seen_gives_no_class(spo2):
    result = ox.estimate(spo2, 1.0)
    assert result.valid_hours >= 4 and result.evaluable_hours == 0
    assert not result.interpretable and result.severity == ox.NOT_INTERPRETABLE
    assert np.isnan(result.odi) and np.isnan(result.estimated_ahi)


def test_a_short_night_gives_no_class_and_bad_inputs_are_refused():
    result = ox.estimate(night(2, 10), 1.0)
    assert not result.interpretable and result.severity == ox.NOT_INTERPRETABLE
    with pytest.raises(ValueError, match="Une seule voie"):
        ox.estimate(np.full((7200, 2), 96.0), 1.0)
    with pytest.raises(ValueError, match="en %"):
        ox.estimate(night(5, 10) / 100, 1.0)
    with pytest.raises(ValueError, match="valide"):
        ox.estimate(np.full(3600, 20.0), 1.0)


def test_the_command_reads_the_spo2_channel_of_an_edf(tmp_path, capsys):
    path = tmp_path / "nuit.edf"
    write_spo2_edf(path, night(5, 12))
    result = cli.main([str(path)])
    assert result["severity"] == ox.estimate(night(5, 12), 1.0).severity
    assert json.loads(capsys.readouterr().out)["odi"] == pytest.approx(result["odi"])
    write_spo2_edf(path, night(5, 12), label="Pleth")
    with pytest.raises(SystemExit, match="aucune voie SpO2 reconnue"):
        cli.main([str(path)])
    assert cli.main([str(path), "--channel", "Pleth"])["valid_hours"] == pytest.approx(5.0)


def test_the_command_reads_the_body_once_and_writes_strict_json(tmp_path, capsys, monkeypatch):
    path = tmp_path / "nuit.edf"
    write_spo2_edf(path, night(2, 10))
    calls = []
    monkeypatch.setattr(cli, "read_edf", lambda *a: calls.append(a) or ox_read(*a))
    result = cli.main([str(path)])
    assert len(calls) == 1
    assert result["odi"] is None and result["severity"] == ox.NOT_INTERPRETABLE
    assert json.loads(capsys.readouterr().out)["estimated_ahi"] is None


def ox_read(*args):
    from src.data.nsrr_signals import read_edf

    return read_edf(*args)


def test_a_constant_spo2_is_refused_not_read_as_a_night_without_apnoea():
    with pytest.raises(ValueError, match="constante"):
        ox.estimate(np.full(5 * 3600, 96.0), 1.0)


def test_isolated_valid_seconds_cannot_dilute_the_odi():
    """Cas de l'audit du 28 : 4,1 h à 20 chutes par heure, puis 4 h où une seconde sur deux manque."""
    clean = night(4.1, 20)
    assert ox.estimate(clean, 1.0).interpretable
    hashed = np.concatenate([clean, cycles(4, [(1, 96.0), (1, np.nan), (1, 95.0), (1, np.nan)])])
    result = ox.estimate(hashed, 1.0)
    assert result.evaluable_hours >= 4 and not result.interpretable
    assert result.severity == ox.NOT_INTERPRETABLE and np.isnan(result.estimated_ahi)
    assert "trop hachée" in result.warnings[-1]


def test_durations_near_the_limit_are_shown_in_exact_minutes():
    assert ox.duration_text(3 + 59.9 / 60) == "3 h 59 min"
    assert ox.duration_text(4.0) == "4 h 00 min"
    result = ox.estimate(night(3 + 59 / 60, 20), 1.0)
    assert not result.interpretable and "3 h 5" in result.warnings[0]


def test_the_command_refuses_a_constant_spo2_with_a_message(tmp_path):
    write_spo2_edf(tmp_path / "plate.edf", np.full(5 * 3600, 96.0))
    with pytest.raises(SystemExit, match="voie SpO2 refusée : signal constant"):  # même motif que l'application
        cli.main([str(tmp_path / "plate.edf")])
