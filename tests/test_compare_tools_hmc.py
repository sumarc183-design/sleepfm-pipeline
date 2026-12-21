"""Second centre (HMC) : lecture des stades, plis, passage complet sur données synthétiques."""

import json
from argparse import Namespace

import numpy as np
import pytest

from scripts import compare_tools_hmc as ch
from src.data.tool_predictions import SLEEPYLAND_MODELS

HEADER = "Date, Time, Recording onset, Duration, Annotation, Linked channel\n"


def scoring(stages):
    names = ["W", "N1", "N2", "N3", "R"]
    rows = [f"01.01.01, 23.00.00, {30 * i}, 30, Sleep stage {names[s]}, \n" for i, s in enumerate(stages)]
    rows.insert(1, "01.01.01, 23.00.03, 33.43, 0, Lights off, EEG F4-A1\n")
    return HEADER + "".join(rows)


def test_read_stages_ignores_lights_and_marks_unscored(tmp_path):
    path = tmp_path / "s.txt"
    path.write_text(scoring([0, 1, 2, 3, 4]), encoding="utf-8")
    assert ch.read_stages(path, 7).tolist() == [0, 1, 2, 3, 4, -1, -1]
    assert ch.read_stages(path, 3).tolist() == [0, 1, 2]


@pytest.mark.parametrize("row", ["x, x, 15, 30, Sleep stage W, ", "x, x, 0, 30, Sleep stage ?, "])
def test_unexpected_scoring_is_refused(tmp_path, row):
    path = tmp_path / "s.txt"
    path.write_text(HEADER + row + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hors format"):
        ch.read_stages(path, 5)


def test_folds_leave_at_least_one_hundred_nights():
    subjects = [f"SN{i:03d}" for i in range(ch.N_NIGHTS)]
    split = ch.folds(subjects)
    assert sorted(s for f in split for s in f["test"]) == subjects
    assert all(not set(f["test"]) & set(f["adaptation"]) and len(f["adaptation"]) >= 100 for f in split)
    assert ch.folds_sha256(split) == ch.folds_sha256(ch.folds(subjects))


def test_full_run_on_synthetic_nights(tmp_path, monkeypatch):
    rng = np.random.default_rng(0)
    for folder in ("emb", "ann", "tools/sleepyland", "tools/yasa"):
        (tmp_path / folder).mkdir(parents=True)
    subjects = [f"SN{i:03d}" for i in range(9)]
    manifest = {"nuits": {s: {} for s in subjects}, "refus": {}}
    (tmp_path / "tools/nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    for s in subjects:
        y = np.repeat(rng.permutation(5), 8)
        hot = np.eye(5)[y]
        np.savez(
            tmp_path / f"emb/{s}.npz",
            X_osf=(hot + rng.normal(0, 0.3, hot.shape)).astype(np.float32),
            onset_s=30.0 * np.arange(40),
            epoch_idx=np.arange(40),
        )
        noisy = np.full((40, 5), 0.2)
        np.savez(tmp_path / f"tools/sleepyland/{s}.npz", **{m: noisy for m in SLEEPYLAND_MODELS})
        np.savez(tmp_path / f"tools/yasa/{s}.npz", yasa=noisy, features=hot, feature_names=np.array(list("abcde")))
        (tmp_path / f"ann/{s}_sleepscoring.txt").write_text(scoring(y), encoding="utf-8")
    monkeypatch.setattr(ch, "SIZES", {4: (1, 2), 6: (1,)})
    monkeypatch.setattr(ch, "N_NIGHTS", 9)
    monkeypatch.setattr(ch.ct, "PRIMARY_SIZE", 6)
    monkeypatch.setattr(ch.ct, "CONTROLS", ())
    monkeypatch.setattr(ch, "METHODS", ("osf",))
    args = Namespace(
        embeddings=tmp_path / "emb",
        annotations=tmp_path / "ann",
        tools=tmp_path / "tools",
        out=tmp_path / "out.json",
        private=tmp_path / "p/out.npz",
    )
    checked = ch.precheck(args)
    assert any("plan" in b for b in checked["blockers"])
    report = ch.run(args, checked)
    assert report["windows"] == 9 * 40 and args.out.exists()
    assert report["primary"]["kappa_gap"]["yasa"]["diff"] > 0.5


def test_precheck_stops_when_yasa_features_change_order(tmp_path, monkeypatch):
    (tmp_path / "emb").mkdir()
    for s in ("SN001", "SN002"):
        (tmp_path / "emb" / f"{s}.npz").write_bytes(b"")
    names = {"SN001": ["a", "b"], "SN002": ["b", "a"]}
    monkeypatch.setattr(ch, "N_NIGHTS", 2)
    monkeypatch.setattr(ch, "folds", lambda subjects: {s: 0 for s in subjects})
    monkeypatch.setattr(ch, "folds_sha256", lambda split: "x")
    monkeypatch.setattr(ch, "read_stages", lambda path, n: np.zeros(n, dtype=np.int8))
    monkeypatch.setattr(ch.ct, "load_night", lambda args, s: {"onset": np.zeros(3), "feature_names": names[s]})
    args = Namespace(embeddings=tmp_path / "emb", annotations=tmp_path, tools=tmp_path, out=tmp_path / "o.json")
    with pytest.raises(SystemExit, match="caractéristiques de YASA"):
        ch.precheck(args)


def test_hmc_precheck_opens_no_annotation_before_the_freeze(tmp_path, monkeypatch):
    (tmp_path / "emb").mkdir()
    for s in ("SN001", "SN002"):
        (tmp_path / "emb" / f"{s}.npz").write_bytes(b"")
    monkeypatch.setattr(ch, "N_NIGHTS", 2)
    monkeypatch.setattr(ch, "PLAN", tmp_path / "plan.md")
    monkeypatch.setattr(ch, "MARKER", tmp_path / "m.json")
    monkeypatch.setattr(ch, "folds", lambda subjects: {s: 0 for s in subjects})
    monkeypatch.setattr(ch, "folds_sha256", lambda split: "x" * 64)
    monkeypatch.setattr(ch.ct, "load_night", lambda args, s: {"onset": np.zeros(3), "feature_names": ["a"]})

    def too_early(path, n):
        raise AssertionError("annotation ouverte avant le gel")

    monkeypatch.setattr(ch, "read_stages", too_early)
    args = Namespace(
        embeddings=tmp_path / "emb",
        annotations=tmp_path,
        tools=tmp_path,
        out=tmp_path / "o.json",
        private=tmp_path / "p.npz",
    )
    assert any("non gelé" in b for b in ch.precheck(args)["blockers"])
