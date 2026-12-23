import json
from dataclasses import replace

import numpy as np
import pytest
import torch

from scripts.predict_centre_osf import example
from src import centre_adaptation as app


def synthetic(folder):
    manifest = folder / "lot.csv"
    manifest.write_bytes(b"patient,lot,edf,annotations\nP1,train,a.edf,a.csv\nP2,test,b.edf,b.csv\n")
    for seed, key in enumerate("abc"):
        path = folder / f"{key}.edf"
        example(path)
        raw = bytearray(path.read_bytes())
        raw[236:244] = b"150     "
        signal = np.random.default_rng(seed).integers(-200, 200, (150, 8, 128), dtype="<i2")
        path.write_bytes(raw[:2304] + signal.tobytes())
        rows = ["debut_s,fin_s,stade"] + [f"{i * 30},{(i + 1) * 30},{s}" for i, s in enumerate(app.STAGES)]
        (folder / f"{key}.csv").write_bytes(("\n".join(rows) + "\n").encode())
    return manifest


@pytest.mark.parametrize(
    ("old", "new", "msg"),
    [
        ("P2", "p1", "patient"),
        ("b.edf", "a.edf", "dupliqué"),
        ("b.csv", "a.csv", "dupliqué"),
        ("b.csv", "../b.csv", "hors"),
        ("test", "train", "Deux lots"),
    ],
)
def test_preflight(tmp_path, old, new, msg):
    p = synthetic(tmp_path)
    p.write_bytes(p.read_bytes().replace(old.encode(), new.encode()))
    with pytest.raises(app.UserError, match=msg):
        app.preflight(p)


@pytest.mark.parametrize(("old", "new"), [("30,60", "31,61"), ("N2", "N3"), ("stade", "relecture"), ("N1", "?")])
def test_labels(tmp_path, old, new):
    p = synthetic(tmp_path)
    ref = tmp_path / "a.csv"
    ref.write_bytes(ref.read_bytes().replace(old.encode(), new.encode()))
    with pytest.raises(app.UserError):
        app.preflight(p)


def test_kappa():
    assert app.describe(np.array([[2, 1], [1, 2]]))["kappa"] == pytest.approx(1 / 3)
    assert app.describe(np.array([[3, 0], [0, 0]]))["kappa"] is None


def test_changed_and_repeated(tmp_path):
    nights, mapping = app.preflight(synthetic(tmp_path))
    seen = set()
    model = lambda batch: batch[:, 0, :768]  # noqa: E731
    app.features(nights[0], mapping, model, seen)
    with pytest.raises(app.UserError, match="identiques"):
        app.features(nights[0], mapping, model, seen)
    nights[0].path.write_bytes(b"modified")
    with pytest.raises(app.UserError, match="modifié"):
        app.features(nights[0], mapping, model, seen)


def test_adaptation(tmp_path, monkeypatch):
    batch = app.preflight(synthetic(tmp_path))
    ref = tmp_path / "fake.npz"
    ref.write_bytes(b"reference")
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(app, "STORE", tmp_path / "prive" / "local")
    monkeypatch.setattr(app, "PROBE", ref)
    monkeypatch.setattr(app, "CHECKPOINT", ref)
    monkeypatch.setattr(app, "BACKBONE", app.file_sha256(ref))
    monkeypatch.setattr(app, "load_weights", lambda p: np.zeros((769, 5)))
    monkeypatch.setattr(app, "load_osf_backbone", lambda p: lambda x: x[:, 0, :768])
    monkeypatch.setattr(torch, "set_num_threads", lambda n: None)
    out, report = app.adapt(batch)
    path = out / "centre.npz"
    assert report["reference"]["agreement"] == 0.2
    assert report["test"] == dict(nights=1, patients=1, epochs=5)
    assert "a.edf" not in json.dumps(report)
    review = app.check(tmp_path / "c.edf")
    series = app.prepare(review.source, {})[0]
    with pytest.raises(app.UserError, match="appartient"):
        app.local_weights(path, review, app.prepare(tmp_path / "a.edf", {})[0])
    weights = app.local_weights(path, review, series)
    assert weights.shape == (769, 5)
    # Modifier uniquement les étiquettes du test ne change pas la sonde.
    batch[0][1].labels[:] = 0
    other, r = app.adapt(batch)
    assert other != out and r["reference"]["kappa"] is None
    np.testing.assert_allclose(weights, app.local_weights(other / "centre.npz", review, series))
    with pytest.raises(app.UserError, match="appartient"):
        app.local_weights(path, app.check(tmp_path / "a.edf"), series)
    with pytest.raises(app.UserError, match="profil"):
        app.local_weights(path, replace(review, mapping={"ECG": "X"}), series)
    path.write_bytes(b"changed")
    with pytest.raises(app.UserError, match="Empreinte"):
        app.local_weights(path, review, series)


def test_warnings_are_confirmed_night_by_night(tmp_path):
    p = synthetic(tmp_path)
    edf = tmp_path / "b.edf"
    raw = bytearray(edf.read_bytes())
    raw[2304:2306] = b"\xff\x7f"  # une valeur à la borne haute : avertissement, pas refus
    edf.write_bytes(raw)
    nights, _ = app.preflight(p)
    assert app.warned(nights) == ["Ligne 3 • bornes atteintes"]
    with pytest.raises(app.UserError, match="Confirmez"):
        app.adapt((nights, {}))


def test_blocking_problem_names_the_line(tmp_path):
    p = synthetic(tmp_path)
    (tmp_path / "b.edf").write_bytes(b"short")
    with pytest.raises(app.UserError, match="EDF refusé"):
        app.preflight(p)
    cfg = tmp_path / "map.json"
    cfg.write_text('{"ECG":"absent"}')
    with pytest.raises(app.UserError, match="Ligne 2 du manifeste • Voies absentes"):
        app.preflight(p, cfg)
