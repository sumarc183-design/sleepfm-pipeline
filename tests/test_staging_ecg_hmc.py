"""Stades avec l'ECG seul à La Haye : manifeste, mesures et essai à blanc du passage, sur des données fictives."""

import json

import numpy as np
import pytest

from scripts import evaluate_staging_ecg_hmc as ev


def test_the_manifest_must_describe_the_ecg_variant_with_the_current_code(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "x"})
    (tmp_path / "SN001.npz").write_bytes(b"a")
    nights = {"SN001": {"cache_sha256": ev.file_sha256(tmp_path / "SN001.npz")}}
    manifest = {"variante": "ecg", "voies_gardees": ["ECG"], "code_sha256": {"code": "x"}, "nuits": nights}
    (tmp_path / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert ev.manifest_problems(tmp_path, ["SN001"]) == []
    assert any("absente" in p for p in ev.manifest_problems(tmp_path, ["SN001", "SN002"]))
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "y"})
    assert any("autre code" in p for p in ev.manifest_problems(tmp_path, ["SN001"]))


def test_the_evaluation_reads_sleep_time_against_recording_time():
    rng = np.random.default_rng(2)
    subjects = np.repeat([f"SN{i:03}" for i in range(10)], 80)
    y = rng.choice(5, size=subjects.size, p=[0.5, 0.05, 0.3, 0.05, 0.1])
    noisy = np.where(rng.random(y.size) < 0.2, rng.choice(5, size=y.size), y)
    fitted = {"ecg": {n: [noisy] * len(s) for n, s in ev.SIZES.items()},
              "complet": {n: [y] * len(s) for n, s in ev.SIZES.items()}}  # fmt: skip
    out = ev.evaluate(y, subjects, fitted, n_boot=200)
    assert out["primary"]["ecg_abs_error_min"] < out["primary"]["recording_time_abs_error_min"]
    assert "avec l'ECG seul" in out["primary"]["reading"]
    assert out["by_size"]["100"]["kappa_ecg_minus_complet"]["cohen_kappa"]["diff"] < 0


def test_a_dry_run_of_the_single_pass_on_fictitious_nights(tmp_path, monkeypatch):
    rng = np.random.default_rng(4)
    subjects = [f"SN{i:03}" for i in range(1, 13)]
    dirs = ev.folders(tmp_path)
    for folder in dirs.values():
        folder.mkdir()
        for s in subjects:
            np.savez(folder / f"{s}.npz", X_osf=rng.normal(size=(40, 8)), onset_s=30.0 * np.arange(40),
                     epoch_idx=np.arange(40))  # fmt: skip
    nights = {s: {"cache_sha256": ev.file_sha256(dirs["ecg"] / f"{s}.npz"), "secondes": 20.0} for s in subjects}
    manifest = {"variante": "ecg", "voies_gardees": ["ECG"], "code_sha256": ev.code_sha256(), "nuits": nights}
    (dirs["ecg"] / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    sha = ev.hmc.folds_sha256(ev.hmc.folds(subjects))
    monkeypatch.setattr(ev, "N_NIGHTS", 12)
    monkeypatch.setattr(ev, "FOLDS_SHA256", sha)
    monkeypatch.setattr(ev, "SIZES", {3: (1, 2), 8: (1,)})
    monkeypatch.setattr(ev, "PRIMARY_SIZE", 8)
    labels = {s: rng.choice(5, size=40).astype(np.int8) for s in subjects}
    monkeypatch.setattr(ev.hmc, "read_stages", lambda path, n: labels[path.name.split("_")[0]])
    monkeypatch.setattr(ev.hmc.ct, "fit_predict", lambda method, train, test: np.ones(len(test[0]), dtype=np.int64))
    plan = tmp_path / "plan.md"
    plan.write_text(f"# Plan\n\n## Gel du plan\n\n- {sha}\n- {ev.file_sha256(dirs['ecg'] / 'nuits.json')}\n")
    monkeypatch.setattr(ev, "PLAN", plan)
    monkeypatch.setattr(ev, "MARKER", tmp_path / "marqueur.json")
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ev, "run_environment", lambda root: {"code_modified": False, "code_commit": "fictif"})
    monkeypatch.setattr(ev, "private_output_blocker", lambda private, public: None)
    out, private = tmp_path / "rapport.json", tmp_path / "prive.npz"
    argv = ["x", "--embeddings", str(tmp_path), "--annotations", str(tmp_path), "--out", str(out),
            "--private", str(private)]  # fmt: skip
    monkeypatch.setattr("sys.argv", argv)
    ev.main()
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["nights"] == 12 and report["primary"]["nights"] == 12
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    assert not any(s in out.read_text(encoding="utf-8") for s in subjects)
    with pytest.raises(SystemExit):
        ev.main()
