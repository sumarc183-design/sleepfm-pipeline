"""Préparation de HMC : signaux synthétiques, aucun fichier de stades ouvert."""

import json

import numpy as np
import pytest

from scripts import prepare_hmc as ph
from src.data.extract_physionet2018 import ALL_CHANNELS
from src.data.neutral_edf import write_neutral_edf

RATE = 256


def _write(path, names, seconds=75):
    rng = np.random.default_rng(0)
    write_neutral_edf(path, {n: rng.normal(0, 40, seconds * RATE) for n in names}, RATE)


def test_signals_keep_whole_windows_and_rename(tmp_path):
    _write(tmp_path / "SN001.edf", list(ph.HMC))
    signals = ph.hmc_signals(tmp_path / "SN001.edf")
    assert set(signals) == set(ph.HMC.values())
    assert all(x.size == 2 * 30 * RATE for x in signals.values())


def test_missing_channel_is_refused(tmp_path):
    _write(tmp_path / "SN001.edf", [n for n in ph.HMC if n != "ECG"])
    with pytest.raises(ValueError, match="ECG"):
        ph.hmc_signals(tmp_path / "SN001.edf")


def test_osf_epochs_place_channels_and_leave_absent_ones_at_zero(tmp_path):
    _write(tmp_path / "SN001.edf", list(ph.HMC))
    signals = ph.hmc_signals(tmp_path / "SN001.edf")
    epochs = ph.osf_epochs(signals)
    assert epochs.shape == (2, len(ALL_CHANNELS), 30 * RATE)
    np.testing.assert_allclose(epochs[1, ALL_CHANNELS.index("C4-M1")], signals["C4-M1"][30 * RATE :], rtol=1e-5)
    for name in ("ABD", "CHEST", "AIRFLOW"):
        assert not epochs[:, ALL_CHANNELS.index(name)].any()


def test_scoring_files_are_not_listed(tmp_path):
    for name in ("SN001.edf", "SN001_sleepscoring.edf", "SN002.edf"):
        (tmp_path / name).touch()
    assert ph.subject_ids(tmp_path) == ["SN001", "SN002"]


def test_resume_refuses_other_weights_and_keeps_refusals(tmp_path):
    path = tmp_path / "nuits.json"
    assert ph.resume(path, "hmc", "a") == ({}, {})
    path.write_text(json.dumps({"cohorte": "hmc", "osf_sha256": "a", "nuits": {"SN001": {}}, "refus": {"SN002": "x"}}))
    assert ph.resume(path, "hmc", "a") == ({"SN001": {}}, {"SN002": "x"})
    with pytest.raises(SystemExit, match="Reprise refusée"):
        ph.resume(path, "hmc", "b")  # autres poids d'OSF
    with pytest.raises(SystemExit, match="Reprise refusée"):
        ph.resume(path, "dcsm", "a")  # autre cohorte


def test_a_night_is_skipped_only_if_its_files_are_unchanged(tmp_path):
    edf, cache = tmp_path / "n.edf", tmp_path / "n.npz"
    edf.write_bytes(b"signal")
    cache.write_bytes(b"embeddings")
    files = {"edf_sha256": edf, "cache_sha256": cache}
    entry = {key: ph.file_sha256(f) for key, f in files.items()}
    assert ph.unchanged(entry, files) and ph.unchanged({}, files)
    cache.write_bytes(b"autres embeddings")
    assert not ph.unchanged(entry, files)
    cache.unlink()
    assert not ph.unchanged({}, files)
