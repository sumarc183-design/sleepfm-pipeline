"""Manifeste d'une version : la règle de sélection redonne celle des manifestes écrits à la main."""

import json
import subprocess

import pytest

from scripts import build_manifest as bm


def tracked_at(tag: str) -> list[str]:
    out = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", tag],
        cwd=bm.ROOT,
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        pytest.skip(f"étiquette {tag} absente (clone superficiel)")
    return out.stdout.splitlines()


def test_selection_reproduces_the_v1_2_0_manifest():
    manifest = json.loads((bm.ROOT / "results/MANIFEST_v1.2.0.json").read_text(encoding="utf-8"))
    results, markers = bm.select_results(tracked_at("v1.2.0"), "results/MANIFEST_v1.2.0.json")
    assert results == sorted(manifest["results_sha256"])
    assert markers == sorted(manifest["single_pass_markers_sha256"])


def test_documents_keep_the_previous_ones():
    previous = {"documents_sha256": {"docs/ACKNOWLEDGEMENTS.md": "x"}}
    tracked = ["docs/NOTE_J60.md", "docs/SUMMARY_J90.en.md", "docs/RESULTATS.md", "docs/GUIDE.md"]
    assert bm.select_documents(tracked, previous) == [
        "docs/ACKNOWLEDGEMENTS.md",
        "docs/NOTE_J60.md",
        "docs/RESULTATS.md",
        "docs/SUMMARY_J90.en.md",
    ]


def test_every_registered_list_is_a_config_file():
    lists = bm.registered_lists()
    assert "configs/mesa_staging_reduced.json" in lists and all(p.startswith("configs/") for p in lists)


def test_check_reports_a_changed_file(tmp_path, monkeypatch):
    monkeypatch.setattr(bm, "ROOT", tmp_path)
    (tmp_path / "results").mkdir()
    (tmp_path / "results/a.json").write_text("{}", encoding="utf-8")
    good = {"results_sha256": {"results/a.json": bm.sha256(tmp_path / "results/a.json")}}
    assert bm.check(good) == []
    (tmp_path / "results/a.json").write_text('{"b": 1}', encoding="utf-8")
    assert bm.check(good) == [f"results/a.json : {bm.sha256(tmp_path / 'results/a.json')}"]
    assert bm.check({"results_sha256": {"results/absent.json": "0"}}) == ["results/absent.json : absent"]


def test_a_published_manifest_is_never_rewritten(capsys):
    with pytest.raises(SystemExit, match="existe déjà"):
        bm.main(["--version", "1.2.0", "--date", "2026-12-23", "--milestone", "x"])
