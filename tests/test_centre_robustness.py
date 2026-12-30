"""Cas limites de l'application : EDF tronqué, incompatible, plat ou à voie dupliquée, modèles absents ou abîmés,
disque plein, dossier en lecture seule, interruption, analyses simultanées, reprise."""

import errno
from concurrent.futures import ThreadPoolExecutor

import numpy as np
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
    (tmp_path / "ridge.sha256").unlink()
    with pytest.raises(app.UserError, match="Modèle absent : osf.pth, ridge.sha256. .*scripts/setup_models.py"):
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


def edited_example(tmp_path, change):
    """Démo de l'application (600 enregistrements d'1 s, 8 voies de 128 échantillons) modifiée par `change(données)`."""
    p = tmp_path / "source.edf"
    app.example(p)
    raw = bytearray(p.read_bytes())
    data = np.frombuffer(bytes(raw[2304:]), dtype="<i2").reshape(600, 8, 128).copy()
    change(data, raw)
    raw[2304:] = data.tobytes()
    p.write_bytes(raw)
    return p


@pytest.mark.parametrize(
    "change, flag",
    [
        (lambda data, raw: data[:, 0].fill(120), "constant"),  # voie plate, électrode débranchée
        (lambda data, raw: data[::2, 0].fill(32767), "bornes"),  # moitié des valeurs perdues aux bornes
    ],
)
def test_a_flat_or_mostly_lost_required_channel_blocks(tmp_path, change, flag):
    review = app.check(edited_example(tmp_path, change))
    assert review.problems
    assert any(flag in " ".join(row["flags"]) for row in review.qc["channels"] if row["index"] == 1)
    with pytest.raises(app.UserError, match="Corrigez"):
        app.analyze(review)


def test_a_duplicated_required_channel_blocks(tmp_path):
    def duplicate(data, raw):
        raw[256 + 16 : 256 + 32] = raw[256:272]  # voie 2 nommée comme la voie 1

    review = app.check(edited_example(tmp_path, duplicate))
    assert review.problems[0].startswith("Libellé absent ou en double • voies 1, 2")
    with pytest.raises(app.UserError, match="Corrigez"):
        app.analyze(review)


@pytest.mark.parametrize(
    "error",
    [
        OSError(errno.ENOSPC, "No space left on device"),
        PermissionError(errno.EACCES, "Permission denied"),
    ],
    ids=["disque_plein", "lecture_seule"],
)
def test_a_full_disk_or_a_read_only_folder_publishes_nothing(tmp_path, monkeypatch, error):
    from matplotlib.figure import Figure

    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    original = Figure.savefig

    def fail(self, *args, **kwargs):  # écriture du rapport PDF
        raise error

    monkeypatch.setattr(Figure, "savefig", fail)
    with pytest.raises(app.UserError, match="aucun dossier publié"):
        app.analyze(review)
    assert published(tmp_path) == []
    monkeypatch.setattr(Figure, "savefig", original)
    out, _ = app.analyze(review)  # place libérée ou droits rendus : l'analyse suivante aboutit
    assert published(tmp_path) == [out.name]


def test_simultaneous_analyses_publish_separate_folders(tmp_path, monkeypatch):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    with ThreadPoolExecutor(4) as pool:
        outs = [f.result()[0] for f in [pool.submit(app.analyze, review) for _ in range(4)]]
    assert len(set(outs)) == 4 and published(tmp_path) == sorted(o.name for o in outs)
    assert all(
        sorted(q.name for q in o.iterdir()) == ["controle.json", "provenance.json", "rapport.pdf", "stades.csv"]
        for o in outs
    )


@pytest.mark.parametrize("where", ["hors_prive", "existant"])
def test_a_chosen_output_folder_outside_prive_or_existing_is_refused(tmp_path, monkeypatch, where):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    out = tmp_path / "ailleurs" if where == "hors_prive" else tmp_path / "prive" / "deja"
    if where == "existant":
        out.mkdir(parents=True)
    with pytest.raises(app.UserError, match="Dossier de sortie incompatible"):
        app.analyze(review, out=out)
    assert published(tmp_path) == []
