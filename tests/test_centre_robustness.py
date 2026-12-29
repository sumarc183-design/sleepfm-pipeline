"""Cas limites de l'application : EDF tronqué ou incompatible, modèles absents ou abîmés, interruption, reprise."""

import pytest

from scripts import predict_centre_osf as pc
from src import centre_session as app
from tests.test_centre_session import published, stub_session


def test_a_truncated_edf_is_refused_at_the_check(tmp_path):
    p = tmp_path / "source.edf"
    app.example(p)
    p.write_bytes(p.read_bytes()[:-100])
    with pytest.raises(app.UserError, match="EDF refusé"):
        app.check(p)


def test_a_non_integer_frequency_on_a_required_channel_blocks(tmp_path):
    p = tmp_path / "source.edf"
    app.example(p)
    raw = bytearray(p.read_bytes())
    raw[244:252] = b"3".ljust(8)  # enregistrements de 3 s : 128 échantillons, soit 42,67 Hz
    p.write_bytes(raw)
    review = app.check(p)
    assert any("Fréquence incompatible" in problem for problem in review.problems)
    with pytest.raises(app.UserError, match="Corrigez"):
        app.analyze(review)


def models(tmp_path, monkeypatch, probe=b"sonde", digest="0" * 64):
    (tmp_path / "ridge.npz").write_bytes(probe)
    (tmp_path / "ridge.sha256").write_text(digest, encoding="ascii")
    (tmp_path / "osf.pth").write_bytes(b"poids")
    monkeypatch.setattr(pc, "PROBE", tmp_path / "ridge.npz")
    monkeypatch.setattr(pc, "CHECKPOINT", tmp_path / "osf.pth")
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    monkeypatch.setattr(app, "ROOT", tmp_path)


def test_a_missing_model_is_named(tmp_path, monkeypatch):
    models(tmp_path, monkeypatch)
    (tmp_path / "osf.pth").unlink()
    with pytest.raises(app.UserError, match="Modèle absent"):
        app.analyze(app.check())


def test_a_damaged_probe_is_refused(tmp_path, monkeypatch):
    models(tmp_path, monkeypatch)
    with pytest.raises(app.UserError, match="Empreinte de sonde incompatible"):
        app.analyze(app.check())
    assert published(tmp_path) == []


def test_a_damaged_backbone_is_refused(tmp_path, monkeypatch):
    models(tmp_path, monkeypatch)
    monkeypatch.setattr(pc, "load_weights", lambda path: None)
    with pytest.raises(app.UserError, match="Empreinte OSF incompatible"):
        app.analyze(app.check())
    assert published(tmp_path) == []


def test_an_interruption_during_the_export_leaves_nothing(tmp_path, monkeypatch):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)

    def interrupted(edf, digest):
        def check():
            raise KeyboardInterrupt

        return check

    monkeypatch.setattr(pc, "unchanged", interrupted)
    with pytest.raises(KeyboardInterrupt):
        app.analyze(review)
    assert published(tmp_path) == []


def test_analyses_in_a_row_get_their_own_folder_and_recover_after_an_error(tmp_path, monkeypatch):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    calls = []

    def flaky(edf, digest):
        def check():
            calls.append(1)
            if len(calls) == 1:
                raise pc.ControlError("Le fichier a changé pendant l'analyse. Relancer le contrôle.")

        return check

    monkeypatch.setattr(pc, "unchanged", flaky)
    with pytest.raises(app.UserError, match="changé"):
        app.analyze(review)
    first, _ = app.analyze(review)
    second, _ = app.analyze(review)
    assert first != second and published(tmp_path) == sorted([first.name, second.name])
