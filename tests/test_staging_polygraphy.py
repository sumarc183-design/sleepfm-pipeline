"""Stades sans EEG à Athènes : voies gardées, manifeste, lecture fixée et mesures, sur des données fictives."""

import json

import numpy as np
import pytest

from scripts import embed_osf_reduced_psgaudio as emb
from scripts import evaluate_staging_polygraphy_psgaudio as ev
from src.data.extract_physionet2018 import ALL_CHANNELS


def test_only_the_kept_channels_survive_and_the_input_is_not_changed():
    epochs = np.random.default_rng(0).normal(size=(3, len(ALL_CHANNELS), 7680)).astype(np.float32)
    before = epochs.copy()
    kept = emb.keep_channels(epochs, emb.VARIANTS["polygraphie"])
    for i, name in enumerate(ALL_CHANNELS):
        expected = epochs[:, i] if name in ("ECG", "ABD", "CHEST", "AIRFLOW") else 0
        np.testing.assert_array_equal(kept[:, i], expected)
    np.testing.assert_array_equal(epochs, before)
    np.testing.assert_array_equal(emb.keep_channels(epochs, emb.VARIANTS["complet"]), epochs)
    with pytest.raises(ValueError, match="inconnues"):
        emb.keep_channels(epochs, ("SpO2",))


def test_a_cache_is_skipped_only_with_matching_hashes(tmp_path):
    source, cache = tmp_path / "n.edf", tmp_path / "n.npz"
    source.write_bytes(b"source")
    cache.write_bytes(b"cache")
    files = dict(zip(emb.FILE_KEYS, (source, cache), strict=True))
    entry = {k: emb.file_sha256(p) for k, p in files.items()}
    assert emb.unchanged(entry, files) and not emb.unchanged({}, files)
    source.write_bytes(b"autre source")
    assert not emb.unchanged(entry, files)


def test_the_full_variant_check_accepts_rounding_and_refuses_other_windows(tmp_path):
    X = np.random.default_rng(1).normal(size=(4, 8))
    onsets = 30.0 * np.arange(4)
    reference = tmp_path / "r.npz"
    np.savez(reference, X_osf=(X + 1e-4).astype(np.float32), onset_s=onsets)
    assert emb.check_against_reference(X, onsets, reference) > 0.9999
    with pytest.raises(ValueError, match="Fenêtres"):
        emb.check_against_reference(X, onsets + 30, reference)
    np.savez(reference, X_osf=-X, onset_s=onsets)
    with pytest.raises(ValueError, match="cosinus"):
        emb.check_against_reference(X, onsets, reference)


def test_the_reading_follows_the_plan():
    assert ev.verdict({"diff": -40.0, "ci95": [-55.0, -25.0]}).startswith("la durée de sommeil estimée sans EEG")
    assert ev.verdict({"diff": -8.0, "ci95": [-12.0, -3.0]}).startswith("plus juste, mais")
    assert ev.verdict({"diff": -8.0, "ci95": [-20.0, 2.0]}).startswith("aucun gain")


def test_the_freeze_section_must_hold_every_hash():
    text = "# Plan\n\n## Gel du plan\n\n- aaa\n- bbb\n\n## Après\n\nccc\n"
    assert ev.freeze_blocker(text, ["aaa", "bbb"]) is None
    assert "ccc" in ev.freeze_blocker(text, ["aaa", "ccc"])
    assert "non gelé" in ev.freeze_blocker("# Plan\n", ["aaa"])


def test_a_manifest_is_refused_if_incomplete_or_from_other_code(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "x"})
    for s in ("A", "B"):
        (tmp_path / f"{s}.npz").write_bytes(s.encode())
    nights = {s: {"cache_sha256": ev.file_sha256(tmp_path / f"{s}.npz")} for s in ("A", "B")}
    manifest = {"variante": "ecg", "voies_gardees": ["ECG"], "code_sha256": {"code": "x"}, "nuits": nights}
    (tmp_path / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert ev.manifest_problems(tmp_path, "ecg", ["A", "B"]) == []
    assert any("absente" in p for p in ev.manifest_problems(tmp_path, "ecg", ["A", "B", "C"]))
    (tmp_path / "B.npz").write_bytes(b"autre")
    assert any("modifié" in p for p in ev.manifest_problems(tmp_path, "ecg", ["A", "B"]))
    monkeypatch.setattr(ev, "code_sha256", lambda: {"code": "y"})
    assert any("autre code" in p for p in ev.manifest_problems(tmp_path, "ecg", ["A"]))


# Nuits fictives : l'IAH estimé et l'IAH de référence n'ont parfois qu'une classe de sévérité en commun, et le κ y est
# indéfini (NaN, voulu). Sur les vraies nuits d'Athènes, plusieurs classes : κ 0,905
# (results/staging_polygraphy_psgaudio.json).
SINGLE_CLASS = pytest.mark.filterwarnings(
    "ignore:.*cohen_kappa_score. is undefined:sklearn.exceptions.UndefinedMetricWarning"
)


@SINGLE_CLASS
def test_the_evaluation_compares_sleep_time_with_recording_time():
    rng = np.random.default_rng(3)
    subjects = np.repeat([f"S{i:02}" for i in range(12)], 100)
    y = rng.choice(5, size=subjects.size, p=[0.4, 0.1, 0.3, 0.1, 0.1])  # beaucoup d'éveil au lit
    perfect = y.copy()
    noisy = np.where(rng.random(y.size) < 0.3, rng.choice(5, size=y.size), y)
    fitted = {m: {size: [perfect if m == "complet" else noisy] * len(seeds) for size, seeds in ev.SIZES.items()}
              for m in ev.METHODS}  # fmt: skip
    reference = {
        "reference_ahi": {s: 20.0 for s in set(subjects)},
        "sleep_h": {s: float((y[subjects == s] > 0).sum()) / 120 for s in set(subjects)},
    }
    out = ev.evaluate(y, subjects, fitted, reference, n_boot=200)
    primary = out["primary"]
    assert primary["recording_time_abs_error_min"] == pytest.approx(np.mean([(y[subjects == s] == 0).sum() / 2
                                                                           for s in set(subjects)]))  # fmt: skip
    assert primary["polygraphy_abs_error_min"] < primary["recording_time_abs_error_min"]
    assert primary["gap_min"]["ci95"][1] < 0 and primary["reading"].startswith("la durée")
    complet = out["by_size"]["100"]["methods"]["complet"]
    assert complet["sleep_minutes_abs_error"] == 0 and complet["cohen_kappa"][0] == pytest.approx(1.0)
    assert out["by_size"]["100"]["kappa_minus_complet"]["polygraphie"]["cohen_kappa"]["diff"] < 0
    ahi = out["ahi"]
    assert ahi["nights"] == 12 and ahi["recording_time"]["median_bias"] < 0  # l'IAH par heure d'enregistrement baisse


def test_the_paired_interval_is_reproducible_and_centred():
    a, b = np.arange(50.0), np.arange(50.0) + 10
    first = ev.paired_mean_ci(a, b, n_boot=300)
    assert first == ev.paired_mean_ci(a, b, n_boot=300)
    assert first["diff"] == pytest.approx(-10) and first["ci95"] == pytest.approx([-10, -10])


@SINGLE_CLASS
def test_a_dry_run_of_the_single_pass_on_fictitious_nights(tmp_path, monkeypatch):
    """Toute la chaîne de `main`, sonde remplacée, 12 nuits fictives : rapport, marqueur, sortie privée."""
    rng = np.random.default_rng(5)
    subjects = [f"N{i:02}" for i in range(12)]
    dirs = ev.folders(tmp_path)
    for folder in dirs.values():
        folder.mkdir()
    for s in subjects:
        n = 60
        for folder in dirs.values():
            np.savez(
                folder / f"{s}.npz", X_osf=rng.normal(size=(n, 8)), onset_s=30.0 * np.arange(n), epoch_idx=np.arange(n)
            )
    for variant in ev.REDUCED:
        nights = {s: {"cache_sha256": ev.file_sha256(dirs[variant] / f"{s}.npz"), "secondes": 30.0} for s in subjects}
        manifest = {"variante": variant, "voies_gardees": list(emb.VARIANTS[variant]), "code_sha256": ev.code_sha256(),
                    "nuits": nights, "refus": {}}  # fmt: skip
        (dirs[variant] / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    original_split = ev.split_subjects
    split = original_split(subjects, n_test=4)
    monkeypatch.setattr(ev, "split_subjects", lambda s: original_split(s, n_test=4))
    monkeypatch.setattr(ev, "SPLIT_SHA256", ev.split_sha256(split))
    monkeypatch.setattr(ev, "SIZES", {4: (1, 2), 8: (1,)})
    monkeypatch.setattr(ev, "PRIMARY_SIZE", 4)
    labels = {s: rng.choice(5, size=60) for s in subjects}
    monkeypatch.setattr(ev, "read_stages", lambda path: path.stem)
    monkeypatch.setattr(ev, "night_labels", lambda onset, stem: labels[stem].astype(np.int8))
    monkeypatch.setattr(ev, "fit_predict", lambda method, train, test: np.ones(len(test[0]), dtype=np.int64))
    reference = tmp_path / "ahi.npz"
    np.savez(reference, subject=np.array(subjects), reference_ahi=np.full(12, 25.0), sleep_h=np.full(12, 0.4))
    monkeypatch.setattr(ev, "REFERENCE_AHI", reference)
    monkeypatch.setattr(ev, "REFERENCE_AHI_SHA256", ev.file_sha256(reference))
    published = tmp_path / "publie.json"
    published.write_text(json.dumps({"by_size": {"100": {"methods": {"osf": {"cohen_kappa": [0.0, 0.0]}}}}}))
    monkeypatch.setattr(ev, "PUBLISHED", published)
    shas = [ev.split_sha256(split)] + [ev.file_sha256(dirs[v] / "nuits.json") for v in ev.REDUCED]
    plan = tmp_path / "plan.md"
    plan.write_text("# Plan\n\n## Gel du plan\n\n" + "\n".join(f"- {s}" for s in shas) + "\n", encoding="utf-8")
    monkeypatch.setattr(ev, "PLAN", plan)
    monkeypatch.setattr(ev, "MARKER", tmp_path / "marqueur.json")
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ev, "run_environment", lambda root: {"code_modified": False, "code_commit": "fictif"})
    monkeypatch.setattr(ev, "private_output_blocker", lambda private, public: None)
    out, private = tmp_path / "rapport.json", tmp_path / "prive.npz"
    argv = [
        "x",
        "--embeddings",
        str(tmp_path),
        "--annotations",
        str(tmp_path),
        "--out",
        str(out),
        "--private",
        str(private),
    ]
    monkeypatch.setattr("sys.argv", argv)
    ev.main()
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["nights"] == {"adaptation": 8, "test": 4} and report["primary"]["nights"] == 4
    assert json.loads((tmp_path / "marqueur.json").read_text(encoding="utf-8"))["state"] == "completed"
    assert report["private_sha256"] == ev.file_sha256(private)
    assert not any(s in out.read_text(encoding="utf-8") for s in subjects)  # aucun identifiant de nuit
    with pytest.raises(SystemExit):
        ev.main()  # second passage refusé
