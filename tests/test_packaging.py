"""Le paquet Python s'installe hors du dépôt : espaces de noms `src` et `scripts`, dépendances et commandes."""

import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_the_declared_dependencies_are_those_of_the_windows_package():
    from scripts.build_windows import build  # noqa: F401  (le module doit s'importer)

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    names = {d.split(">")[0].split("<")[0].split("=")[0].strip() for d in project["dependencies"]}
    source = (ROOT / "scripts/build_windows.py").read_text(encoding="utf-8")
    shipped = set(source.split('todo = "')[1].split('"')[0].split())
    assert names == shipped
    assert set(project["scripts"]) == {"sleepfm-check", "sleepfm-predict", "sleepfm-oximeter", "sleepfm-recalibrate"}


@pytest.mark.slow
def test_the_wheel_imports_outside_the_repository(tmp_path):
    leftovers = [ROOT / "build", ROOT / "sleepfm_pipeline.egg-info"]
    before = {p for p in leftovers if p.exists()}
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", str(ROOT), "--no-deps", "--no-build-isolation", "--no-index", "-q"]
            + ["-w", str(tmp_path)],
            check=True,
            cwd=tmp_path,
        )
    finally:
        for p in leftovers:
            if p not in before:
                shutil.rmtree(p, ignore_errors=True)
    wheel = next(tmp_path.glob("*.whl"))
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        z.extractall(tmp_path / "x")
    assert "src/centre_session.py" in names and "scripts/predict_centre_osf.py" in names
    assert not any(n.endswith(".pyc") or n.startswith(("data/", "prive/", "embeddings/")) for n in names)
    code = "import sys; sys.path.insert(0, sys.argv[1]); import src.centre_session, scripts.estimate_ahi_oximeter"
    elsewhere = tmp_path / "ailleurs"
    elsewhere.mkdir()
    subprocess.run([sys.executable, "-I", "-c", code, str(tmp_path / "x")], check=True, cwd=elsewhere)
