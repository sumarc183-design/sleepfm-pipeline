import json

from scripts import export_strict_json as ex


def test_strict_replaces_non_finite_and_lists_paths():
    value = {"a": float("nan"), "b": [1.0, float("inf")], "c": {"d": -float("inf")}, "e": "NaN"}
    out, found = ex.strict(value)
    assert out == {"a": None, "b": [1.0, None], "c": {"d": None}, "e": "NaN"}
    assert [f["path"] for f in found] == ["$.a", "$.b[1]", "$.c.d"]


def test_export_writes_strict_copy_only_when_needed(tmp_path):
    clean, dirty = tmp_path / "propre.json", tmp_path / "archive.json"
    clean.write_text('{"x": 1}', encoding="utf-8")
    dirty.write_text('{"x": NaN}', encoding="utf-8")
    assert ex.export(clean, tmp_path / "strict") is None
    target = ex.export(dirty, tmp_path / "strict")
    payload = json.loads(
        target.read_text(encoding="utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c))
    )
    assert payload["data"] == {"x": None}
    assert payload["non_finite_replaced_by_null"] == [{"path": "$.x", "original": "nan"}]
    assert dirty.read_text(encoding="utf-8") == '{"x": NaN}'  # original inchangé
