"""Stades sans EEG sur MESA : liste des nuits, manifeste, lecture fixée et passage à blanc, sur des données fictives."""

import json

import numpy as np
import pytest

from scripts import embed_osf_reduced_mesa as emb
from scripts import evaluate_staging_polygraphy_mesa as ev


def test_the_variants_and_preparation_are_those_of_athens_and_of_the_november_run():
    assert emb.VARIANTS["polygraphie"] == ("ECG", "ABD", "CHEST", "AIRFLOW") and emb.VARIANTS["ecg"] == ("ECG",)
    path = ev.ROOT / "embeddings/nsrr_mesa/manifest.json"
    if not path.is_file():
        pytest.skip("représentations MESA locales absentes (données NSRR, jamais dans le dépôt ni la CI)")
    assert json.loads(path.read_text(encoding="utf-8"))["respiratory_rule"] == emb.RULE


def test_the_reading_follows_the_plan():
    assert ev.verdict({"diff": -40.0, "ci95": [-55.0, -25.0]}).endswith("sur MESA")
    assert ev.verdict({"diff": -8.0, "ci95": [-12.0, -3.0]}).startswith("plus juste, mais")
    assert ev.verdict({"diff": -8.0, "ci95": [-20.0, 2.0]}).startswith("aucun gain")


def test_the_night_list_must_have_100_test_and_200_adaptation_nights_without_overlap(tmp_path):
    path = tmp_path / "nuits.json"
    test, adaptation = [f"t{i}" for i in range(100)], [f"a{i}" for i in range(200)]
    path.write_text(json.dumps({"test": test, "adaptation": adaptation}), encoding="utf-8")
    assert ev.read_nights(path) == {"test": sorted(test), "adaptation": sorted(adaptation)}
    for bad in ({"test": test[:99], "adaptation": adaptation}, {"test": test, "adaptation": adaptation[:199] + ["t0"]}):
        path.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(SystemExit):
            ev.read_nights(path)


def test_a_manifest_is_refused_for_another_night_list_or_code(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "x"})
    (tmp_path / "A.npz").write_bytes(b"A")
    nights = {"A": {"cache_sha256": ev.file_sha256(tmp_path / "A.npz")}}
    manifest = {"variante": "ecg", "voies_gardees": ["ECG"], "nuits_sha256": "l1", "code_sha256": {"code": "x"},
                "nuits": nights}  # fmt: skip
    (tmp_path / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert ev.manifest_problems(tmp_path, "ecg", ["A"], "l1") == []
    assert any("liste" in p for p in ev.manifest_problems(tmp_path, "ecg", ["A"], "l2"))
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "y"})
    assert any("autre code" in p for p in ev.manifest_problems(tmp_path, "ecg", ["A"], "l1"))


def test_a_dry_run_of_the_single_pass_on_fictitious_nights(tmp_path, monkeypatch):
    """Toute la chaîne de `main`, sonde remplacée, 12 nuits fictives : rapport, marqueur, sortie privée."""
    rng = np.random.default_rng(5)
    subjects = [f"mesa-sleep-{i:04}" for i in range(1, 13)]
    split = {"test": subjects[:4], "adaptation": subjects[4:]}
    nights_file = tmp_path / "nuits.json"
    nights_file.write_text(json.dumps(split), encoding="utf-8")
    monkeypatch.setattr(ev, "N_TEST", 4)
    monkeypatch.setattr(ev, "N_ADAPTATION", 8)
    dirs = ev.folders(tmp_path)
    for folder in dirs.values():
        folder.mkdir()
    (tmp_path / "xml").mkdir()
    for s in subjects:
        for folder in dirs.values():
            np.savez(folder / f"{s}.npz", X_osf=rng.normal(size=(60, 8)), onset_s=30.0 * np.arange(60),
                     epoch_idx=np.arange(60))  # fmt: skip
        (tmp_path / "xml" / f"{s}-nsrr.xml").write_text(s, encoding="utf-8")
    for variant in ev.REDUCED:
        nights = {s: {"cache_sha256": ev.file_sha256(dirs[variant] / f"{s}.npz"), "secondes": 80.0} for s in subjects}
        manifest = {"variante": variant, "voies_gardees": list(emb.VARIANTS[variant]), "code_sha256": ev.code_sha256(),
                    "nuits_sha256": ev.file_sha256(nights_file), "nuits": nights, "refus": {}}  # fmt: skip
        (dirs[variant] / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(ev, "SIZES", {4: (1, 2), 8: (1,)})
    monkeypatch.setattr(ev, "PRIMARY_SIZE", 4)
    labels = {s: rng.choice(5, size=60) for s in subjects}
    monkeypatch.setattr(ev, "parse_nsrr_xml", lambda path: path.read_text(encoding="utf-8"))
    monkeypatch.setattr(ev, "night_labels", lambda onset, subject: labels[subject].astype(np.int8))
    monkeypatch.setattr(ev, "fit_predict", lambda method, train, test: np.ones(len(test[0]), dtype=np.int64))
    dataset = tmp_path / "mesa.csv"
    dataset.write_text("mesaid,ahi_a0h3\n" + "".join(f"{i},20\n" for i in range(1, 13)), encoding="utf-8")
    shas = [ev.file_sha256(nights_file)] + [ev.file_sha256(dirs[v] / "nuits.json") for v in ev.REDUCED]
    plan = tmp_path / "plan.md"
    plan.write_text("# Plan\n\n## Gel du plan\n\n" + "\n".join(f"- {s}" for s in shas) + "\n", encoding="utf-8")
    monkeypatch.setattr(ev, "PLAN", plan)
    monkeypatch.setattr(ev, "MARKER", tmp_path / "marqueur.json")
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ev, "run_environment", lambda root: {"code_modified": False, "code_commit": "fictif"})
    monkeypatch.setattr(ev, "private_output_blocker", lambda private, public: None)
    out, private = tmp_path / "rapport.json", tmp_path / "prive.npz"
    argv = ["x", "--embeddings", str(tmp_path), "--nights", str(nights_file), "--annotations", str(tmp_path / "xml"),
            "--dataset", str(dataset), "--out", str(out), "--private", str(private)]  # fmt: skip
    monkeypatch.setattr("sys.argv", argv)
    ev.main()
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["nights"] == {"adaptation": 8, "test": 4} and report["primary"]["nights"] == 4
    assert report["ahi"]["nights"] == 4 and report["ahi"]["column"] == "ahi_a0h3"
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    assert report["private_sha256"] == ev.file_sha256(private)
    assert not any(s in out.read_text(encoding="utf-8") for s in subjects)  # aucun identifiant de nuit
    with pytest.raises(SystemExit):
        ev.main()  # second passage refusé
