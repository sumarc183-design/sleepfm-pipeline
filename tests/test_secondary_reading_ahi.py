"""Les fichiers de seconde lecture publiés se reproduisent à l'identique depuis les nuits archivées."""

import json
from pathlib import Path

import pytest

from scripts import secondary_reading_ahi as srd
from src.data.cache_contract import finite_json

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("respiratory_ahi_physionet2018", "ucddb_ahi", "ucddb_ahi_v2")


@pytest.mark.parametrize("name", NAMES)
def test_published_secondary_reading_is_reproduced(name):
    published = json.loads((ROOT / f"results/{name}.secondary.json").read_text(encoding="utf-8"))
    again = json.loads(json.dumps(finite_json(srd.read(name, ROOT / "results")), allow_nan=False))
    # Le code a pu évoluer depuis l'export : seules ses empreintes peuvent différer, pas les chiffres.
    published.pop("code_sha256")
    again.pop("code_sha256")
    assert again == published


def test_physionet_uses_test_partition_only():
    reading = srd.read("respiratory_ahi_physionet2018", ROOT / "results")
    assert reading["source"]["partition"] == "test" and reading["nights"] == 100


def test_writes_strict_json(tmp_path):
    (tmp_path / "ucddb_ahi_v2.nights.npz").write_bytes((ROOT / "results/ucddb_ahi_v2.nights.npz").read_bytes())
    srd.write_json_atomic(tmp_path / "out.json", srd.read("ucddb_ahi_v2", tmp_path))
    json.loads((tmp_path / "out.json").read_text(encoding="utf-8"), parse_constant=lambda c: pytest.fail(c))
