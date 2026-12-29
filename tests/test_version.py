"""Un seul numéro de version : `src/version.py`, `pyproject.toml` et `CITATION.cff`."""

import re
import tomllib
from pathlib import Path

from src.version import VERSION

ROOT = Path(__file__).resolve().parents[1]


def test_the_version_numbers_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    citation = re.search(r"^version: (\S+)$", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), re.M).group(1)
    assert VERSION == project == citation
