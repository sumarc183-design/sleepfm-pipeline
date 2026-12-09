"""Stadification SHHS-1 (plan du 3 décembre 2026) : découpage, lectures, précontrôle et passage de
bout en bout, sur données synthétiques. Aucune donnée NSRR n'est lue."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import compare_staging_shhs1 as ss  # noqa: E402

from src.data.cache_contract import file_sha256  # noqa: E402
from tests.test_compare_staging_mesa import XML, Constant, make_night  # noqa: E402


def write_list(path: Path, subjects: list[str]) -> str:
    path.write_bytes(json.dumps({"cohort": "shhs1", "subjects": subjects}).encode())
    return file_sha256(path)


def make_record(folder: Path, subject: str, channel_qc: dict | None = None) -> None:
    record = {"subject": subject, "npz_sha256": file_sha256(folder / f"{subject}.npz"), "n_epochs": 7}
    if channel_qc is not None:
        record["channel_qc"] = channel_qc
    (folder / f"{subject}.json").write_text(json.dumps(record), encoding="utf-8")


def lists(tmp_path, monkeypatch, train, test, emb):
    """Listes figées synthétiques ; seules les nuits avec NPZ et fiche entrent dans le découpage."""
    train_path, test_path = tmp_path / "train.json", tmp_path / "test.json"
    monkeypatch.setattr(ss, "TRAIN_LIST", train_path)
    monkeypatch.setattr(ss, "TEST_LIST", test_path)
    monkeypatch.setattr(ss, "TRAIN_LIST_SHA256", write_list(train_path, train))
    monkeypatch.setattr(ss, "TEST_LIST_SHA256", write_list(test_path, test))


def test_split_keeps_extracted_nights_in_list_order(tmp_path, monkeypatch):
    rng = np.random.default_rng(0)
    for subject in ("shhs1-200003", "shhs1-200001", "shhs1-200010"):
        make_night(tmp_path, subject, 7, rng)
        make_record(tmp_path, subject)
    lists(tmp_path, monkeypatch, ["shhs1-200003", "shhs1-200002", "shhs1-200001"], ["shhs1-200010"], tmp_path)
    monkeypatch.setattr(ss, "TRAIN_SIZE", 2)
    monkeypatch.setattr(ss, "TEST_SIZE", 1)
    assert ss.load_split(tmp_path) == {"train": ["shhs1-200003", "shhs1-200001"], "test": ["shhs1-200010"]}
    monkeypatch.setattr(ss, "TEST_SIZE", 2)
    with pytest.raises(SystemExit, match="attendues"):
        ss.load_split(tmp_path)
    monkeypatch.setattr(ss, "TEST_LIST_SHA256", "0" * 64)
    with pytest.raises(SystemExit, match="empreinte"):
        ss.load_split(tmp_path)


def test_split_refuses_overlap(tmp_path, monkeypatch):
    rng = np.random.default_rng(0)
    make_night(tmp_path, "shhs1-200001", 7, rng)
    make_record(tmp_path, "shhs1-200001")
    lists(tmp_path, monkeypatch, ["shhs1-200001"], ["shhs1-200001"], tmp_path)
    monkeypatch.setattr(ss, "TRAIN_SIZE", 1)
    monkeypatch.setattr(ss, "TEST_SIZE", 1)
    with pytest.raises(SystemExit, match="communes"):
        ss.load_split(tmp_path)


@pytest.mark.nsrr_lists
def test_real_lists_match_registered_hashes():
    assert file_sha256(ss.TRAIN_LIST) == ss.TRAIN_LIST_SHA256
    assert file_sha256(ss.TEST_LIST) == ss.TEST_LIST_SHA256


def test_transfer_reading_uses_the_fixed_threshold():
    assert ss.transfer_reading({"diff": -0.019}, True) == "transférable"
    assert ss.transfer_reading({"diff": -0.021}, True) == "non transférable"
    assert ss.transfer_reading({"diff": 0.01}, True) == "transférable"
    assert ss.transfer_reading({"diff": 0.0}, False).startswith("non lue")


def test_official_ahi_reads_nsrrid(tmp_path):
    path = tmp_path / "shhs1.csv"
    path.write_text("nsrrid,ahi_a0h3\n200001,12.5\n200002,\n", encoding="utf-8")
    values = ss.official_ahi(path, np.array(["shhs1-200001", "shhs1-200002", "shhs1-200003"]))
    assert values[0] == 12.5 and np.isnan(values[1:]).all()


def synthetic_cohorts(tmp_path, rng):
    """Six nuits SHHS-1 et six nuits MESA, stades et embeddings synthétiques."""
    folders = {name: tmp_path / name for name in ("shhs", "shhs_xml", "mesa", "mesa_xml")}
    for folder in folders.values():
        folder.mkdir()
    shhs = [f"shhs1-{200001 + i}" for i in range(6)]
    mesa = [f"mesa-sleep-{i:04d}" for i in range(1, 7)]
    for subjects, emb, xml in ((shhs, "shhs", "shhs_xml"), (mesa, "mesa", "mesa_xml")):
        for subject in subjects:
            make_night(folders[emb], subject, 7, rng)
            make_record(folders[emb], subject, {"EEG": {"robust_scale": 1.0}})
            (folders[xml] / f"{subject}-nsrr.xml").write_bytes(XML)
    return folders, shhs, mesa


def test_run_end_to_end_on_synthetic_data(tmp_path, monkeypatch):
    rng = np.random.default_rng(1)
    folders, shhs, mesa = synthetic_cohorts(tmp_path, rng)
    csv_path = tmp_path / "shhs1.csv"
    csv_path.write_text("nsrrid,ahi_a0h3\n200004,3.0\n200005,20.0\n", encoding="utf-8")

    def fake_physionet(*_):
        out = {}
        for model, (_, dim) in ss.MODELS.items():
            groups = (np.repeat(["p1", "p2"], 5), np.tile(np.arange(5), 2), np.tile(np.arange(5) * 30.0, 2))
            out[model] = (rng.normal(size=(10, dim)).astype(np.float32), np.array([2] * 10), groups)
        return out

    monkeypatch.setattr(ss.cs, "physionet_train", fake_physionet)
    monkeypatch.setattr(ss, "train_probe", lambda probe, X, y, seed, groups: Constant().fit(y))
    monkeypatch.setattr(ss, "predict_labels", lambda model, X, groups: model.predict(X))
    monkeypatch.setattr(ss, "N_BOOT", 20)
    monkeypatch.setattr(ss, "OUT", tmp_path / "out.json")
    monkeypatch.setattr(ss, "PRIVATE", tmp_path / "prive" / "pred.npz")
    monkeypatch.setattr(ss, "MARKER", tmp_path / "marker.json")

    class Args:
        embeddings, annotations_dir, xml_pattern = folders["shhs"], folders["shhs_xml"], "{subject}-nsrr.xml"
        mesa_embeddings, mesa_annotations_dir = folders["mesa"], folders["mesa_xml"]
        official_csv = csv_path
        physionet_sleepfm_dir = physionet_osf_dir = physionet_split = tmp_path

    # Sonde constante : κ 0 partout ; une référence MESA à 0,5 n'est pas retrouvée pour OSF.
    checked = {
        "split": {"train": shhs[:3], "test": shhs[3:]},
        "mesa_split": {"train": mesa[:3], "test": mesa[3:]},
        "mesa_reference": {"sleepfm": 0.0, "osf": 0.5},
        "environment": {"code_modified": False},
    }
    ss.run(Args, checked, {"plan_sha256": "p", "code_commit": "c"})

    report = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert report["nights"] == {"train": 3, "test": 3}
    assert report["test_windows"] == 18
    expected = {f"{m}/{p}{s}" for m in ss.MODELS for p in ss.PROBES for s in ("", "/physionet")}
    assert set(report["models"]) == expected | {f"{m}/sequence/mesa" for m in ss.MODELS}
    keys = {f"{p}{s}" for p in ss.PROBES for s in ("", "/physionet")} | {"sequence/mesa"}
    assert set(report["difference_osf_minus_sleepfm"]) == keys
    assert "reading" in report["primary"]
    transfer = report["transfer_mesa_to_shhs1_bigru"]
    assert transfer["sleepfm"]["reproduction"]["reproduced"] is True
    assert transfer["sleepfm"]["reading"] == "transférable"
    assert transfer["osf"]["reading"].startswith("non lue")
    assert report["kappa_by_ahi_a0h3_bigru"]["missing_ahi_nights"] == 1
    assert "shhs1-" not in json.dumps(report)  # aucun identifiant de nuit publié
    assert json.loads((tmp_path / "marker.json").read_text(encoding="utf-8"))["state"] == "completed"
    with np.load(tmp_path / "prive" / "pred.npz") as data:
        assert len(data["y"]) == 18 and "osf__sequence__mesa" in data.files


def precheck_setup(tmp_path, monkeypatch):
    rng = np.random.default_rng(2)
    folders, shhs, mesa = synthetic_cohorts(tmp_path, rng)
    for key in ("shhs", "mesa"):
        (folders[key] / "manifest.json").write_text(json.dumps({"cohort": key}), encoding="utf-8")
    lists(tmp_path, monkeypatch, shhs[:3], shhs[3:], folders["shhs"])
    monkeypatch.setattr(ss, "TRAIN_SIZE", 3)
    monkeypatch.setattr(ss, "TEST_SIZE", 3)
    monkeypatch.setattr(ss, "MANIFEST_SHA256", file_sha256(folders["shhs"] / "manifest.json"))
    monkeypatch.setattr(ss.cs, "MANIFEST_SHA256", file_sha256(folders["mesa"] / "manifest.json"))
    monkeypatch.setattr(ss.cs, "load_split", lambda: {"train": mesa[:3], "test": mesa[3:]})
    csv_path = tmp_path / "shhs1.csv"
    csv_path.write_text("nsrrid,ahi_a0h3\n200004,3.0\n", encoding="utf-8")
    mesa_result = tmp_path / "staging_mesa.json"
    mesa_result.write_text(
        json.dumps({"models": {"sleepfm/sequence": {"cohen_kappa": 0.772}, "osf/sequence": {"cohen_kappa": 0.766}}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(ss, "MESA_RESULT", mesa_result)
    pn_split = tmp_path / "pn_split.json"
    pn_split.write_text('{"train": ["tr03-0005"]}', encoding="utf-8")
    pn_s, pn_o = tmp_path / "pn_s", tmp_path / "pn_o"
    for d in (pn_s, pn_o):
        d.mkdir()
        (d / "tr03-0005.npz").write_bytes(b"")
    monkeypatch.setattr(ss, "PLAN", csv_path)
    monkeypatch.setattr(ss, "MARKER", tmp_path / "marker.json")
    monkeypatch.setattr(ss, "run_environment", lambda root: {"code_modified": False, "code_commit": "c"})

    class Args:
        embeddings, annotations_dir, xml_pattern = folders["shhs"], folders["shhs_xml"], "{subject}-nsrr.xml"
        mesa_embeddings, mesa_annotations_dir = folders["mesa"], folders["mesa_xml"]
        official_csv, physionet_split = csv_path, pn_split
        physionet_sleepfm_dir, physionet_osf_dir = pn_s, pn_o

    return Args, shhs


def test_precheck_accepts_valid_inputs(tmp_path, monkeypatch):
    args, _ = precheck_setup(tmp_path, monkeypatch)
    checked = ss.precheck(args)
    assert checked["mesa_reference"] == {"sleepfm": 0.772, "osf": 0.766}
    assert len(checked["split"]["test"]) == 3


@pytest.mark.parametrize("defect", ["npz", "xml", "manifest", "constant", "csv", "mesa", "mesa_result", "marker"])
def test_precheck_refuses_before_the_marker(tmp_path, monkeypatch, defect):
    args, shhs = precheck_setup(tmp_path, monkeypatch)
    if defect == "npz":
        (args.embeddings / f"{shhs[0]}.npz").write_bytes(b"pas un npz")
    elif defect == "xml":
        (args.annotations_dir / f"{shhs[4]}-nsrr.xml").write_bytes(b"<PSGAnnotation>")
    elif defect == "manifest":
        (args.embeddings / "manifest.json").write_text("{}", encoding="utf-8")
    elif defect == "constant":
        make_record(args.embeddings, shhs[1], {"AIRFLOW": {"robust_scale": 0.0}})
    elif defect == "csv":
        args.official_csv.write_text("nsrrid,ahi_a0h4\n", encoding="utf-8")
    elif defect == "mesa":
        (args.mesa_annotations_dir / "mesa-sleep-0002-nsrr.xml").unlink()
    elif defect == "mesa_result":
        ss.MESA_RESULT.write_text("{}", encoding="utf-8")
    else:
        ss.MARKER.write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        ss.precheck(args)
    if defect != "marker":
        assert not ss.MARKER.exists()


def test_marker_is_created_exclusively(tmp_path, monkeypatch):
    monkeypatch.setattr(ss, "MARKER", tmp_path / "marker.json")
    monkeypatch.setattr(ss, "PLAN", tmp_path / "plan.md")
    ss.PLAN.write_text("plan", encoding="utf-8")
    calls = []
    monkeypatch.setattr(ss, "precheck", lambda a: {"environment": {"code_commit": "c"}})
    monkeypatch.setattr(ss, "run", lambda *a: calls.append(1))
    monkeypatch.setattr(sys, "argv", ["compare_staging_shhs1.py"])
    ss.main()
    assert calls == [1] and json.loads(ss.MARKER.read_text(encoding="utf-8"))["state"] == "started"
    with pytest.raises(FileExistsError):
        ss.main()
    assert calls == [1]
