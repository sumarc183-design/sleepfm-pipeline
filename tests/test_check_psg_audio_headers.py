"""Qualification des en-têtes PSG-Audio liée au SHA de l'EDF (audit indépendant du 20-11, constat 7)."""

import json
import sys

from scripts import check_psg_audio_headers as chk


def test_replaced_edf_is_requalified_and_old_entries_are_backfilled(tmp_path, monkeypatch):
    log = {"done": {"a": {"edf_sha256": "sha-a"}, "b": {"edf_sha256": "sha-b2"}}, "failed": {}}
    (tmp_path / "download_log.json").write_text(json.dumps(log))
    old = {"a": {"compatible": True, "segments": []}, "b": {"compatible": True, "segments": [], "edf_sha256": "sha-b1"}}
    (tmp_path / "source_header_check.json").write_text(json.dumps(old))
    checked = []

    def fake_check(patient, edf):
        checked.append(patient)
        return {"compatible": True, "segments": ["x"]}

    monkeypatch.setattr(chk, "check_patient", fake_check)
    monkeypatch.setattr(sys, "argv", ["chk", "--out", str(tmp_path)])
    chk.main()
    report = json.loads((tmp_path / "source_header_check.json").read_text())
    assert checked == ["b"]  # EDF de b remplacé : requalifié ; a inchangé
    assert report["a"]["edf_sha256"] == "sha-a" and report["a"]["edf_sha256_backfilled"] is True
    assert report["b"]["edf_sha256"] == "sha-b2" and "edf_sha256_backfilled" not in report["b"]
