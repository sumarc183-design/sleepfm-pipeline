"""Passage unique de bout en bout sur données synthétiques (audit du 1er décembre 2026).

Précontrôle, marqueur, lecture des nuits, trois verdicts et rapport, dans un dossier temporaire. Les
lectures lourdes (caches, annotations, CSV officiel, règle MESA) sont remplacées par des données
synthétiques ; la logique du passage, elle, est celle du script.
"""

import argparse
import json

import numpy as np
import pytest

from scripts import evaluate_shhs1_recalibrated as ev
from src.data.cache_contract import file_sha256


def synthetic_nights(n, seed, odi_missing=0):
    rng = np.random.default_rng(seed)
    truth = rng.random(n) < 0.35
    ahi = np.where(truth, rng.uniform(15, 60, n), rng.uniform(0, 14.9, n))
    odi = np.where(truth, rng.gamma(4, 6, n), rng.gamma(2, 3, n))
    estimated = np.where(truth, rng.normal(8, 4, n), rng.normal(2, 3, n))
    odi[:odi_missing] = np.nan
    return ahi, odi, estimated


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """Arguments et remplacements communs ; renvoie une fonction qui règle les nuits d'évaluation."""
    cal_ahi, cal_odi, cal_est = synthetic_nights(400, seed=1)
    rules = ev.fit_rules(cal_est, cal_odi, cal_ahi >= 15) | {
        "plan_sha256": file_sha256(ev.PLAN),
        "mesa_rule_sha256": "0" * 64,
    }
    annotations = tmp_path / "annotations"
    annotations.mkdir()
    args = argparse.Namespace(
        out=tmp_path / "prive" / "shhs1_recalibree",
        rule=tmp_path / "regle.json",
        expected_rule_sha="f" * 64,
        mesa_rule=tmp_path / "regle_mesa.json",
        sample=tmp_path / "liste.json",
        embeddings=tmp_path / "embeddings",
        annotations_dir=annotations,
        xml_pattern="{subject}-nsrr.xml",
        official_csv=tmp_path / "officiel.csv",
        marker_dir=tmp_path / "nsrr_runs",
    )
    args.official_csv.write_text("nsrrid\n", encoding="utf-8")  # empreinte consignée dans le rapport
    monkeypatch.setattr(ev, "uncommitted", lambda paths: [])
    monkeypatch.setattr(ev, "load_recalibrated", lambda path, sha: rules)
    monkeypatch.setattr(ev, "load_rule", lambda path, sha: {"model": None, "threshold": 0.5, "a": 0.0, "b": 1.0})
    monkeypatch.setattr(ev, "load_frozen", lambda *paths: {"checkpoints": {}})
    monkeypatch.setattr(ev, "annotation_problems", lambda *a: None)
    monkeypatch.setattr(ev, "constant_channels", lambda records: {})
    monkeypatch.setattr(ev, "csv_columns", lambda path: ["nsrrid", *ev.SHHS_COVARIATES])

    def nights(n=300, seed=2, odi_missing=0, rejected=10):
        ahi, odi, estimated = synthetic_nights(n, seed, odi_missing)
        subjects = [f"shhs1-{200001 + i}" for i in range(n)]
        done, refused = subjects[rejected:], {s: "AIRFLOW : voie plate" for s in subjects[:rejected]}
        for s in done:
            (annotations / f"{s}-nsrr.xml").write_text("<xml/>", encoding="utf-8")
        values = dict(zip(subjects, zip(ahi, odi, estimated, strict=True), strict=True))
        monkeypatch.setattr(ev, "eval_subjects", lambda path: (subjects, "a" * 64))
        monkeypatch.setattr(
            ev,
            "check_sample_embeddings",
            lambda folder, subs, checkpoints: {"done": done, "rejected": refused, "records": {s: {} for s in done}},
        )
        monkeypatch.setattr(
            ev,
            "official_reference",
            lambda path, key, columns: {
                ev.PRIMARY: {200001 + i: float(ahi[i]) for i in range(n)},
                "ahi_a0h4": {200001 + i: float(ahi[i]) for i in range(n)},
            },
        )
        monkeypatch.setattr(
            ev,
            "shhs_covariates",
            lambda path: {
                200001 + i: {"age_s1": 60.0, "gender": 1.0, "bmi_s1": 28.0, "ndes3ph": odi[i] * 7, "slpprdp": 420.0}
                for i in range(n)
            },
        )

        def night_values(args_, checked, subject):
            ahi_s, _, est = values[subject]
            if subject == done[0]:
                return {"excluded": "sommeil < 1 h"}
            return {"estimated_ahi": float(est), ev.PRIMARY: float(ahi_s), "rate": 0.0}

        monkeypatch.setattr(ev, "night_values", night_values)
        return subjects, done

    return args, nights


def test_full_pass_writes_report_marker_and_refuses_second_run(setup):
    args, nights = setup
    subjects, done = nights()
    report = ev.run(args)
    marker = args.marker_dir / f"shhs1-recalibree-{'a' * 12}-{'f' * 12}.json"
    state = json.loads(marker.read_text(encoding="utf-8"))
    assert state["state"] == "completed"
    assert state["report_sha256"] == file_sha256(args.out.with_name(args.out.name + ".json"))
    assert report["nights"] == {
        "sample": 300,
        "evaluated": 289,  # 10 refusées, 1 exclue
        "with_odi": 289,
        "positive_15": report["nights"]["positive_15"],
        "excluded": 11,
        "exclusion_reasons": ["AIRFLOW", "sommeil < 1 h"],
    }
    for key in ("C_recalibrated_threshold", "B_embeddings_and_odi", "A_odi_alone"):
        assert report[key]["success_criterion"]["verdict"] in {
            "réussi",
            "échoué",
            "non concluant (effectif insuffisant)",
        }
    assert report["B_versus_A"]["computable"] is True
    assert report["secondary_reading"]["auc_A_odi"] is not None
    with np.load(args.out.with_name(args.out.name + ".nights.npz")) as data:
        assert len(data["subject"]) == 289 and "probability_B" in data.files
    with pytest.raises(ValueError, match="une fois"):
        ev.run(args)  # sorties existantes : refus avant tout calcul


def test_marker_exists_refuses_before_any_output(setup):
    args, nights = setup
    nights()
    args.marker_dir.mkdir(parents=True)
    (args.marker_dir / f"shhs1-recalibree-{'a' * 12}-{'f' * 12}.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="déjà lancée"):
        ev.run(args)
    assert not args.out.parent.exists()


def test_nights_without_odi_keep_c_verdict(setup):
    args, nights = setup
    nights(n=120, odi_missing=120, rejected=0)  # aucun ODI : A et B sans nuit
    report = ev.run(args)
    assert report["nights"]["with_odi"] == 0
    assert report["B_embeddings_and_odi"]["success_criterion"]["verdict"].startswith("non concluant")
    assert report["B_versus_A"]["computable"] is False
    assert report["C_recalibrated_threshold"]["nights"] == 119


def test_plan_changed_since_rule_was_frozen(setup, monkeypatch):
    args, nights = setup
    nights()
    rules = ev.load_recalibrated(None, None) | {"plan_sha256": "0" * 64}
    monkeypatch.setattr(ev, "load_recalibrated", lambda path, sha: rules)
    with pytest.raises(ValueError, match="Plan modifié"):
        ev.run(args)
    assert not args.marker_dir.exists()


def test_failure_after_marker_is_recorded(setup, monkeypatch):
    args, nights = setup
    nights()

    def broken(*a, **k):
        raise RuntimeError("panne simulée")

    monkeypatch.setattr(ev, "predict", broken)
    with pytest.raises(RuntimeError):
        ev.run(args)
    marker = args.marker_dir / f"shhs1-recalibree-{'a' * 12}-{'f' * 12}.json"
    assert json.loads(marker.read_text(encoding="utf-8"))["state"] == "failed"
