"""Comparaison aux outils existants sur PSG-Audio : découpage, témoins, écarts, verdict (données synthétiques)."""

import json
import sys
from argparse import Namespace
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import compare_tools_psgaudio as ct
from src.data.psg_audio_annotations import parse_rml
from src.data.tool_predictions import SLEEPYLAND_MODELS, TOOLS
from src.models.linear_probe import paired_bootstrap_diff
from src.models.paired_draws import paired_draws_diff

NAMES = ["Wake", "NonREM1", "NonREM2", "NonREM3", "REM"]


def rml(user, machine):
    def block(name, y):
        stages = "".join(f'<Stage Type="{NAMES[s]}" Start="{30 * i}"/>' for i, s in enumerate(y))
        return f"<{name}><NeuroAdultAASMStaging>{stages}</NeuroAdultAASMStaging></{name}>"

    staging = block("MachineStaging", machine) + block("UserStaging", user)
    return (
        '<?xml version="1.0"?><PatientStudy xmlns="urn:x"><Acquisition><Sessions><Session>'
        f"<Duration>{30 * len(user)}</Duration></Session></Sessions></Acquisition><ScoringData>"
        f"<StagingData>{staging}</StagingData><Events/></ScoringData></PatientStudy>"
    ).encode()


def noisy(y, accuracy, rng):
    return np.where(rng.random(len(y)) < accuracy, y, rng.integers(0, 5, len(y)))


def test_split_is_disjoint_complete_and_stable():
    subjects = [f"s{i:03d}" for i in range(284)]
    split = ct.split_subjects(subjects)
    assert len(split["test"]) == 100 and len(split["adaptation"]) == 184
    assert not set(split["test"]) & set(split["adaptation"])
    assert ct.split_sha256(split) == ct.split_sha256(ct.split_subjects(subjects[::-1]))
    with pytest.raises(ValueError):
        ct.split_subjects(["s", "s", "t"], 1)


def test_single_draw_matches_the_existing_paired_bootstrap():
    rng = np.random.default_rng(0)
    y, subjects = rng.integers(0, 5, 2000), np.repeat([f"p{i}" for i in range(20)], 100)
    a, b = noisy(y, 0.6, rng), noisy(y, 0.8, rng)
    expected = paired_bootstrap_diff(y, a, b, subjects, n_boot=100, seed=42)
    got = paired_draws_diff(y, [b], [a], subjects, n_boot=100, seed=42)
    for metric in ("cohen_kappa", "macro_f1"):
        assert got[metric]["diff"] == pytest.approx(expected[metric]["diff"])
        assert got[metric]["ci95"] == pytest.approx(expected[metric]["ci95"])


def test_draws_are_averaged_not_voted():
    rng = np.random.default_rng(1)
    y, subjects = rng.integers(0, 5, 1000), np.repeat([f"p{i}" for i in range(10)], 100)
    tool, draws = noisy(y, 0.6, rng), [noisy(y, a, rng) for a in (0.5, 0.7, 0.9)]
    single = [paired_draws_diff(y, [d], [tool], subjects, n_boot=5)["cohen_kappa"]["diff"] for d in draws]
    assert paired_draws_diff(y, draws, [tool], subjects, n_boot=5)["cohen_kappa"]["diff"] == pytest.approx(
        np.mean(single)
    )
    with pytest.raises(ValueError):
        paired_draws_diff(y, draws, draws[:2], subjects, n_boot=5)


@pytest.mark.parametrize(
    "gaps, expected",
    [
        (((0.05, 0.02), (0.04, 0.01), (0.09, 0.05)), "supérieur aux outils ouverts testés"),
        (((0.05, 0.02), (0.015, 0.001), (0.09, 0.05)), "supérieur, mais gain trop faible"),
        (((0.05, 0.02), (0.01, -0.01), (0.09, 0.05)), "aussi précis"),
        (((0.05, 0.02), (0.01, -0.03), (0.09, 0.05)), "aucune supériorité"),
        (((-0.05, -0.07), (-0.04, -0.06), (0.0, -0.02)), "aucune supériorité"),
    ],
)
def test_verdict_follows_the_plan(gaps, expected):
    by_tool = {t: {"diff": d, "ci95": [low, 2 * d - low]} for t, (d, low) in zip(TOOLS, gaps, strict=True)}
    assert ct.verdict(by_tool).startswith(expected)
    with pytest.raises(ValueError):
        ct.verdict({k: by_tool[k] for k in TOOLS[:2]})


def test_machine_staging_never_replaces_the_physicians_one():
    raw = rml([0, 2, 2], [1, 1, 4])
    assert [s for *_, s in parse_rml(raw)["stages"]] == ["W", "N2", "N2"]
    assert [s for *_, s in parse_rml(ct.machine_rml(raw))["stages"]] == ["N1", "N1", "R"]
    with pytest.raises(ValueError):
        ct.machine_rml(rml([0, 2], []))


@pytest.fixture
def synthetic(tmp_path):
    """24 nuits dont les représentations portent bien les stades et dont les outils se trompent souvent."""
    rng = np.random.default_rng(3)
    centers = rng.standard_normal((5, 16))
    args = Namespace(
        embeddings=tmp_path / "emb",
        annotations=tmp_path / "rml",
        tools=tmp_path / "tools",
        out=tmp_path / "out.json",
        private=tmp_path / "prive/p.npz",
    )
    for folder in (args.embeddings, args.annotations, args.tools / "sleepyland", args.tools / "yasa"):
        folder.mkdir(parents=True)
    subjects = [f"s{i:02d}" for i in range(24)]
    manifest = {"nuits": {s: {} for s in subjects}, "refus": {}}
    (args.tools / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    for s in subjects:
        y = np.repeat(rng.integers(0, 5, 12), 5)
        (args.annotations / f"{s}.rml").write_bytes(rml(y, noisy(y, 0.7, rng)))
        np.savez(
            args.embeddings / f"{s}.npz",
            onset_s=30.0 * np.arange(60),
            epoch_idx=np.arange(60),
            X_osf=centers[y] + 0.3 * rng.standard_normal((60, 16)),
        )
        tool = {m: np.eye(5, dtype=np.float32)[noisy(y, 0.4, rng)] * 0.9 + 0.02 for m in SLEEPYLAND_MODELS}
        np.savez(args.tools / "sleepyland" / f"{s}.npz", **tool)
        np.savez(
            args.tools / "yasa" / f"{s}.npz",
            yasa=np.eye(5, dtype=np.float32)[noisy(y, 0.4, rng)],
            features=rng.standard_normal((60, 4)) + y[:, None],
            feature_names=np.array(["a", "b", "c", "d"]),
        )
    return args, subjects


def test_whole_comparison_on_synthetic_nights(synthetic, monkeypatch):
    args, subjects = synthetic
    monkeypatch.setattr(ct, "SIZES", {5: (1, 2), 10: (1,)})
    monkeypatch.setattr(ct, "PRIMARY_SIZE", 10)
    from sklearn.tree import DecisionTreeClassifier

    monkeypatch.setattr(ct, "fit_yasa_classifier", lambda X, y: DecisionTreeClassifier(random_state=0).fit(X, y))
    split = ct.split_subjects(subjects, 8)
    checked = {"split": split, "split_sha256": ct.split_sha256(split), "environment": {}}
    report = ct.run(args, checked)
    stored = json.loads(args.out.read_text(encoding="utf-8"))
    assert stored["test_windows"] == 8 * 60 and stored["draws"] == {"5": 2, "10": 1}
    assert len(stored["by_size"]["5"]["methods"]["osf"]["cohen_kappa"]) == 2
    gains = stored["by_size"]["10"]["adaptation_gain"]
    assert set(gains) == {"yasa_readapte", "sleepyland_readapte"}  # chaque témoin face à son outil d'origine
    assert all("ci95" in g["cohen_kappa"] for g in gains.values())
    assert report["primary"]["reading"].startswith("supérieur aux outils")
    assert stored["machine_staging"]["nights"] == 8 and stored["machine_staging"]["kept"] is True
    assert not any(s in args.out.read_text(encoding="utf-8") for s in subjects)  # aucun identifiant publié


def test_adaptation_never_sees_a_test_label(synthetic, monkeypatch):
    args, subjects = synthetic
    monkeypatch.setattr(ct, "SIZES", {10: (1, 2)})
    monkeypatch.setattr(ct, "PRIMARY_SIZE", 10)
    split, seen = ct.split_subjects(subjects, 8), []

    def spy(method, train, test):
        seen.append(set(train[2][0]))
        return np.zeros(len(test[1]), dtype=np.int64)

    monkeypatch.setattr(ct, "fit_predict", spy)
    ct.run(args, {"split": split, "split_sha256": "x", "environment": {}})
    assert len(seen) == 6 and not any(s & set(split["test"]) for s in seen)
    assert seen[0] == seen[1] == seen[2]  # mêmes nuits pour notre méthode et les deux témoins


def test_yasa_control_uses_the_published_settings():
    rng = np.random.default_rng(4)
    y = rng.choice([0, 1, 2, 4], 400)  # N3 absent : le poids de ce stade est simplement ignoré
    model = ct.fit_yasa_classifier(rng.standard_normal((400, 6)) + y[:, None], y)
    assert model.get_params()["n_estimators"] == 400 and set(model.classes_) == {0, 1, 2, 4}


def test_precheck_blocks_before_the_freeze(synthetic, monkeypatch, tmp_path):
    args, subjects = synthetic
    monkeypatch.setattr(ct, "check_cache", lambda *a: None)
    monkeypatch.setattr(ct, "split_subjects", lambda s: {"test": s[:8], "adaptation": s[8:]})
    monkeypatch.setattr(ct, "PLAN", tmp_path / "plan.md")
    monkeypatch.setattr(ct, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ct, "run_environment", lambda root: {"code_modified": False, "code_commit": "x"})
    monkeypatch.setattr(ct, "MARKER", tmp_path / "marker.json")
    ct.PLAN.write_text("# Plan\n", encoding="utf-8")
    checked = ct.precheck(args)
    assert any("non gelé" in b for b in checked["blockers"])
    assert any("hors de prive/" in b for b in checked["blockers"])  # sortie privée du jeu fictif, sous tmp_path
    monkeypatch.setattr(ct, "private_output_blocker", lambda private, public: None)
    ct.PLAN.write_text(f"# Plan\n\n## Gel du plan\n\n{checked['split_sha256']}\n", encoding="utf-8")
    assert ct.precheck(args)["blockers"] == []
    (args.tools / "yasa" / f"{subjects[0]}.npz").unlink()
    with pytest.raises(SystemExit):
        ct.precheck(args)


def test_precheck_blocks_when_the_yasa_control_cannot_learn(monkeypatch):
    assert ct.yasa_control_blocker() is None

    def missing(*args, **kwargs):
        raise ImportError("No module named 'lightgbm'")

    monkeypatch.setattr(ct, "fit_yasa_classifier", missing)
    assert "lightgbm" in ct.yasa_control_blocker()


def test_private_output_must_stay_in_an_ignored_private_folder(tmp_path, monkeypatch):
    report, marker = ct.ROOT / "results/r.json", ct.ROOT / "results/nsrr_runs/m.json"
    assert ct.private_output_blocker(ct.ROOT / "prive/resultats/essai_audit_absent.npz", [report, marker]) is None
    assert "hors de prive/" in ct.private_output_blocker(ct.ROOT / "results/audit_exemple.npz", [report, marker])
    assert "hors de prive/" in ct.private_output_blocker(tmp_path / "p.npz", [report, marker])
    assert "suffixe" in ct.private_output_blocker(ct.ROOT / "prive/resultats/sortie", [report, marker])
    same = ct.ROOT / "prive/resultats/r.npz"
    assert "confondue" in ct.private_output_blocker(same, [same, marker])
    monkeypatch.setattr(ct, "ROOT", tmp_path)
    (tmp_path / "prive").mkdir()
    (tmp_path / "prive" / "deja.npz").write_bytes(b"")
    assert "déjà présente" in ct.private_output_blocker(tmp_path / "prive" / "deja.npz", [report, marker])


def test_freeze_section_must_be_exact_and_hold_its_own_fingerprint():
    a, b = "a" * 64, "b" * 64
    assert ct.freeze_blocker(f"# Plan\n\n## Gel du plan\n\n{a}\n\n## Sources\n", a) is None
    assert "absente ou en double" in ct.freeze_blocker(f"# Plan\n\n## Gel du plan prévu\n\n{a}\n", a)
    assert "absente ou en double" in ct.freeze_blocker(f"## Gel du plan\n{a}\n## Gel du plan\n{a}\n", a)
    assert "absente de la section" in ct.freeze_blocker(f"## Gel du plan\n\n{b}\n\n## Notes\n\n{a}\n", a)


def test_precheck_opens_no_annotation_before_the_freeze(synthetic, monkeypatch, tmp_path):
    args, _ = synthetic
    monkeypatch.setattr(ct, "check_cache", lambda *a: None)
    monkeypatch.setattr(ct, "split_subjects", lambda s: {"test": s[:8], "adaptation": s[8:]})
    monkeypatch.setattr(ct, "PLAN", tmp_path / "plan.md")
    monkeypatch.setattr(ct, "MARKER", tmp_path / "marker.json")
    ct.PLAN.write_text("# Plan\n", encoding="utf-8")

    def too_early(path):
        raise AssertionError("annotation ouverte avant le gel")

    monkeypatch.setattr(ct, "parse_rml", too_early)
    assert any("non gelé" in b for b in ct.precheck(args)["blockers"])


@pytest.mark.parametrize(("duration", "expected"), [(90, [0, 2, 2]), (103, [0, 2, 2]), (73, [0, 2, -1])])
def test_last_epoch_cut_by_the_end_of_the_session_is_dropped(duration, expected):
    raw = rml([0, 2, 2], [1, 1, 4]).replace(b"<Duration>90<", f"<Duration>{duration}<".encode())
    if duration % 30:
        with pytest.raises(ValueError, match="grille de 30 s"):
            ct.night_labels(np.arange(3) * 30.0, parse_rml(raw))
    assert ct.night_labels(np.arange(3) * 30.0, ct.read_stages(raw)).tolist() == expected


def test_a_misaligned_stage_before_the_last_one_is_still_refused():
    raw = rml([0, 2, 2], [1, 1, 4]).replace(
        b'Start="30"/><Stage Type="NonREM2" Start="60"', b'Start="45"/><Stage Type="NonREM2" Start="60"', 1
    )
    with pytest.raises(ValueError, match="grille de 30 s"):
        ct.night_labels(np.arange(3) * 30.0, ct.read_stages(raw))


@pytest.mark.parametrize("refused", [{}, {"p3": "EDF illisible"}])
def test_night_counts_publish_refusals_even_when_there_are_none(tmp_path, refused):
    manifest = {"cohorte": "essai", "nuits": {"p1": {}, "p2": {}}, "refus": refused}
    (tmp_path / "nuits.json").write_text(json.dumps(manifest), encoding="utf-8")
    counts = ct.night_counts(tmp_path, ["p1", "p2"], ["p1"])
    assert counts == {"exported": 2, "refused_at_export": refused, "with_representations": 2, "used": 1}


def test_compute_report_gives_seconds_per_night_and_per_fit(tmp_path):
    for tool, seconds in (("yasa", (10.0, 30.0)), ("sleepyland", (400.0, 500.0))):
        (tmp_path / tool).mkdir()
        for subject, value in zip(("p1", "p2"), seconds, strict=True):
            np.savez(tmp_path / tool / f"{subject}.npz", seconds=value)
    report = ct.compute_report(tmp_path, ["p1", "p2"], {"osf": {10: [2.0, 4.0]}})
    assert report["per_night"]["yasa"] == {"median": 20.0, "min": 10.0, "max": 30.0}
    assert report["per_night"]["sleepyland"]["median"] == 450.0
    assert report["probe_per_fit"] == {"osf": {"10": {"median": 3.0, "min": 2.0, "max": 4.0}}}
    assert ct.seconds_summary([]) is None
