"""Les fichiers de seconde lecture publiés se reproduisent à l'identique depuis les nuits archivées."""

import json
from pathlib import Path

import pytest

from scripts import secondary_reading_ahi as srd
from src.data.cache_contract import finite_json

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("respiratory_ahi_physionet2018", "ucddb_ahi", "ucddb_ahi_v2")
# Les flottants calculés peuvent différer au dernier chiffre selon la plateforme (BLAS, Linux contre
# Windows : 0.8312202619006581 contre ...82, CI du 24-11). Tolérance relative 1e-9 pour eux seuls ;
# structure, clés, entiers, booléens, textes et empreintes restent comparés à l'identique.
FLOAT_REL_TOL = 1e-9


def assert_same(published, again, path="racine"):
    if isinstance(published, float) or isinstance(again, float):
        assert isinstance(published, (int, float)) and isinstance(again, (int, float)), path
        assert not isinstance(published, bool) and not isinstance(again, bool), path
        assert again == pytest.approx(published, rel=FLOAT_REL_TOL, abs=1e-12), path
    elif isinstance(published, dict):
        assert isinstance(again, dict) and published.keys() == again.keys(), path
        for key in published:
            assert_same(published[key], again[key], f"{path}.{key}")
    elif isinstance(published, list):
        assert isinstance(again, list) and len(published) == len(again), path
        for i, (x, y) in enumerate(zip(published, again, strict=True)):
            assert_same(x, y, f"{path}[{i}]")
    else:
        assert type(published) is type(again) and published == again, path


@pytest.mark.parametrize("name", NAMES)
def test_published_secondary_reading_is_reproduced(name):
    published = json.loads((ROOT / f"results/{name}.secondary.json").read_text(encoding="utf-8"))
    again = json.loads(json.dumps(finite_json(srd.read(name, ROOT / "results")), allow_nan=False))
    # Le code a pu évoluer depuis l'export : seules ses empreintes peuvent différer, pas les chiffres.
    published.pop("code_sha256")
    again.pop("code_sha256")
    assert_same(published, again)


def test_physionet_uses_test_partition_only():
    reading = srd.read("respiratory_ahi_physionet2018", ROOT / "results")
    assert reading["source"]["partition"] == "test" and reading["nights"] == 100


def test_writes_strict_json(tmp_path):
    (tmp_path / "ucddb_ahi_v2.nights.npz").write_bytes((ROOT / "results/ucddb_ahi_v2.nights.npz").read_bytes())
    srd.write_json_atomic(tmp_path / "out.json", srd.read("ucddb_ahi_v2", tmp_path))
    json.loads((tmp_path / "out.json").read_text(encoding="utf-8"), parse_constant=lambda c: pytest.fail(c))


def test_tolerance_only_for_floats():
    assert_same({"a": [0.8312202619006581, 3, "x"]}, {"a": [0.8312202619006582, 3, "x"]})
    for published, again in (
        ({"n": 3}, {"n": 4}),
        ({"v": "réussi"}, {"v": "échoué"}),
        ({"a": 0.5}, {"a": 0.51}),
        ({"a": 1}, {"b": 1}),
        ([1.0], [1.0, 2.0]),
        ({"ok": True}, {"ok": 1}),
    ):
        with pytest.raises(AssertionError):
            assert_same(published, again)
