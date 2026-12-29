import csv
import os
from pathlib import Path

import pytest

from scripts import predict_centre_osf as pc
from src import centre_session as app


def test_demo():
    review = app.check()
    assert not review.problems and review.source is None
    assert review.qc["duration_s"] == 600
    assert len(review.qc["channels"]) == 8


def test_profile_and_rejection(tmp_path):
    p = tmp_path / "secret.edf"
    app.example(p)
    cfg = tmp_path / "map.json"
    cfg.write_text('{"ECG":"absent"}')
    review = app.check(p, cfg)
    assert "ECG" in review.problems[0]
    with pytest.raises(app.UserError):
        app.analyze(review)
    cfg.write_text('{"ECG":"a","ECG":"b"}')
    with pytest.raises(app.UserError, match="Profil"):
        app.check(p, cfg)
    p.write_bytes(b"short")
    with pytest.raises(app.UserError, match="EDF refusé"):
        app.check(p)


def test_warnings_need_a_confirmation(tmp_path):
    p = tmp_path / "source.edf"
    app.example(p)
    raw = bytearray(p.read_bytes())
    raw[2304:2306] = b"\xff\x7f"  # 32767, borne haute
    p.write_bytes(raw)
    review = app.check(p)
    assert not review.problems
    assert review.warnings == ["bornes atteintes"]
    with pytest.raises(app.UserError, match="Confirmez"):
        app.analyze(review)


def test_user_changes_file(tmp_path, monkeypatch):
    p = tmp_path / "source.edf"
    app.example(p)
    review = app.check(p)
    p.write_bytes(b"changed")
    monkeypatch.setattr(pc, "CHECKPOINT", p)
    monkeypatch.setattr(pc, "PROBE", p)
    p.with_suffix(".sha256").touch()
    monkeypatch.setattr(pc, "load_weights", lambda path: None)
    monkeypatch.setattr(pc, "BACKBONE", pc.file_sha256(p))
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    with pytest.raises(app.UserError, match="changé depuis le contrôle"):
        app.analyze(review)


def test_interface_and_command_share_one_reading(tmp_path, monkeypatch):
    """L'interface passe par la même lecture que la commande, avec l'empreinte du contrôle et la sonde locale."""
    p = tmp_path / "source.edf"
    app.example(p)
    review = app.check(p)
    calls = {}

    def run(edf, mapping, accept, probe, digest, local_weights):
        calls.update(edf=edf, digest=digest, probe=probe, local=local_weights)
        return [0, 1], 0, [], digest, "sonde"

    monkeypatch.setattr(pc, "run", run)
    monkeypatch.setattr(app, "ROOT", tmp_path)
    for f in (pc.PROBE, pc.PROBE.with_suffix(".sha256"), pc.CHECKPOINT):
        monkeypatch.setattr(type(f), "is_file", lambda self: True)
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    monkeypatch.setattr(app, "export", lambda *a, **k: (a[0]).mkdir(parents=True))
    monkeypatch.setattr(app, "oximetry", lambda path, review: calls.update(oximetry=path))
    out, stages = app.analyze(review)
    assert calls == {"edf": p, "digest": review.digest, "probe": None, "local": None, "oximetry": p}
    assert stages == ["Éveil", "N1"] and out.is_relative_to(tmp_path / "prive")


def test_one_profile_fingerprint():
    from src import centre_adaptation

    assert centre_adaptation.mapping_sha256 is pc.mapping_sha256


def test_versions(tmp_path):
    before = ["Éveil", "N1"]
    after = ["N3", "N1"]
    p = app.save_review(tmp_path, before, after, True)
    p2 = app.save_review(tmp_path, before, before, True)
    assert p != p2
    with p.open(encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    assert rows[1:] == [["0", "30", "Éveil", "N3", "1", "1"], ["30", "60", "N1", "N1", "0", "1"]]
    with pytest.raises(app.UserError):
        app.save_review(tmp_path, before, ["bad"], False)


def test_load_session_resumes_the_last_saved_review(tmp_path):
    (tmp_path / "provenance.json").write_text("{}", encoding="utf-8")
    (tmp_path / "stades.csv").write_text("debut_s,fin_s,stade,synthetique\n0,30,Éveil,0\n30,60,N2,0\n", "utf-8")
    assert app.load_session(tmp_path) == (["Éveil", "N2"], ["Éveil", "N2"], False)
    first = app.save_review(tmp_path, ["Éveil", "N2"], ["N1", "N2"], False)
    last = app.save_review(tmp_path, ["Éveil", "N2"], ["N1", "N3"], False)
    os.utime(first, (1, 1))  # la plus récente gagne, quel que soit son nom
    assert app.load_session(tmp_path)[1] == ["N1", "N3"]
    last.write_text(last.read_text("utf-8-sig").replace(",Éveil,", ",REM,"), "utf-8")
    with pytest.raises(app.UserError, match="ne correspond pas"):
        app.load_session(tmp_path)
    (tmp_path / "stades.csv").write_text("debut_s,fin_s,stade\n0,30,Inconnu\n", "utf-8")
    with pytest.raises(app.UserError, match="illisible"):
        app.load_session(tmp_path)
    with pytest.raises(app.UserError, match="pas une session"):
        app.load_session(tmp_path / "ailleurs")


def stub_session(tmp_path, monkeypatch, during_oximetry):
    """Analyse réelle jusqu'à l'export, lecture OSF remplacée ; `during_oximetry` agit après la dernière lecture."""
    p = tmp_path / "source.edf"
    app.example(p)
    review = app.check(p)
    monkeypatch.setattr(pc, "run", lambda edf, mapping, accept, probe, digest, local: ([0, 1], 0, [], digest, "sonde"))
    monkeypatch.setattr(app, "ROOT", tmp_path)
    for f in (pc.PROBE, pc.PROBE.with_suffix(".sha256"), pc.CHECKPOINT):
        monkeypatch.setattr(type(f), "is_file", lambda self: True)
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    monkeypatch.setattr(app, "oximetry", lambda path, review: during_oximetry(path) and None)
    return review


def published(tmp_path):
    sessions = tmp_path / "prive" / "sessions"
    return sorted(q.name for q in sessions.iterdir()) if sessions.exists() else []


def test_a_complete_session_holds_every_output_of_one_reading(tmp_path, monkeypatch):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    out, _ = app.analyze(review)
    assert sorted(q.name for q in out.iterdir()) == ["controle.json", "provenance.json", "rapport.pdf", "stades.csv"]
    assert published(tmp_path) == [out.name]


@pytest.mark.parametrize(
    ("action", "message"),
    [(lambda path: path.write_bytes(path.read_bytes()[:-2] + b"\x00\x01"), "changé pendant"), (Path.unlink, "disparu")],
    ids=["remplace", "supprime"],
)
def test_a_file_changed_after_the_last_reading_publishes_nothing(tmp_path, monkeypatch, action, message):
    review = stub_session(tmp_path, monkeypatch, action)
    with pytest.raises(app.UserError, match=message):
        app.analyze(review)
    assert published(tmp_path) == []


def test_a_write_error_leaves_no_partial_report(tmp_path, monkeypatch):
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    original = Path.write_bytes

    def fail_on_provenance(self, data):
        if self.name == "provenance.json":
            raise OSError("disque plein")
        return original(self, data)

    monkeypatch.setattr(Path, "write_bytes", fail_on_provenance)
    with pytest.raises(app.UserError, match="aucun dossier publié"):
        app.analyze(review)
    assert published(tmp_path) == []


def test_the_command_checks_the_file_after_its_last_reading(tmp_path):
    p = tmp_path / "source.edf"
    app.example(p)
    digest = pc.file_sha256(p)
    pc.unchanged(p, digest)()
    p.write_bytes(b"autre")
    with pytest.raises(pc.ControlError, match="changé pendant"):
        pc.unchanged(p, digest)()
    out = tmp_path / "sortie"
    with pytest.raises(pc.ControlError):
        pc.export(out, [0, 1], 0, False, "sonde", digest, verify=pc.unchanged(p, digest))
    assert not out.exists() and not out.with_name("sortie.partiel").exists()


def test_the_command_writes_the_same_outputs_as_the_interface(tmp_path, monkeypatch):
    """Même chaîne : la commande écrit aussi `controle.json` et `oxymetrie.json`, comme l'interface."""
    p = tmp_path / "source.edf"
    app.example(p)
    monkeypatch.setattr(pc, "run", lambda edf, mapping, accept, probe, digest, local: ([0, 1], 0, [], digest, "sonde"))
    monkeypatch.setattr(app, "ROOT", tmp_path)
    models, is_file = {pc.PROBE, pc.PROBE.with_suffix(".sha256"), pc.CHECKPOINT}, Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda self: self in models or is_file(self))
    monkeypatch.setattr(app, "OXIMETRY_SCALE", tmp_path / "prive" / "echelle_oxymetre.json")
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    monkeypatch.setattr(pc, "ROOT", tmp_path)
    out = tmp_path / "prive" / "sortie"
    pc.main(["--edf", str(p), "--out", str(out)])
    interface, _ = app.analyze(app.check(p))
    names = sorted(q.name for q in out.iterdir())
    assert names == sorted(q.name for q in interface.iterdir())
    assert {"controle.json", "oxymetrie.json", "provenance.json", "rapport.pdf", "stades.csv"} <= set(names)
    with pytest.raises(SystemExit):
        pc.main(["--edf", str(p), "--out", str(out)])  # dossier existant


def test_the_summary_shows_the_model_and_the_oximetry_reason(tmp_path, monkeypatch):
    import json

    refused = app.refusal("ambigue", "plusieurs voies SpO2 possibles, préciser son numéro dans le profil")
    review = stub_session(tmp_path, monkeypatch, lambda path: None)
    monkeypatch.setattr(app, "oximetry", lambda path, review: refused)
    out, _ = app.analyze(review)
    lines = app.session_summary(out)
    meta = json.loads((out / "provenance.json").read_text(encoding="utf-8"))
    assert lines[0].startswith(meta["software"]) and "PhysioNet 2018" in lines[0]
    assert lines[1].startswith("Pas d'estimation par l'oxymètre") and "Plusieurs voies SpO2" in lines[2]
    monkeypatch.setattr(app, "ROOT", tmp_path)
    assert app.sessions_folder() == tmp_path / "prive" / "sessions" and app.sessions_folder().is_dir()
