import hashlib
import json
from argparse import Namespace
from pathlib import Path

import numpy as np
import pytest

import scripts.evaluate_nsrr_ahi as ev
from scripts.embed_nsrr import expected_contract, save_night
from scripts.estimate_respiratory_ahi import MODELS
from tests.test_nsrr_annotations import document, scored

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "results/respiratory_ahi_physionet2018.json"
BASELINE = ROOT / "results/respiratory_baseline_physionet2018.json"
COMPARISON = ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json"
needs_results = pytest.mark.skipif(not FROZEN.exists(), reason="résultats PhysioNet absents")
N_EPOCHS = 260
SUBJECTS = [f"mesa-sleep-{i:04d}" for i in range(13)]  # 0012 : rejeté à l'extraction


def night_xml(n_events: int, sleep_s: int = 7200, extra: str = "") -> bytes:
    events = [scored("Stages|Stages", "Wake|0", 0, 600), scored("Stages|Stages", "Stage 2 sleep|2", 600, sleep_s)]
    events += [scored("Respiratory|Respiratory", "Hypopnea|Hypopnea", 700 + 60 * i, 20) for i in range(n_events)]
    return document(*events, extra)


@pytest.fixture(scope="module")
def frozen():
    return ev.load_frozen(FROZEN, BASELINE, COMPARISON)


@pytest.fixture
def setup(tmp_path, frozen, monkeypatch):
    """Extraction et annotations synthétiques conformes ; renvoie les arguments du passage."""
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    emb, ann = tmp_path / "emb", tmp_path / "ann"
    emb.mkdir(), ann.mkdir()
    subjects_path = tmp_path / "list.json"
    subjects_path.write_text(json.dumps({"cohort": "mesa", "subjects": SUBJECTS}), encoding="utf-8")
    list_sha = hashlib.sha256(subjects_path.read_bytes()).hexdigest()
    edf = tmp_path / "fake.edf"
    edf.write_bytes(b" " * 176 + b"22.00.00" + b" " * 72)  # heure de début dans l'en-tête
    rng = np.random.default_rng(0)
    for i, subject in enumerate(SUBJECTS[:-1]):
        result = {
            "X_sleepfm": rng.normal(size=(N_EPOCHS, 1536)).astype(np.float32),
            "X_osf": rng.normal(size=(N_EPOCHS, 768)).astype(np.float32),
            "epoch_idx": np.arange(N_EPOCHS),
            "onset_s": 30.0 * np.arange(N_EPOCHS),
            "info": {"n_epochs": N_EPOCHS},
        }
        save_night(emb, subject, result, edf)
        (ann / f"{subject}-nsrr.xml").write_bytes(night_xml(n_events=5 + 10 * i))
    (ann / "mesa-sleep-0001-nsrr.xml").write_bytes(night_xml(n_events=3, sleep_s=1800))  # < 1 h : exclue
    (emb / "mesa-sleep-0012.skipped").write_text("EDF tronqué\n", encoding="utf-8")
    contract = expected_contract(
        "mesa", list_sha, MODELS, frozen["checkpoints"]["sleepfm"], frozen["checkpoints"]["osf"], "physionet_median_v2"
    )
    (emb / "manifest.json").write_text(json.dumps(contract), encoding="utf-8")
    status = {"done": SUBJECTS[:-1], "rejected": {"mesa-sleep-0012": "EDF tronqué"}, "missing": [], "complete": True}
    (emb / "run_status.json").write_text(json.dumps(status), encoding="utf-8")
    official = tmp_path / "official.csv"
    lines = [f"{i},{3 * i},{2 * i}" for i in range(12)] + ["5000,1,1"]
    lines[3] = "3,,6"  # IAH 3 % manquant pour ce sujet
    official.write_text("mesaid,ahi_a0h3,ahi_a0h4\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return Namespace(
        cohort="mesa",
        embeddings=emb,
        annotations_dir=ann,
        xml_pattern="{subject}-nsrr.xml",
        out=tmp_path / "out" / "nsrr_ahi_mesa",
        frozen_ahi=FROZEN,
        baseline=BASELINE,
        comparison=COMPARISON,
        plan=ev.PLAN,
        official_csv=official,
        expected_sha=ev.FROZEN_AHI_SHA256,
        approved_subjects=(subjects_path, list_sha),
        marker_dir=tmp_path / "markers",
    )


def edit_json(path: Path, **changes) -> None:
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")) | changes))


def refused_before_targets(args, monkeypatch, match: str) -> None:
    """Refus au précontrôle : aucune prédiction, aucun marqueur de passage."""

    def forbidden(*a, **k):
        raise AssertionError("prédiction ou lecture des cibles avant la fin du précontrôle")

    monkeypatch.setattr(ev, "evaluate", forbidden)
    monkeypatch.setattr(ev, "night_row", forbidden)
    with pytest.raises(ValueError, match=match):
        ev.run(args)
    assert not args.marker_dir.exists() or not any(args.marker_dir.iterdir())


@needs_results
def test_frozen_rule_is_checked(frozen):
    assert frozen["thresholds"]["sleepfm"] == pytest.approx(0.6934, abs=1e-4)
    with pytest.raises(ValueError):
        ev.load_frozen(FROZEN, BASELINE, COMPARISON, expected_sha="0" * 64)


@needs_results
def test_run_end_to_end_and_single_pass(setup):
    report = ev.run(setup)
    assert report["nights"]["evaluated"] == 11
    assert set(report["nights"]["excluded"]) == {"mesa-sleep-0001", "mesa-sleep-0012"}
    assert set(report["success_criterion"]["models"]) == {"sleepfm", "osf"}
    secondary = report["secondary_reading"]  # seconde lecture hors plan (20-11), mêmes nuits
    assert secondary["nights"] == 11 and set(secondary["models"]) == {"sleepfm", "osf"}
    for model in ("sleepfm", "osf"):
        at_15 = secondary["models"][model]["at_15"]
        assert at_15["true_positive"] == report["results"][model]["confusion_15"]["true_positive"]
    official = report["official_reference"]
    assert official["id_column"] == "mesaid"
    assert official["ahi_a0h3"]["nights"] == 10 and official["ahi_a0h3"]["missing"] == ["mesa-sleep-0003"]
    assert official["ahi_a0h4"]["nights"] == 11
    for column in ("ahi_a0h3", "ahi_a0h4"):
        result = official[column]["results"]["sleepfm"]
        assert {"auc_rate", "bland_altman", "weighted_kappa_linear"} <= set(result)
        assert "ci95" in official[column]["bootstrap"]
    marker = json.loads(next(setup.marker_dir.iterdir()).read_text(encoding="utf-8"))
    assert marker["state"] == "completed"
    setup.out = setup.out.with_name("autre_prefixe")
    with pytest.raises(ValueError, match="déjà lancée"):
        ev.run(setup)  # un autre préfixe ne contourne pas le passage unique


@needs_results
def test_failed_pass_cannot_be_rerun(setup, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("panne pendant l'évaluation de mesa-sleep-9999")

    monkeypatch.setattr(ev, "evaluate", broken)
    with pytest.raises(RuntimeError, match="mesa-sleep-9999"):
        ev.run(setup)
    text = next(setup.marker_dir.iterdir()).read_text(encoding="utf-8")
    marker = json.loads(text)
    # Registre publiable (audit du 23-11, constat 7) : type d'erreur seul, jamais d'identifiant de nuit.
    assert marker["state"] == "failed" and marker["error"] == "RuntimeError"
    assert "mesa-sleep-9999" not in text
    monkeypatch.undo()
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    with pytest.raises(ValueError, match="déjà lancée"):
        ev.run(setup)


EXPECTED_REFUSAL = {
    "wrong_list": "approuvée",
    "truncated": "Couverture",
    "foreign": "Couverture",
    "duplicate": "double",
    "empty_rejection": "sans motif",
    "version": "contrat",
    "sha_field": "contrat",
}


@needs_results
@pytest.mark.parametrize("case", sorted(EXPECTED_REFUSAL))
def test_population_and_contract_refused(setup, monkeypatch, case):
    emb, status = setup.embeddings, setup.embeddings / "run_status.json"
    done = SUBJECTS[:-1]
    if case == "wrong_list":
        setup.approved_subjects = (setup.approved_subjects[0], "0" * 64)
    elif case == "truncated":
        edit_json(status, done=done[:-1])
        (emb / f"{done[-1]}.npz").unlink()
    elif case == "foreign":
        edit_json(status, rejected={"mesa-sleep-0012": "EDF tronqué", "mesa-sleep-9999": "x"})
    elif case == "duplicate":
        edit_json(status, done=done + [done[0]])
    elif case == "empty_rejection":
        edit_json(status, rejected={"mesa-sleep-0012": " "})
    elif case == "version":
        edit_json(emb / "manifest.json", preparation_version=999)
    elif case == "sha_field":
        edit_json(emb / "manifest.json", subjects_sha256="not-the-frozen-list")
    refused_before_targets(setup, monkeypatch, EXPECTED_REFUSAL[case])


@needs_results
def test_inconsistent_or_modified_cache_refused(setup, monkeypatch):
    npz = setup.embeddings / "mesa-sleep-0002.npz"
    np.savez(npz, X_sleepfm=np.zeros((4, 1536)), X_osf=np.zeros((4, 768)), epoch_idx=[1, 1], onset_s=[60.0, 0.0])
    refused_before_targets(setup, monkeypatch, "modifié")


def test_cache_arrays_validated():
    from src.data.nsrr_cache import validate_night_arrays

    bad = {"X_sleepfm": np.zeros((4, 1536)), "X_osf": np.zeros((4, 768)), "epoch_idx": [1, 1], "onset_s": [60, 0]}
    with pytest.raises(ValueError):
        validate_night_arrays({k: np.asarray(v) for k, v in bad.items()}, MODELS)
    good = {"X_sleepfm": np.zeros((2, 1536)), "X_osf": np.zeros((2, 768)), "epoch_idx": np.arange(2)}
    assert validate_night_arrays(good | {"onset_s": np.array([0.0, 30.0])}, MODELS) == 2
    with pytest.raises(ValueError, match="époques"):
        validate_night_arrays(good | {"onset_s": np.array([0.0, 30.0])}, MODELS, n_epochs=3)


@needs_results
def test_missing_plan_or_dirty_code_refused(setup, monkeypatch):
    setup.plan = setup.embeddings / "absent.md"
    refused_before_targets(setup, monkeypatch, "Plan absent")
    setup.plan = ev.PLAN
    monkeypatch.setattr(ev, "uncommitted", lambda paths: ["scripts/evaluate_nsrr_ahi.py"])
    refused_before_targets(setup, monkeypatch, "non commités")


@needs_results
@pytest.mark.parametrize(
    ("csv_text", "match"),
    [
        ("nsrrid,ahi_a0h3,ahi_a0h4\n1,2,3\n", "colonnes"),
        ("mesaid,ahi_a0h3,ahi_a0h4\n1,-5,3\n", "invalide"),
        ("mesaid,ahi_a0h3,ahi_a0h4\n1.5,2,3\n", "non entier"),
        ("mesaid,ahi_a0h3,ahi_a0h4\n1,2,3\n1,2,3\n", "double"),
        ("mesaid,ahi_a0h3,ahi_a0h4\n7777,2,3\n", "aucun sujet"),
    ],
)
def test_official_csv_checked_before_pass(setup, monkeypatch, csv_text, match):
    setup.official_csv.write_text(csv_text, encoding="utf-8")
    refused_before_targets(setup, monkeypatch, match)


@needs_results
def test_unknown_concept_refused_and_truncated_xml_excluded(setup, monkeypatch):
    ann = setup.annotations_dir
    good = (ann / "mesa-sleep-0004-nsrr.xml").read_bytes()
    unknown = scored("Respiratory|Respiratory", "Unrecognized apnea|variant", 900, 20)
    (ann / "mesa-sleep-0004-nsrr.xml").write_bytes(night_xml(5, extra=unknown))
    refused_before_targets(setup, monkeypatch, "concepts inconnus")
    monkeypatch.undo()
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    (ann / "mesa-sleep-0004-nsrr.xml").write_bytes(good[:-30])  # XML tronqué : exclusion motivée
    (ann / "mesa-sleep-0005-nsrr.xml").write_bytes(night_xml(5, sleep_s=9000))  # au-delà du signal
    report = ev.run(setup)
    assert report["nights"]["excluded"]["mesa-sleep-0004"].startswith("annotations : XML illisible")
    assert "pour 7800 s de signal" in report["nights"]["excluded"]["mesa-sleep-0005"]


@pytest.mark.nsrr_lists
def test_approved_lists_pass_metadata_checks():
    from scripts.embed_nsrr import subject_list

    for cohort, (path, sha) in ev.APPROVED_SUBJECTS.items():
        subjects, digest = subject_list(path, cohort)
        assert digest == sha and len(subjects) == {"mesa": 2056, "shhs1": 5793, "ucddb": 25, "psgaudio": 287}[cohort]
        if cohort in ev.OFFICIAL_ID_COLUMN:
            assert all(ev.subject_number(s) > 0 for s in subjects)


def bounds(osf_sens, osf_spec):
    return {
        "ci95": {
            "sleepfm": {"sensitivity": [0.9, 1.0], "specificity": [0.9, 1.0]},
            "osf": {"sensitivity": [osf_sens, 0.9], "specificity": [osf_spec, 0.9]},
        }
    }


def test_criterion_judges_osf_only():
    verdict = ev.criterion(bounds(0.61, 0.7), positives=200, negatives=200)
    assert verdict["osf"]["verdict"] == "réussi" and verdict["osf"]["success"]
    assert verdict["sleepfm"]["judged"] is False and "success" not in verdict["sleepfm"]  # même avec de bons chiffres
    assert ev.criterion(bounds(0.59, 0.7), 200, 200)["osf"]["verdict"] == "échoué"
    assert ev.criterion(bounds(0.60, 0.7), 200, 200)["osf"]["verdict"] == "échoué"  # strictement au-dessus


def test_small_class_is_inconclusive_not_failed():
    few_negatives = ev.criterion(bounds(0.7, 0.4), positives=200, negatives=79)["osf"]
    assert few_negatives["by_class"] == {"sensitivity": "réussi", "specificity": "non concluant (effectif insuffisant)"}
    assert few_negatives["verdict"] == "non concluant (effectif insuffisant)" and not few_negatives["success"]
    assert ev.criterion(bounds(0.7, 0.7), 200, 80)["osf"]["verdict"] == "réussi"  # 80 nuits suffisent
    # une classe jugeable en échec l'emporte sur l'autre, non concluante
    assert ev.criterion(bounds(0.5, 0.9), positives=200, negatives=10)["osf"]["verdict"] == "échoué"


def test_clopper_pearson_matches_reference_values():
    low, high = ev.clopper_pearson(11, 11)
    assert high == 1.0 and abs(low - 0.7151) < 1e-3  # UCDDB : 11/11 et bootstrap [1 ; 1]
    low, high = ev.clopper_pearson(0, 10)
    assert low == 0.0 and abs(high - 0.3085) < 1e-3
    low, high = ev.clopper_pearson(60, 80)
    assert abs(low - 0.6406) < 1e-3 and abs(high - 0.8401) < 1e-3
    assert ev.clopper_pearson(0, 0) is None


def test_subject_number_matches_nsrr_ids():
    assert ev.subject_number("mesa-sleep-0001") == 1 and ev.subject_number("shhs1-200001") == 200001
    with pytest.raises(ValueError):
        ev.subject_number("shhs2-200001")


@needs_results
def test_ucddb_descriptive_run(setup, monkeypatch):
    """UCDDB : annotations texte recalées sur l'heure de début de l'EDF, pas de verdict."""
    emb, ann = setup.embeddings, setup.annotations_dir
    subjects = [f"ucddb{i:03d}" for i in range(13)]
    for old, new in zip(SUBJECTS[:-1], subjects[:-1], strict=True):
        for ext in (".npz", ".json"):
            (emb / f"{old}{ext}").rename(emb / f"{new}{ext}")
        record = json.loads((emb / f"{new}.json").read_text(encoding="utf-8"))
        (emb / f"{new}.json").write_text(json.dumps(record | {"subject": new}), encoding="utf-8")
    (emb / "mesa-sleep-0012.skipped").rename(emb / "ucddb012.skipped")
    for i, subject in enumerate(subjects[:-1]):
        (ann / f"{subject}_stage.txt").write_text("\n".join(["0"] * 20 + ["3"] * 240) + "\n", encoding="utf-8")
        events = "".join(f"22:{12 + i // 2:02d}:{(i % 2) * 30:02d}  HYP-O   20  90  3\n" for i in range(5 + 6 * i))
        (ann / f"{subject}_respevt.txt").write_text(" Time Type\n" + events, encoding="utf-8")
    subjects_path = setup.approved_subjects[0]
    subjects_path.write_text(json.dumps({"cohort": "ucddb", "subjects": subjects}), encoding="utf-8")
    list_sha = hashlib.sha256(subjects_path.read_bytes()).hexdigest()
    manifest = json.loads((emb / "manifest.json").read_text(encoding="utf-8")) | {
        "cohort": "ucddb",
        "subjects_sha256": list_sha,
    }
    (emb / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    status = {"done": subjects[:-1], "rejected": {"ucddb012": "EDF tronqué"}, "missing": [], "complete": True}
    (emb / "run_status.json").write_text(json.dumps(status), encoding="utf-8")
    setup.cohort, setup.official_csv, setup.approved_subjects = "ucddb", None, (subjects_path, list_sha)
    report = ev.run(setup)
    assert report["success_criterion"]["applies"] is False
    assert report["nights"]["evaluated"] == 12 and report["results"]["sleepfm"]["confusion_15"]


def test_preparation_contract_covers_executed_code():
    from scripts.embed_nsrr import PREPARATION_CODE

    for path in ("src/models/embeddings.py", "src/models/effnet.py", "src/models/osf_vit1d.py",
                 "src/data/osf_physionet2018.py"):  # fmt: skip
        assert path in PREPARATION_CODE and path in ev.CODE


@needs_results
def test_event_outside_signal_excludes_night(setup):
    late = scored("Respiratory|Respiratory", "Hypopnea|Hypopnea", 100000, 20)
    (setup.annotations_dir / "mesa-sleep-0006-nsrr.xml").write_bytes(night_xml(5, extra=late))
    report = ev.run(setup)
    assert "hors du signal" in report["nights"]["excluded"]["mesa-sleep-0006"]
    assert set(report["model_status"]["models"]) == {"sleepfm", "osf"}
    assert len(report["source_sha256"]["annotations"]) == 12
    json.loads(Path(f"{setup.out}.json").read_text(encoding="utf-8"), parse_constant=lambda c: pytest.fail(c))


def test_annotation_change_after_precheck_is_detected(tmp_path):
    xml = tmp_path / "a-nsrr.xml"
    xml.write_bytes(night_xml(3))
    sha = {xml.name: hashlib.sha256(xml.read_bytes()).hexdigest()}
    assert ev.read_stable("mesa", (xml,), {}, sha)["events"].shape == (3, 3)
    xml.write_bytes(night_xml(4))
    with pytest.raises(RuntimeError, match="modifiées"):
        ev.read_stable("mesa", (xml,), {}, sha)


def test_constant_index_is_not_interpretable():
    night = {"rate_sleepfm": np.zeros(5), "rate_osf": np.arange(5.0)}
    records = {f"s{i}": {"channel_qc": {"C3-M2": {"flags": ["ligne_de_base_decalee"]}}} for i in range(5)}
    status = ev.model_status(night, records, sorted(records))["models"]
    assert not status["sleepfm"]["interpretable"] and len(status["sleepfm"]["reasons"]) == 2
    assert status["osf"]["interpretable"]


@needs_results
@pytest.mark.parametrize(
    ("n_events", "present", "absent"), [(60, "sensitivity", "specificity"), (0, "specificity", "sensitivity")]
)
def test_single_iah_class_still_writes_the_report(setup, n_events, present, absent):
    """Audit A2 du 19-11 : toutes positives puis toutes négatives, rapport et verdict par classe."""
    for subject in SUBJECTS[:-1]:
        if subject != "mesa-sleep-0001":  # nuit trop courte, toujours exclue
            (setup.annotations_dir / f"{subject}-nsrr.xml").write_bytes(night_xml(n_events=n_events))
    report = ev.run(setup)
    assert report["nights"]["evaluated"] == 11
    assert report["nights"]["positive_15"] == (11 if n_events else 0)
    for model in MODELS:
        result = report["results"][model]
        assert result["primary"][present] is not None and result["primary"][absent] is None
        assert "auc_rate" in result["not_computable"]
        assert report["bootstrap"]["ci95"][model][absent] is None
        assert len(report["bootstrap"]["ci95"][model][present]) == 2
    osf = report["success_criterion"]["models"]["osf"]
    assert osf["by_class"][absent] == "non concluant (effectif insuffisant)"
    assert osf["verdict"] == "non concluant (effectif insuffisant)"
    marker = json.loads(next(setup.marker_dir.iterdir()).read_text(encoding="utf-8"))
    assert marker["state"] == "completed"
    assert json.loads(setup.out.with_suffix(".json").read_text(encoding="utf-8"))["nights"]["evaluated"] == 11


@pytest.mark.parametrize(("nights", "expected"), [(79, "non concluant (effectif insuffisant)"), (80, "réussi")])
def test_class_threshold_is_80_nights(nights, expected):
    assert ev.class_verdict(0.65, nights) == expected
    assert ev.class_verdict(0.55, 80) == "échoué" and ev.class_verdict(None, 0).startswith("non concluant")


# --- Audit indépendant du 20-11 ---


@needs_results
def test_outputs_in_a_path_tracked_by_git_are_refused(setup, monkeypatch):
    """Constat 1 : les exports par sujet ne sont jamais écrits là où Git peut les suivre."""
    setup.out = ev.ROOT / "results" / "essai_sortie_publique"
    refused_before_targets(setup, monkeypatch, "suivi par Git")
    assert ev.ignored_by_git(ev.ROOT / "prive" / "resultats" / "nsrr_ahi_mesa.json")
    assert ev.ignored_by_git(ev.ROOT / "results" / "nsrr_ahi_mesa.json")  # filet du .gitignore


@needs_results
def test_precheck_only_writes_nothing(setup, monkeypatch, capsys):
    """Constat 2 : précontrôle seul, sans registre, prédiction ni sortie."""

    def forbidden(*a, **k):
        raise AssertionError("prédiction pendant le précontrôle seul")

    monkeypatch.setattr(ev, "night_row", forbidden)
    summary = ev.precheck_summary(ev.precheck(setup))
    assert summary["precheck"] == "réussi" and summary["nights_done"] == 12 and summary["nights_rejected"] == 1
    assert not setup.marker_dir.exists() and not setup.out.parent.exists()


@needs_results
def test_secondary_failure_keeps_main_result(setup, monkeypatch):
    """Constat 3 : une erreur de la seconde lecture n'empêche pas le résultat principal."""

    def broken(*a, **k):
        raise RuntimeError("panne simulée")

    monkeypatch.setattr(ev, "secondary_reading", broken)
    report = ev.run(setup)
    assert report["secondary_reading"] == {"error": "RuntimeError: panne simulée"}
    assert Path(f"{setup.out}.json").exists() and Path(f"{setup.out}.nights.npz").exists()
    marker = next(setup.marker_dir.iterdir())
    assert json.loads(marker.read_text(encoding="utf-8"))["state"] == "completed"


def test_truncated_official_csv_line_is_a_schema_error(tmp_path):
    """Constat 8 : ligne tronquée refusée avec son numéro, sans valeur patient."""
    path = tmp_path / "official.csv"
    path.write_text("mesaid,ahi_a0h3,ahi_a0h4\n1,2,3\n2,5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="ligne 3 de longueur inattendue"):
        ev.official_reference(path, "mesaid")


def test_psg_audio_exclusions_must_match_their_evidence(tmp_path):
    """Constat 7 : nuits exclues par les journaux bien rejetées ; empreintes des journaux consignées."""
    (tmp_path / "download_log.json").write_text(
        json.dumps({"done": {}, "failed": {"p1": "p1[007].edf : tranche non contiguë (x)", "p2": "HTTP 504"}})
    )
    (tmp_path / "source_header_check.json").write_text(json.dumps({"p3": {"compatible": False, "reason": "calibre"}}))
    with pytest.raises(ValueError, match="non appliquées"):
        ev.exclusion_evidence("psgaudio", tmp_path, {"p1": "motif"})  # p3 manque ; p2 (réseau) non exigé
    evidence = ev.exclusion_evidence("psgaudio", tmp_path, {"p1": "motif", "p3": "motif"})
    assert set(evidence) == {"download_log.json", "source_header_check.json"}
    assert ev.exclusion_evidence("mesa", tmp_path, {}) is None
    (tmp_path / "source_header_check.json").unlink()
    with pytest.raises(ValueError, match="absentes"):
        ev.exclusion_evidence("psgaudio", tmp_path, {})


def test_constant_channel_not_flagged_by_osf_is_refused(setup, monkeypatch):
    """Audit du 23-11, constat 1 : une voie d'échelle robuste nulle bloque le précontrôle."""
    real = ev.check_embeddings

    def exposed(*a, **k):
        out = real(*a, **k)
        first = out["done"][0]
        out["records"][first] = out["records"][first] | {"channel_qc": {"ABD": {"flags": [], "robust_scale": 0.0}}}
        return out

    monkeypatch.setattr(ev, "check_embeddings", exposed)
    with pytest.raises(ValueError, match="voie constante"):
        ev.precheck(setup)
    assert not setup.marker_dir.exists() or not any(setup.marker_dir.iterdir())


def test_constant_channels_ignores_zero_filled_and_normal_channels():
    records = {
        "a": {"channel_qc": {"ABD": {"robust_scale": 0.0}, "ECG": {"robust_scale": 3.0}}},
        "b": {"channel_qc": {"ABD": {"robust_scale": 0.0}}, "zero_filled": ["ABD"]},
        "c": {"channel_qc": {"ECG": {"robust_scale": 2.0}}},
    }
    assert ev.constant_channels(records) == {"a": ["ABD"]}
