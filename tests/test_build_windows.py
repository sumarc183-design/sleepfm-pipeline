from pathlib import Path

import pytest

from scripts import build_windows as build


def test_private_allowlist():
    assert {s for s in build.FILES if s.startswith("prive/")} == {
        "prive/centre_osf_v1/ridge.npz",
        "prive/centre_osf_v1/ridge.sha256",
    }
    assert not any(s.startswith(("data/", "results/", "embeddings/", "configs/")) for s in build.FILES)
    assert not any(
        build.include(Path("trace" + ext)) for ext in (".edf", ".rec", ".npz", ".pt", ".pth", ".joblib", ".env")
    )


def test_uninstall_list(tmp_path):
    payload = tmp_path / "app"
    (payload / "runtime").mkdir(parents=True)
    (payload / "runtime/pythonw.exe").touch()
    (payload / "LICENSE").touch()
    build.write_lists(payload)
    commands = (tmp_path / "remove.nsh").read_text("utf-8-sig")
    assert "pythonw.exe" in commands and "LICENSE" in commands
    assert "/r " not in commands.lower() and "*" not in commands
    assert "sessions" not in commands and "adaptations" not in commands


@pytest.mark.parametrize("file", ["prive/sessions/test.csv", "data/night.edf", "runtime/data.edf", "runtime/$x"])
def test_unexpected_content(tmp_path, file):
    payload = tmp_path / "app"
    target = payload / file
    target.parent.mkdir(parents=True)
    target.touch()
    with pytest.raises(RuntimeError):
        build.write_lists(payload)
