import json

import numpy as np
import pytest
import torch
from scipy.signal import resample_poly
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from scripts import predict_centre_osf as pc
from scripts.fit_centre_osf import BACKBONE, SPLIT, fit
from scripts.predict_centre_osf import classify, example, export, load_weights, prepare
from src.centre_report import render
from src.data.cache_contract import file_sha256
from src.data.centre_edf import physical_blocks
from src.data.extract_physionet2018 import ALL_CHANNELS
from src.data.osf_physionet2018 import night_to_osf


def test_fit_reference():
    x = np.random.default_rng(42).normal(size=(30, 768))
    y = np.arange(30) % 5
    w = fit([(x[:13], y[:13]), (x[13:], y[13:])])
    scaled = StandardScaler().fit_transform(x)
    reference = Ridge().fit(scaled, np.eye(5)[y]).predict(scaled)
    np.testing.assert_allclose(x @ w[:-1] + w[-1], reference, atol=1e-8)


def test_missing_class():
    with pytest.raises(ValueError, match="absente"):
        fit([(np.ones((4, 768)), np.arange(4))])


def test_weights(tmp_path):
    p = tmp_path / "ridge.npz"
    np.savez(p, weights=np.zeros((769, 5)), split=SPLIT, backbone=BACKBONE, version=1)
    p.with_suffix(".sha256").write_text(file_sha256(p))
    assert load_weights(p).shape == (769, 5)
    p.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Empreinte"):
        load_weights(p)


def test_edf_tail(tmp_path):
    p = tmp_path / "example.edf"
    example(p)
    raw = bytearray(p.read_bytes()[:-2048])
    raw[236:244] = b"599     "
    p.write_bytes(raw)
    x, tail, warnings = prepare(p, {})
    assert warnings == []
    assert x.shape == (19, 12, 1920) and tail == 29
    assert np.abs(x).max() <= 6 and np.isfinite(x).all()
    assert not x[:, [2, 3, 7, 9]].any()
    assert np.allclose(x.mean(axis=(0, 2)), 0, atol=1e-6)
    with pytest.raises(ValueError):
        prepare(p, {"ECG": "absent"})
    raw[2304 : 2304 + 30 * 2048] = bytes(30 * 2048)
    p.write_bytes(raw)
    with pytest.raises(ValueError, match="constante"):
        prepare(p, {})


def test_warnings_must_be_accepted(tmp_path):
    p = tmp_path / "example.edf"
    example(p)
    raw = bytearray(p.read_bytes())
    raw[2304:2306] = np.array([32767], dtype="<i2").tobytes()
    p.write_bytes(raw)
    with pytest.raises(ValueError, match="bornes_atteintes.*--accept-warnings"):
        prepare(p, {})
    assert prepare(p, {}, accept_warnings=True)[2] == ["bornes_atteintes"]


def test_same_input_as_the_training_preparation(tmp_path):
    """Un EDF à 128 Hz et les mêmes signaux passés par la normalisation d'apprentissage donnent la même entrée."""
    p = tmp_path / "example.edf"
    example(p)
    x, _, _ = prepare(p, {})
    blocks = list(physical_blocks(p, {}, ["ECG"]))
    ecg = np.concatenate([b["ECG"][2] for b in blocks]).reshape(20, -1)
    epochs = np.random.default_rng(0).normal(size=(20, len(ALL_CHANNELS), 7680))
    epochs[:, ALL_CHANNELS.index("ECG")] = resample_poly(ecg, 2, 1, axis=1)
    trained, _ = night_to_osf(epochs)
    correlation = np.corrcoef(x[:, 0].ravel(), trained[:, 0].ravel())[0, 1]
    assert correlation > 0.99


def test_batch_and_invalid_embeddings():
    x = np.zeros((18, 12, 1920), dtype=np.float32)
    weights = np.zeros((769, 5))
    weights[-1, 3] = 1
    assert (classify(x, lambda b: torch.zeros(len(b), 768), weights) == 3).all()
    with pytest.raises(ValueError):
        classify(x, lambda b: torch.full((len(b), 768), float("nan")), weights)


def test_five_stages(tmp_path):
    stages = np.arange(5)
    fig = render(stages, 0, True)
    np.testing.assert_array_equal(fig.axes[0].lines[0].get_ydata(), [4, 2, 1, 0, 3, 3])
    assert [a.patches[0].get_width() for a in fig.axes[1:]] == [0.2] * 5
    out = tmp_path / "export"
    export(out, stages, 0, True, "abc", "def", ["bornes_atteintes"])
    assert (out / "rapport.pdf").read_bytes().startswith(b"%PDF")
    assert (out / "stades.csv").read_text("utf8").splitlines()[-1] == "120,150,REM,1"
    provenance = json.loads((out / "provenance.json").read_bytes())
    assert provenance["synthetic"]
    assert (provenance["source_sha256"], provenance["accepted_warnings"]) == ("def", ["bornes_atteintes"])
    with pytest.raises(FileExistsError):
        export(out, stages, 0, True, "abc", "def")


def test_two_channel_profiles_never_share_a_provenance(tmp_path):
    stages = np.arange(5)
    for name, mapping in (("a", {"EEG Fpz-Cz": "F4-M1"}), ("b", {"EEG Pz-Oz": "F4-M1"})):
        export(tmp_path / name, stages, 0, False, "abc", "def", mapping=mapping)
    first, second = (json.loads((tmp_path / n / "provenance.json").read_bytes())["mapping_sha256"] for n in "ab")
    assert first != second and first == pc.mapping_sha256({"EEG Fpz-Cz": "F4-M1"})


@pytest.mark.parametrize("changed", ["edf", "probe"])
def test_command_refuses_a_file_changed_during_reading(tmp_path, monkeypatch, changed):
    edf, probe = tmp_path / "nuit.edf", tmp_path / "sonde.npz"
    edf.write_bytes(b"avant")
    probe.write_bytes(b"sonde")
    monkeypatch.setattr(pc, "load_weights", lambda path: np.zeros((769, 5)))
    monkeypatch.setattr(pc, "CHECKPOINT", probe)
    monkeypatch.setattr(pc, "BACKBONE", pc.file_sha256(probe))
    monkeypatch.setattr(pc, "load_osf_backbone", lambda path: None)

    def prepare(path, mapping, accept):
        if changed == "edf":
            edf.write_bytes(b"apres")
        return np.zeros((2, 12, 1920), np.float32), 0, []

    def classify(series, model, weights):
        if changed == "probe":
            probe.write_bytes(b"autre sonde")
        return np.zeros(2, int)

    monkeypatch.setattr(pc, "prepare", prepare)
    monkeypatch.setattr(pc, "classify", classify)
    with pytest.raises(pc.ControlError, match="changé pendant la lecture"):
        pc.run(edf, {}, False, probe=probe)
