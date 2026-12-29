"""Tout rapport de `results/` se lit en JSON strict, sauf trois anciens rapports qui ont une copie stricte.

Les copies elles-mêmes sont vérifiées par `tests/test_export_strict_json.py`."""

import json
from pathlib import Path

import pytest

RESULTS = Path(__file__).resolve().parents[1] / "results"
# Écrits avant `allow_nan=False`, gardés tels quels (empreintes) ; copie : scripts/export_strict_json.py.
LEGACY = {"respiratory_amplitude_physionet2018.json", "ucddb_ahi.json", "ucddb_ahi_v2.json"}


def refuse(constant):
    raise ValueError(f"valeur non standard : {constant}")


@pytest.mark.parametrize("path", sorted(RESULTS.rglob("*.json")), ids=lambda p: p.relative_to(RESULTS).as_posix())
def test_every_report_is_strict_json(path):
    if path.parent == RESULTS and path.name in LEGACY:
        assert (RESULTS / "strict" / path.name).is_file()
        return
    json.loads(path.read_text(encoding="utf-8"), parse_constant=refuse)
