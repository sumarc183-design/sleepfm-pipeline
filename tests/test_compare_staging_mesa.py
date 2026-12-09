import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import compare_staging_mesa as cs  # noqa: E402

from src.data.cache_contract import file_sha256  # noqa: E402
from src.data.nsrr_annotations import parse_nsrr_xml  # noqa: E402
from tests.test_nsrr_annotations import document, scored  # noqa: E402

XML = document(
    scored("Stages|Stages", "Wake|0", 0, 60),
    scored("Stages|Stages", "Stage 1 sleep|1", 60, 30),
    scored("Stages|Stages", "Stage 3 sleep|3", 90, 30),
    scored("Stages|Stages", "Stage 4 sleep|4", 120, 30),
    scored("Stages|Stages", "Unscored|9", 150, 30),
    scored("Stages|Stages", "REM sleep|5", 180, 30),
)


def test_night_labels_maps_stages_and_marks_unscored():
    labels = cs.night_labels(np.arange(7) * 30.0, parse_nsrr_xml(XML))
    assert labels.tolist() == [0, 0, 1, 3, 3, -1, 4]


def test_night_labels_refuses_off_grid_windows():
    with pytest.raises(ValueError):
        cs.night_labels(np.array([0.0, 45.0]), parse_nsrr_xml(XML))


def test_reading_follows_the_confidence_interval():
    assert cs.reading([0.01, 0.05]) == "OSF au-dessus"
    assert cs.reading([-0.05, -0.01]) == "SleepFM au-dessus"
    assert cs.reading([-0.01, 0.02]) == "aucune différence démontrée"


def test_ahi_category_bins_and_missing():
    values = np.array([0.0, 4.99, 5.0, 14.9, 15.0, 29.9, 30.0, np.nan])
    assert cs.ahi_category(values).tolist() == [0, 0, 1, 1, 2, 2, 3, -1]


def write_split(path: Path, train: list[str], test: list[str]) -> str:
    path.write_bytes(json.dumps({"train": train, "test": test}).encode())
    return file_sha256(path)


def test_load_split_checks_hash_sizes_and_overlap(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, "TEST_SIZE", 2)
    monkeypatch.setattr(cs, "TRAIN_SIZE", 3)
    good = tmp_path / "split.json"
    sha = write_split(good, ["a", "b", "c"], ["d", "e"])
    assert cs.load_split(good, sha)["test"] == ["d", "e"]
    with pytest.raises(SystemExit):
        cs.load_split(good, "0" * 64)
    overlap = tmp_path / "overlap.json"
    with pytest.raises(SystemExit):
        cs.load_split(overlap, write_split(overlap, ["a", "b", "d"], ["d", "e"]))
    short = tmp_path / "short.json"
    with pytest.raises(SystemExit):
        cs.load_split(short, write_split(short, ["a", "b"], ["d", "e"]))


@pytest.mark.nsrr_lists
def test_real_split_matches_registered_hash():
    split = cs.load_split()
    assert len(split["test"]) == 500 and len(split["train"]) == 1556


def make_night(folder: Path, subject: str, n: int, rng) -> None:
    np.savez(
        folder / f"{subject}.npz",
        epoch_idx=np.arange(n),
        onset_s=np.arange(n) * 30.0,
        X_sleepfm=rng.normal(size=(n, 1536)).astype(np.float32),
        X_osf=rng.normal(size=(n, 768)).astype(np.float32),
    )


def test_labels_and_parts_keep_the_same_windows_for_both_models(tmp_path):
    rng = np.random.default_rng(0)
    xml_dir = tmp_path / "xml"
    xml_dir.mkdir()
    for subject in ("mesa-sleep-0001", "mesa-sleep-0002"):
        make_night(tmp_path, subject, 7, rng)
        (xml_dir / f"{subject}-nsrr.xml").write_bytes(XML)
    unscored = document(scored("Stages|Stages", "Unscored|9", 0, 210))
    make_night(tmp_path, "mesa-sleep-0003", 7, rng)
    (xml_dir / "mesa-sleep-0003-nsrr.xml").write_bytes(unscored)

    subjects = ["mesa-sleep-0001", "mesa-sleep-0002", "mesa-sleep-0003"]
    labels, excluded = cs.mesa_labels(subjects, tmp_path, xml_dir, "{subject}-nsrr.xml")
    assert excluded["no_scored_window"] == ["mesa-sleep-0003"]
    assert excluded["unscored_windows"] == 2 + 7

    Xs, ys, gs = cs.mesa_part(subjects, labels, tmp_path, "sleepfm")
    Xo, yo, go = cs.mesa_part(subjects, labels, tmp_path, "osf")
    assert Xs.shape == (12, 1536) and Xo.shape == (12, 768)
    assert Xs.dtype == np.float32
    assert np.array_equal(ys, yo) and np.array_equal(gs[1], go[1])
    assert ys.tolist() == [0, 0, 1, 3, 3, 4] * 2
    assert 5 not in gs[1][:6]
    with np.load(tmp_path / "mesa-sleep-0001.npz") as data:
        assert np.array_equal(Xs[:5], data["X_sleepfm"][:5])


def test_kappa_by_category_counts_nights():
    y = np.array([0, 1, 2, 0, 1, 2])
    subjects = np.array(["a", "a", "a", "b", "b", "b"])
    out = cs.kappa_by_category(y, {"m": y.copy()}, subjects, {"a": 0, "b": -1})
    assert out["<5"]["nights"] == 1 and out["<5"]["m"] == pytest.approx(1.0)
    assert out["missing_ahi_nights"] == 1
    assert "m" not in out[">=30"]


class Constant:
    """Sonde factice : prédit le stade le plus fréquent (aucune donnée réelle n'est apprise)."""

    def fit(self, y):
        self.value = int(np.bincount(y).argmax())
        return self

    def predict(self, X):
        return np.full(len(X), self.value)


def test_run_end_to_end_on_synthetic_data(tmp_path, monkeypatch):
    rng = np.random.default_rng(1)
    xml_dir = tmp_path / "xml"
    xml_dir.mkdir()
    subjects = [f"mesa-sleep-{i:04d}" for i in range(1, 7)]
    for subject in subjects:
        make_night(tmp_path, subject, 7, rng)
        (xml_dir / f"{subject}-nsrr.xml").write_bytes(XML)
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    csv_path = tmp_path / "mesa.csv"
    csv_path.write_text("mesaid,ahi_a0h3\n4,3.0\n5,20.0\n", encoding="utf-8")

    def fake_physionet(*_):
        out = {}
        for model, (_, dim) in cs.MODELS.items():
            groups = (np.repeat(["p1", "p2"], 5), np.tile(np.arange(5), 2), np.tile(np.arange(5) * 30.0, 2))
            out[model] = (rng.normal(size=(10, dim)).astype(np.float32), np.array([2] * 10), groups)
        return out

    monkeypatch.setattr(cs, "physionet_train", fake_physionet)
    monkeypatch.setattr(cs, "train_probe", lambda probe, X, y, seed, groups: Constant().fit(y))
    monkeypatch.setattr(cs, "predict_labels", lambda model, X, groups: model.predict(X))
    monkeypatch.setattr(cs, "N_BOOT", 20)
    monkeypatch.setattr(cs, "OUT", tmp_path / "out.json")
    monkeypatch.setattr(cs, "PRIVATE", tmp_path / "prive" / "pred.npz")
    monkeypatch.setattr(cs, "MARKER", tmp_path / "marker.json")

    class Args:
        embeddings, annotations_dir, xml_pattern = tmp_path, xml_dir, "{subject}-nsrr.xml"
        official_csv = csv_path
        physionet_sleepfm_dir = physionet_osf_dir = physionet_split = tmp_path

    split = {"train": subjects[:3], "test": subjects[3:]}
    cs.run(Args, split, {"plan_sha256": "p", "split_sha256": "s", "code_commit": "c"}, {"code_modified": False})

    report = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert report["nights"] == {"train": 3, "test": 3}
    assert report["test_windows"] == 18
    assert report["excluded"]["unscored_windows"] == 6
    assert set(report["models"]) == {f"{m}/{p}{s}" for m in cs.MODELS for p in cs.PROBES for s in ("", "/physionet")}
    assert "reading" in report["primary"]
    assert report["kappa_by_ahi_a0h3_bigru"]["missing_ahi_nights"] == 1
    assert json.loads((tmp_path / "marker.json").read_text(encoding="utf-8"))["state"] == "completed"
    with np.load(tmp_path / "prive" / "pred.npz") as data:
        assert len(data["y"]) == 18 and "osf__sequence__physionet" in data.files


def precheck_setup(tmp_path, monkeypatch):
    """Entrées synthétiques valides pour le précontrôle (audit du 27-11)."""
    rng = np.random.default_rng(2)
    emb, xml_dir, pn_s, pn_o = (tmp_path / d for d in ("emb", "xml", "pn_s", "pn_o"))
    for d in (emb, xml_dir, pn_s, pn_o):
        d.mkdir()
    subjects = [f"mesa-sleep-{i:04d}" for i in range(1, 5)]
    for subject in subjects:
        make_night(emb, subject, 7, rng)
        npz = emb / f"{subject}.npz"
        record = {"subject": subject, "npz_sha256": file_sha256(npz), "n_epochs": 7}
        (emb / f"{subject}.json").write_text(json.dumps(record), encoding="utf-8")
        (xml_dir / f"{subject}-nsrr.xml").write_bytes(XML)
    (emb / "manifest.json").write_text('{"cohort": "mesa"}', encoding="utf-8")
    csv_path = tmp_path / "mesa.csv"
    csv_path.write_text("mesaid,ahi_a0h3\n3,4.0\n4,20.0\n", encoding="utf-8")
    pn_split = tmp_path / "pn_split.json"
    pn_split.write_text('{"train": ["tr03-0005"]}', encoding="utf-8")
    for d in (pn_s, pn_o):
        (d / "tr03-0005.npz").write_bytes(b"")
    split = {"train": subjects[:2], "test": subjects[2:]}
    monkeypatch.setattr(cs, "load_split", lambda: split)
    monkeypatch.setattr(cs, "PLAN", csv_path)
    monkeypatch.setattr(cs, "MARKER", tmp_path / "marker.json")
    monkeypatch.setattr(cs, "MANIFEST_SHA256", file_sha256(emb / "manifest.json"))
    monkeypatch.setattr(cs, "run_environment", lambda root: {"code_modified": False, "code_commit": "c"})

    class Args:
        embeddings, annotations_dir, xml_pattern = emb, xml_dir, "{subject}-nsrr.xml"
        official_csv, physionet_split = csv_path, pn_split
        physionet_sleepfm_dir, physionet_osf_dir = pn_s, pn_o

    return Args, subjects


def test_precheck_accepts_valid_inputs(tmp_path, monkeypatch):
    args, _ = precheck_setup(tmp_path, monkeypatch)
    assert cs.precheck(args)["environment"]["code_modified"] is False


@pytest.mark.parametrize("defect", ["npz", "xml", "manifest", "csv", "physionet"])
def test_precheck_rereads_every_input_before_the_marker(tmp_path, monkeypatch, defect):
    args, subjects = precheck_setup(tmp_path, monkeypatch)
    if defect == "npz":
        (args.embeddings / f"{subjects[0]}.npz").write_bytes(b"pas un npz")
    elif defect == "xml":
        (args.annotations_dir / f"{subjects[1]}-nsrr.xml").write_bytes(b"<PSGAnnotation>")
    elif defect == "manifest":
        (args.embeddings / "manifest.json").unlink()
    elif defect == "csv":
        args.official_csv.write_text("mesaid,ahi_a0h3\n", encoding="utf-8")
    else:
        (args.physionet_osf_dir / "tr03-0005.npz").unlink()
    with pytest.raises(SystemExit):
        cs.precheck(args)
    assert not cs.MARKER.exists()


def test_marker_is_created_exclusively(tmp_path, monkeypatch):
    args, _ = precheck_setup(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(cs, "precheck", lambda a: {"split": {}, "environment": {"code_commit": "c"}})
    monkeypatch.setattr(cs, "run", lambda *a: calls.append(1))
    monkeypatch.setattr(sys, "argv", ["compare_staging_mesa.py"])
    cs.main()
    assert calls == [1] and json.loads(cs.MARKER.read_text(encoding="utf-8"))["state"] == "started"
    with pytest.raises(FileExistsError):
        cs.main()
    assert calls == [1]
