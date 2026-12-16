import csv

import pytest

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
    monkeypatch.setattr(app, "CHECKPOINT", p)
    monkeypatch.setattr(app, "PROBE", p)
    p.with_suffix(".sha256").touch()
    monkeypatch.setattr(app, "load_weights", lambda path: None)
    monkeypatch.setattr(app, "BACKBONE", app.file_sha256(p))
    monkeypatch.setattr(app.torch, "set_num_threads", lambda n: None)
    with pytest.raises(app.UserError, match="changé"):
        app.analyze(review)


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
