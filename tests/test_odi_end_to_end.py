"""Passages ODI de bout en bout (`main()`), sur des nuits fictives et dans un dossier temporaire.

Un passage unique qui échoue dans son résumé, après la réservation du marqueur, est perdu : ces essais à blanc
vérifient que `main()` va jusqu'au marqueur « completed » et à un rapport JSON strict.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_odi_calibration as calibration  # noqa: E402
from scripts import evaluate_odi_external as external  # noqa: E402
from scripts.extract_spo2_nsrr import save_night  # noqa: E402
from src.data.cache_contract import file_sha256  # noqa: E402

AHI_VALUES = (2.0, 8.0, 20.0, 40.0)


def spo2_night(ahi: float, rng: np.random.Generator, hours: float = 5.0) -> np.ndarray:
    """SpO2 à 1 Hz avec environ `ahi` désaturations de 4 points par heure."""
    signal = np.full(int(hours * 3600), 96.0, dtype=np.float32)
    slots = np.arange(60, signal.size - 120, 60)
    events = min(rng.poisson(ahi * hours), slots.size)
    for start in np.sort(rng.choice(slots, size=events, replace=False)):
        signal[start : start + 30] = 91.0
    return signal


def write_night(folder: Path, subject: str, ahi: float, rng: np.random.Generator) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    save_night(folder, subject, {"spo2": spo2_night(ahi, rng), "rate": 1.0, "unit": "%"})


def isolate(monkeypatch, tmp_path: Path, ev, nights: dict) -> None:
    """Sorties, liste de nuits et contrôles Git du script redirigés vers le dossier temporaire."""
    monkeypatch.setattr(ev, "MARKER", tmp_path / "marqueur.json")
    monkeypatch.setattr(ev, "OUT", tmp_path / "rapport.json")
    monkeypatch.setattr(ev, "PRIVATE", tmp_path / "prive" / "nuits.npz")
    monkeypatch.setattr(ev, "PLAN", Path(ev.__file__))
    monkeypatch.setattr(ev, "ignored_by_git", lambda path: True)
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ev, "run_environment", lambda root: {"code_commit": "0" * 40, "code_modified": False})
    listing = tmp_path / "nuits.json"
    listing.write_text(json.dumps(nights), encoding="utf-8")
    monkeypatch.setattr(ev, "NIGHTS", listing)
    monkeypatch.setattr(ev, "NIGHTS_SHA256", file_sha256(listing))


def nsrr_group(folder: Path, prefix: str, first: int, count: int, rng) -> tuple[list[str], dict]:
    subjects, official = [], {}
    for i in range(count):
        number, ahi = first + i, AHI_VALUES[i % len(AHI_VALUES)]
        subject = f"{prefix}-{number}" if prefix == "shhs1" else f"{prefix}-{number:04d}"
        write_night(folder, subject, ahi, rng)
        subjects.append(subject)
        official[number] = (ahi, ahi * 0.8)
    return subjects, official


def strict_report(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda c: pytest.fail(f"JSON non strict : {c}"))


def test_the_external_pass_runs_to_a_completed_marker(monkeypatch, tmp_path):
    rng = np.random.default_rng(0)
    train, official = nsrr_group(tmp_path / "nsrr/shhs1/spo2", "shhs1", 200001, 24, rng)
    isolate(monkeypatch, tmp_path, external, {"shhs1_train": train})
    monkeypatch.setattr(external, "official_values", lambda path, cohort: official)
    references, pinned = {}, {}
    for cohort, count in (("psgaudio", 24), ("ucddb", 8)):
        subjects = [f"{cohort}{i:02d}" for i in range(count)]
        ahi = np.array([AHI_VALUES[i % len(AHI_VALUES)] for i in range(count)])
        for subject, value in zip(subjects, ahi, strict=True):
            write_night(tmp_path / "external" / cohort, subject, value, rng)
        path = tmp_path / f"{cohort}_reference.npz"
        np.savez(path, subject=np.array(subjects), reference_ahi=ahi, estimated_ahi_osf=ahi * 0.7)
        references[cohort], pinned[cohort] = path, file_sha256(path)
    monkeypatch.setattr(external, "REFERENCES", references)
    monkeypatch.setattr(external, "REFERENCES_SHA256", pinned)
    argv = ["x", "--nsrr", str(tmp_path / "nsrr"), "--external", str(tmp_path / "external"), "--shhs1-csv", "absent"]
    monkeypatch.setattr(sys, "argv", argv)
    external.main()
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    report = strict_report(tmp_path / "rapport.json")
    assert set(report["centres"]) == {"psgaudio", "ucddb"}
    assert "osf_full_psg_kappa" in report["centres"]["psgaudio"]
    assert report["primary"]["reading"]
    assert (tmp_path / "prive" / "nuits.npz").exists()


def test_the_cross_cohort_pass_runs_to_a_completed_marker(monkeypatch, tmp_path):
    rng = np.random.default_rng(1)
    data = tmp_path / "nsrr"
    train, shhs1 = nsrr_group(data / "shhs1/spo2", "shhs1", 200001, 24, rng)
    test_shhs1, more = nsrr_group(data / "shhs1/spo2", "shhs1", 201001, 16, rng)
    test_mesa, mesa = nsrr_group(data / "mesa/spo2", "mesa-sleep", 1, 24, rng)
    official = {"shhs1": shhs1 | more, "mesa": mesa}
    nights = {"shhs1_train": train, "shhs1_test": test_shhs1, "mesa_test": test_mesa}
    isolate(monkeypatch, tmp_path, calibration, nights)
    monkeypatch.setattr(calibration, "official_values", lambda path, cohort: official[cohort])
    monkeypatch.setattr(sys, "argv", ["x", "--data", str(data), "--shhs1-csv", "absent", "--mesa-csv", "absent"])
    calibration.main()
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    report = strict_report(tmp_path / "rapport.json")
    assert set(report["tests"]) == {"mesa_test", "shhs1_test"}
    assert set(report["coefficients"]) == {"A0", "A2"}
    assert report["primary"]["reading"]
