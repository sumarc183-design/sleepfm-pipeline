import json

import numpy as np
import pytest

from scripts.check_centre_edf import main
from src.data.centre_edf import InvalidEDF, blocks, inspect_edf, physical_blocks, profile, read_header


def synthetic(path, labels=("EEG C3-A2", "SpO2", "EDF Annotations"), seconds=30):
    def field(s, width):
        return str(s).encode().ljust(width)

    header = field(0, 8) + field("PATIENT_SECRET", 80) + field("RECORD_SECRET", 80) + b"01.01.2600.00.00"
    header += field(1024, 8) + field("EDF+C", 44) + field(seconds, 8) + field(1, 8) + field(3, 4)
    for width, values in [
        (16, labels),
        (80, [""] * 3),
        (8, ["uV", "%", ""]),
        (8, [-100, 0, -1]),
        (8, [100, 100, 1]),
        (8, [-100, -100, -32768]),
        (8, [100, 100, 32767]),
        (80, [""] * 3),
        (8, [2, 1, 16]),
        (32, [""] * 3),
    ]:
        header += b"".join(field(v, width) for v in values)
    data = b"".join(
        np.array([-10, 10, 80 + i % 3], dtype="<i2").tobytes()
        + f"+{i}".encode()
        + b"\x14\x14"
        + bytes(30 - len(f"+{i}"))
        for i in range(seconds)
    )
    path.write_bytes(header + data)
    return path


def test_native_rates_and_physical(tmp_path):
    p = synthetic(tmp_path / "a.edf")
    with p.open("rb") as stream:
        h = read_header(stream)
        x, y, _ = next(blocks(stream, h))
        assert x.shape == (30, 2)
        assert y.shape == (30, 1)
        assert h.channels[0].physical(x)[0].tolist() == [-10, 10]
        assert h.channels[1].physical(y)[0, 0] == 90
    r = inspect_edf(p, {"EEG_C3_A2": "EEG C3-A2"}, ["EEG_C3_A2"])
    assert r["status"] == "ok"
    assert [c["hz"] for c in r["channels"]] == [2, 1]
    assert inspect_edf(p, {}, ["EEG_C3_A2"])["issues"] == ["voies_requises_absentes"]


@pytest.mark.parametrize(
    "pos,value",
    [
        (192, b"EDF+D"),
        (236, b"-1      "),
        (244, b"NaN     "),
        (252, b"   4"),
        (256 + 104 * 3, b"inf     "),
        (256 + 216 * 3, b"0       "),
        (0, b"X"),
        (184, b"xxx"),
    ],
)
def test_bad_files(tmp_path, pos, value):
    p = synthetic(tmp_path / "a.edf")
    raw = bytearray(p.read_bytes())
    raw[pos : pos + len(value)] = value
    p.write_bytes(raw)
    with pytest.raises(InvalidEDF):
        inspect_edf(p, {}, ["SpO2"])


def test_quality(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("ECG", "ECG", "EDF Annotations"), 1)
    raw = bytearray(p.read_bytes())
    raw[1024:1030] = np.array([100, 100, 110], dtype="<i2").tobytes()
    p.write_bytes(raw)
    r = inspect_edf(p, {}, ["ECG"])
    assert r["status"] == "review" and "moins_de_30_s" in r["issues"]
    assert set(r["channels"][0]["flags"]) == {
        "libelle_absent_ou_ambigu",
        "signal_constant",
        "trop_de_valeurs_aux_bornes",
        "bornes_atteintes",
    }
    assert r["channels"][1]["outside"] == 1 and "unite_incompatible" in r["channels"][1]["flags"]


@pytest.mark.parametrize(
    "mapping",
    [
        {"ECG": "SpO2"},
        {"x": "a"},
        {"ECG": "EDF Annotations"},
        [],
        {"ECG": None},
        {"ECG": 0},
        {"ECG": True},
        {"ECG": 2, "ABD": 2},
    ],
)
def test_bad_profile(mapping):
    with pytest.raises(ValueError):
        profile(mapping)


def test_batch(tmp_path, capsys):
    path = synthetic(tmp_path / "SECRET.EDF", ("LABEL_SECRET", "SpO2", "EDF Annotations"))
    original = path.read_bytes()
    out = tmp_path / "local" / "qc.json"
    cfg = tmp_path / "profile.json"
    cfg.write_text('{"ECG":"LABEL_SECRET"}')
    args = [str(tmp_path), "--out", str(out), "--mapping", str(cfg), "--require", "ECG"]
    assert main(args) == 0
    with pytest.raises(SystemExit):
        main(args)
    assert json.loads(out.read_bytes())["counts"] == {"ok": 1}
    (tmp_path / "a.edf").write_bytes(original[:-1])
    (tmp_path / "b.edf").write_bytes(original + b"extra")
    out2 = tmp_path / "report.json"
    args[2] = str(out2)
    assert main(args) == 1
    assert path.read_bytes() == original
    report = json.loads(out2.read_bytes())
    assert report["counts"] == {"ok": 1, "rejected": 2}
    assert report["files"][0]["issues"] == ["taille_donnees_incoherente"]
    assert "SECRET" not in out2.read_text() + capsys.readouterr().out


def test_multiblock(tmp_path, monkeypatch):
    monkeypatch.setattr("src.data.centre_edf.BLOCK_SAMPLES", 19 * 7)
    p = synthetic(tmp_path / "a.edf")
    parts = list(physical_blocks(p, {}, ["SpO2"]))
    assert len(parts) == 5
    assert parts[0]["SpO2"][:2] == (1, "%")
    samples = np.concatenate([part["SpO2"][2] for part in parts])
    np.testing.assert_array_equal(samples, np.tile([90, 90.5, 91], 10))
    raw = bytearray(p.read_bytes())
    raw[-34:-32] = np.array([101], dtype="<i2").tobytes()
    p.write_bytes(raw)
    assert inspect_edf(p, {}, ["SpO2"])["channels"][1]["outside"] == 1


def test_import_refuses_ambiguous_or_missing(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("ECG", "ECG", "EDF Annotations"))
    for name in ["ECG", "SpO2"]:
        with pytest.raises(InvalidEDF):
            next(physical_blocks(p, {}, [name]))


def set_samples(path, values):
    """Remplace la première voie (2 échantillons par seconde) du fichier synthétique."""
    raw = bytearray(path.read_bytes())
    for k, value in values.items():
        start = 1024 + (k // 2) * 38 + (k % 2) * 2
        raw[start : start + 2] = np.array([value], dtype="<i2").tobytes()
    path.write_bytes(raw)


@pytest.mark.parametrize(("at_limit", "blocked"), [(1, False), (3, False), (4, True)])
def test_a_few_values_at_the_limit_only_warn(tmp_path, at_limit, blocked):
    p = synthetic(tmp_path / "a.edf", ("ECG", "SpO2", "EDF Annotations"))
    set_samples(p, {k: 100 for k in range(at_limit)})  # 60 échantillons : 5 % en vaut 3
    r = inspect_edf(p, {}, ["ECG"])
    assert r["blocking"] == (["trop_de_valeurs_aux_bornes"] if blocked else [])
    assert r["warnings"] == ["bornes_atteintes"]
    assert r["channels"][0]["blocked"] == blocked


def test_alerts_on_other_channels_do_not_block(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("ECG", "SpO2", "EDF Annotations"))
    set_samples(p, {k: 100 for k in range(60)})
    r = inspect_edf(p, {}, ["SpO2"])
    assert r["status"] == "review"
    assert r["blocking"] == r["warnings"] == []


def test_missing_unit_warns_but_wrong_unit_blocks(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("ABD", "ECG", "EDF Annotations"))
    assert inspect_edf(p, {}, ["ECG"])["blocking"] == ["unite_incompatible"]
    raw = p.read_bytes().replace(b"uV      ", b" " * 8, 1)
    p.write_bytes(raw)
    r = inspect_edf(p, {}, ["ABD"])
    assert (r["blocking"], r["warnings"]) == ([], ["unite_absente_ou_inconnue"])


def test_channel_number_resolves_identical_labels(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("Flow", "Flow", "EDF Annotations"))
    with pytest.raises(InvalidEDF, match="ambigue"):
        next(physical_blocks(p, {"NP": "Flow"}, ["NP"]))
    assert inspect_edf(p, {"NP": "Flow"}, ["NP"])["blocking"] == ["libelle_absent_ou_ambigu"]
    assert inspect_edf(p, {"NP": 2}, ["NP"])["blocking"] == []
    assert next(physical_blocks(p, {"NP": 2}, ["NP"]))["NP"][2][0] == 90
    assert inspect_edf(p, {"NP": 9}, ["NP"])["blocking"] == ["voies_requises_absentes"]
    for mapping in ({"NP": 3}, {"NP": 1, "ABD": "Flow"}):  # annotations, ou voie désignée deux fois
        with pytest.raises(InvalidEDF, match="ambigue"):
            inspect_edf(p, mapping, ["NP"])


def test_plain_edf(tmp_path):
    p = synthetic(tmp_path / "a.edf", ("ECG", "SpO2", "Other"))
    raw = bytearray(p.read_bytes())
    raw[192:236] = b" " * 44
    p.write_bytes(raw)
    assert len(inspect_edf(p, {}, ["ECG"])["channels"]) == 3
