"""Estimation par l'oxymètre seul dans l'application : section du rapport PDF, échelle du centre."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import oximeter_calibration as cal  # noqa: E402
from tests.test_oximeter_estimate import night, write_spo2_edf  # noqa: E402


def test_the_app_adds_the_oximeter_estimate_when_spo2_is_present(tmp_path):
    from src import centre_session
    from src.centre_report import render

    write_spo2_edf(tmp_path / "avec.edf", night(6, 20))
    write_spo2_edf(tmp_path / "sans.edf", night(6, 20), label="ECG")
    missing = tmp_path / "absente.json"
    assert centre_session.oximetry(tmp_path / "sans.edf", missing) is None
    default = centre_session.oximetry(tmp_path / "avec.edf", missing)
    assert default["interpretable"] and default["centre_nights"] is None
    odi_values = np.linspace(1, 40, 12)
    cal.write_scale(tmp_path / "echelle.json", cal.scale_record([0.0, 1.0], odi_values, odi_values))
    local = centre_session.oximetry(tmp_path / "avec.edf", tmp_path / "echelle.json")
    assert local["centre_nights"] == 12 and local["estimated_ahi"] == pytest.approx(local["odi"])
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=local).texts]
    assert any("Échelle recalée sur 12 nuits" in t for t in texts)
    assert any(f"ODI {local['odi']:.1f}" in t for t in texts)
    (tmp_path / "echelle.json").write_text("{}", encoding="utf-8")
    with pytest.raises(centre_session.UserError):
        centre_session.oximetry(tmp_path / "avec.edf", tmp_path / "echelle.json")


def test_a_short_night_is_reported_not_interpretable_in_the_pdf(tmp_path):
    from src import centre_session
    from src.centre_report import render

    write_spo2_edf(tmp_path / "courte.edf", night(2, 20))
    result = centre_session.oximetry(tmp_path / "courte.edf", tmp_path / "absente.json")
    assert not result["interpretable"] and result["odi"] is None
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=result).texts]
    assert any("non interprétable" in t for t in texts) and not any("IAH estimé" in t for t in texts)
