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
    source, edf, cache = tmp_path / "s.edf", tmp_path / "n.edf", tmp_path / "n.npz"
    source.write_bytes(b"source")
    edf.write_bytes(b"signal")
    cache.write_bytes(b"embeddings")
    files = dict(zip(ph.FILE_KEYS, (source, edf, cache), strict=True))
    entry = {key: ph.file_sha256(f) for key, f in files.items()}
    assert ph.unchanged(entry, files)
    assert not ph.unchanged({}, files)  # sans empreinte : rien n'est prouvé
    assert not ph.unchanged({k: v for k, v in entry.items() if k != "source_sha256"}, files)
    source.write_bytes(b"source remplacee sous le meme nom")
    assert not ph.unchanged(entry, files)
    source.write_bytes(b"source")
    cache.write_bytes(b"autres embeddings")
    assert not ph.unchanged(entry, files)
    cache.unlink()
    assert not ph.unchanged(entry, files)


def test_old_caches_without_hashes_stop_the_resume_unless_rebuild_is_asked():
    nights = {"SN001": {key: "x" for key in ph.FILE_KEYS}, "SN002": {"edf_sha256": "x", "cache_sha256": "y"}}
    assert ph.unverified(nights, ["SN001", "SN002", "SN003"], ph.FILE_KEYS) == ["SN002"]
    with pytest.raises(SystemExit, match="1 nuits sans empreinte"):
        ph.check_unverified(nights, ["SN001", "SN002"], ph.FILE_KEYS, rebuild=False)
    ph.check_unverified(nights, ["SN001", "SN002"], ph.FILE_KEYS, rebuild=True)
    ph.check_unverified(nights, ["SN001"], ph.FILE_KEYS, rebuild=False)


def run_main(monkeypatch, tmp_path, fail=()):
    """`main` sur deux nuits fictives, OSF remplacé par un calcul trivial ; rend nuits.json."""
    import scripts.embed_osf_physionet2018 as embed
    import src.models.osf_vit1d as osf

    class Model:
        def eval(self):
            return self

    def signals(path):
        if path.stem in fail:
            raise ValueError("voie absente")
        return {name: np.full(60 * RATE, 1.0, np.float32) for name in ph.HMC.values()}

    monkeypatch.setattr(osf, "load_osf_backbone", lambda path: Model())
    monkeypatch.setattr(embed, "embed_night", lambda model, epochs, batch, device: (np.ones((len(epochs), 4)), []))
    monkeypatch.setattr(ph, "hmc_signals", signals)
    monkeypatch.setattr(ph, "write_neutral_edf", lambda path, data, rate: path.write_bytes(b"neutre"))
    checkpoint = tmp_path / "osf.pth"
    checkpoint.write_bytes(b"poids")
    folder = tmp_path / "rec"
    folder.mkdir(exist_ok=True)
    for subject in ("SN001", "SN002"):
        if not (folder / f"{subject}.edf").exists():
            (folder / f"{subject}.edf").write_bytes(subject.encode())
    argv = [
        "prepare_hmc",
        "--source",
        str(folder),
        "--tools",
        str(tmp_path / "outils"),
        "--embeddings",
        str(tmp_path / "emb"),
        "--osf-checkpoint",
        str(checkpoint),
    ]
    monkeypatch.setattr("sys.argv", argv)
    try:
        ph.main()
    except SystemExit:
        pass
    return json.loads((tmp_path / "outils" / "nuits.json").read_text(encoding="utf-8"))


def test_a_failure_after_a_success_removes_the_old_success_and_a_same_resume_changes_nothing(tmp_path, monkeypatch):
    first = run_main(monkeypatch, tmp_path)
    assert set(first["nuits"]) == {"SN001", "SN002"} and not first["refus"]
    assert set(first["nuits"]["SN001"]) >= set(ph.FILE_KEYS)
    cache = tmp_path / "emb" / "SN001.npz"
    stamp = cache.stat().st_mtime_ns
    assert run_main(monkeypatch, tmp_path) == first  # reprise identique : rien n'est refait
    assert cache.stat().st_mtime_ns == stamp
    (tmp_path / "rec" / "SN002.edf").write_bytes(b"source remplacee")  # la nuit est refaite, et échoue
    last = run_main(monkeypatch, tmp_path, fail=("SN002",))
    assert "SN002" in last["refus"] and "SN002" not in last["nuits"]
    assert last["nuits"]["SN001"] == first["nuits"]["SN001"]
