"""Marqueur de passage unique : réservé une fois, jamais relancé, erreurs sans détail publiable."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import single_pass as sp
from src.data.cache_contract import file_sha256
from src.single_pass import single_pass


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_success_records_the_report_hash(tmp_path):
    marker, report = tmp_path / "runs/m.json", tmp_path / "r.json"
    with single_pass(marker, {"plan_sha256": "p"}, report):
        assert read(marker) == {"state": "started", "plan_sha256": "p"}
        report.write_text("{}", encoding="utf-8")
    assert read(marker) == {"state": "completed", "plan_sha256": "p", "report_sha256": file_sha256(report)}


def test_failure_keeps_only_the_error_type_and_blocks_a_second_pass(tmp_path):
    marker, report = tmp_path / "m.json", tmp_path / "r.json"
    with pytest.raises(ValueError, match="nuit 1234"), single_pass(marker, {}, report):
        raise ValueError("nuit 1234")
    assert read(marker) == {"state": "failed", "error": "ValueError"}
    before = marker.read_bytes()
    with pytest.raises(FileExistsError), single_pass(marker, {}, report):
        pytest.fail("second passage lancé")
    assert marker.read_bytes() == before


def test_interruption_is_recorded(tmp_path):
    marker = tmp_path / "m.json"
    with pytest.raises(KeyboardInterrupt), single_pass(marker, {}, tmp_path / "r.json"):
        raise KeyboardInterrupt
    assert read(marker)["error"] == "KeyboardInterrupt"


def test_missing_report_is_recorded_as_a_failure(tmp_path):
    marker = tmp_path / "m.json"
    with pytest.raises(FileNotFoundError), single_pass(marker, {}, tmp_path / "absent.json"):
        pass
    assert read(marker) == {"state": "failed", "error": "FileNotFoundError"}


def test_failed_final_write_leaves_started_and_still_blocks(tmp_path, monkeypatch):
    marker, report = tmp_path / "m.json", tmp_path / "r.json"

    def refuse(*_):
        raise PermissionError

    monkeypatch.setattr(sp, "write_json_atomic", refuse)
    with pytest.raises(PermissionError), single_pass(marker, {}, report):
        report.write_text("{}", encoding="utf-8")
    assert read(marker) == {"state": "started"} and report.exists()
    with pytest.raises(FileExistsError), single_pass(marker, {}, report):
        pytest.fail("second passage lancé")


def test_a_tracked_file_is_never_considered_ignored(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "ROOT", tmp_path.resolve())
    (tmp_path / ".gitignore").write_text("/prive/\n", encoding="utf-8")
    (tmp_path / "prive").mkdir()
    for name in ("suivi.npz", "libre.npz"):
        (tmp_path / "prive" / name).write_text("x", encoding="utf-8")
    for command in (["init", "-q"], ["add", "-f", "prive/suivi.npz"]):
        subprocess.run(["git", *command], cwd=tmp_path, check=True, capture_output=True)
    assert not sp.ignored_by_git(tmp_path / "prive/suivi.npz")
    assert sp.ignored_by_git(tmp_path / "prive/libre.npz")
    assert sp.ignored_by_git(tmp_path / "prive/absent.npz")
    assert not sp.ignored_by_git(tmp_path / "public.npz")
