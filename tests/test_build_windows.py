import ast
import os
import sys
from pathlib import Path

import pytest

from scripts import build_windows as build

ROOT = Path(__file__).resolve().parents[1]


def local_imports(path: Path) -> set[str]:
    """Fichiers du dépôt importés par `path`, y compris dans les fonctions (imports différés)."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.ImportFrom) or (node.module or "").split(".")[0] not in ("src", "scripts"):
            continue
        base = node.module.replace(".", "/")
        for alias in node.names:
            candidate = f"{base}/{alias.name}.py"
            found.add(candidate if (ROOT / candidate).is_file() else f"{base}.py")
    return found


def test_every_shipped_module_ships_its_imports():
    shipped = {f for f in build.FILES if f.endswith(".py")}
    missing = {f"{f} -> {i}" for f in shipped for i in local_imports(ROOT / f) if i not in shipped}
    assert not missing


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


def test_the_uninstaller_names_the_folder_where_user_data_stays(monkeypatch):
    """Les données de l'utilisateur ne sont plus sous `app/prive` : le désinstalleur nomme leur vrai dossier."""
    from src.user_data import data_dir

    monkeypatch.delenv("SLEEPFM_DONNEES", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", "C:/Users/x/AppData/Local")
    folder = data_dir(Path("site-packages"), system="nt").name
    text = (build.ROOT / "scripts/sleepfm.nsi").read_text(encoding="utf-8")
    assert f"$LOCALAPPDATA\\{folder}" in text and "app\\prive" not in text


@pytest.mark.parametrize("file", ["prive/sessions/test.csv", "data/night.edf", "runtime/data.edf", "runtime/$x"])
def test_unexpected_content(tmp_path, file):
    payload = tmp_path / "app"
    target = payload / file
    target.parent.mkdir(parents=True)
    target.touch()
    with pytest.raises(RuntimeError):
        build.write_lists(payload)


# Références de recherche, volumineuses et reliées à tout le dépôt : consultées sur le dépôt, pas embarquées.
REPOSITORY_ONLY = {"docs/RESULTATS.md", "docs/DROITS_DONNEES.md"}


def test_every_link_of_a_shipped_guide_points_to_a_shipped_file():
    import re
    from pathlib import PurePosixPath
    from urllib.parse import unquote

    missing = set()
    for guide in (f for f in build.FILES if f.endswith(".md")):
        for link in re.findall(r"\]\(([^)#\s]+)", (ROOT / guide).read_text(encoding="utf-8")):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            parts = []
            for part in (PurePosixPath(guide).parent / unquote(link)).parts:
                if part == "..":
                    parts.pop()
                elif part != ".":
                    parts.append(part)
            target = "/".join(parts)
            if target not in build.FILES and target not in REPOSITORY_ONLY:
                missing.add(f"{guide} -> {target}")
    assert not missing


def test_shipped_scripts_touch_sys_path_only_when_run_as_a_file():
    """Installé comme paquet, aucun script de l'application ne modifie `sys.path`."""
    for name in (f for f in build.FILES if f.startswith("scripts/") and f.endswith(".py")):
        tree = ast.parse((build.ROOT / name).read_text(encoding="utf-8"))
        guarded = {
            id(node)
            for test in ast.walk(tree)
            if isinstance(test, ast.If) and "__package__" in ast.unparse(test.test)
            for node in ast.walk(test)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == "sys.path.insert":
                assert id(node) in guarded, f"{name} : sys.path modifié sans condition (ligne {node.lineno})"


def test_shipped_versions_must_match_the_windows_lock():
    lock = "# commentaire\nNumPy==2.3.4\ntorch==2.9.0  # CPU\n"
    assert build.lock_differences({"numpy": "2.3.4", "torch": "2.9.0"}, lock) == []
    assert build.lock_differences({"numpy": "2.3.5", "scipy": "1.16.0"}, lock) == [
        "numpy 2.3.5 (verrou : 2.3.4)",
        "scipy 1.16.0 (verrou : absent)",
    ]


def test_the_local_environment_matches_the_windows_lock():
    """Sur le PC de construction, les 37 bibliothèques embarquées sont celles du verrou."""
    if sys.platform != "win32" or os.environ.get("CI"):
        pytest.skip("verrou propre au PC de construction (la CI installe requirements-dev.txt)")
    inventory = {key: pkg.version for key, pkg in build.dependencies().items()}
    lock = (build.ROOT / "requirements-lock-windows.txt").read_text(encoding="utf-8")
    assert build.lock_differences(inventory, lock) == []
