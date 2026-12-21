"""Phase B : format neutre, effectifs, plis par patient, verdict et comparaison des emplacements (signaux fictifs)."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_phase_b as pb
from src.data.phase_b_source import data_sha256, load_source, measure_interval, prepare_sensor

MINUTES = 30


def spo2(events_per_hour, rng, minutes=MINUTES):
    """SpO2 à 96 % avec des désaturations de 5 points pendant 30 s, bien séparées."""
    signal = np.full(minutes * 60, 96.0) + 0.3 * np.sin(np.arange(minutes * 60) / 200)
    n = round(events_per_hour * minutes / 60)
    for start in np.linspace(150, minutes * 60 - 60, n).astype(int) + rng.integers(0, 5):
        signal[start : start + 30] -= 5
    return signal


def write_source(folder, patients, placements=("poignet",), stable=True, header_extra=()):
    """`patients` : {nom: (iah, {emplacement: signal ou None}, psg, colonnes en plus)}."""
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"nom": "essai", "identifiant_stable": stable, "emplacements": list(placements)}
    (folder / "source.json").write_text(json.dumps(meta), encoding="utf-8")
    lines = [",".join(["patient", "iah_3", *header_extra])]
    for name, (ahi, signals, psg, extra) in patients.items():
        lines.append(",".join([name, str(ahi), *[extra.get(c, "") for c in header_extra]]))
        np.savez(folder / f"{name}.npz", psg=psg, **{k: v for k, v in signals.items() if v is not None})
    (folder / "patients.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def cohort(rng, per_class, placements=("poignet",), quality=None):
    """Capteur fidèle, sauf aux emplacements de `quality` où une part des nuits ne montre aucune désaturation."""
    patients = {}
    for i in range(2 * per_class):
        sick = i % 2 == 0
        psg = spo2(40 if sick else 2, rng) + 1e-6 * i  # nuits distinctes : deux contenus identiques sont refusés
        signals = {}
        for p in placements:
            fails = rng.random() < (quality or {}).get(p, 0.0)
            signals[p] = np.full(len(psg), 96.0) + rng.normal(0, 0.2, len(psg)) if fails else psg.copy()
        patients[f"p{i:03d}"] = (30 if sick else 5, signals, psg, {})
    return patients


@pytest.fixture
def short_nights(monkeypatch):
    monkeypatch.setattr(pb, "READINGS", {"principale": 20 * 60, "secondaire_2h": 10 * 60})
    monkeypatch.setattr(pb, "N_BOOT", 60)


def test_sensor_values_are_held_ten_seconds_at_most():
    signal = np.full(100, np.nan)
    signal[::5] = 95.0
    assert measure_interval(signal) == 5
    held, seconds = prepare_sensor(signal, sparse=False)
    assert np.isfinite(held).all() and seconds == 100
    signal[:] = np.nan
    signal[[0, 30, 60, 90]] = 95.0
    assert prepare_sensor(signal, sparse=True)[1] == 120  # 4 mesures espacées de 30 s, sans maintien
    assert prepare_sensor(signal, sparse=False)[1] == 40
    assert prepare_sensor(np.full(50, 30.0), sparse=False)[1] == 0  # hors de la plage 50 à 100 %


@pytest.mark.parametrize(
    "edit",
    [
        lambda f: (f / "patients.csv").write_text("patient,iah_3\na,10\na,20\n", encoding="utf-8"),
        lambda f: (f / "patients.csv").write_text("patient,iah_ia\na,10\n", encoding="utf-8"),
        lambda f: (f / "patients.csv").write_text("patient,iah_3\na,-1\n", encoding="utf-8"),
        lambda f: (f / "source.json").write_text(
            '{"nom": "x", "identifiant_stable": true, "emplacements": ["cheville"]}', encoding="utf-8"
        ),
    ],
)
def test_invalid_sources_are_refused(tmp_path, edit):
    write_source(tmp_path, cohort(np.random.default_rng(0), 1))
    edit(tmp_path)
    with pytest.raises(ValueError):
        load_source(tmp_path)


def test_first_available_scoring_is_used_for_the_whole_source(tmp_path):
    write_source(tmp_path, cohort(np.random.default_rng(0), 1))
    (tmp_path / "patients.csv").write_text("patient,iah_4,iah_3_eveil\np000,1,\np001,2,20\n", encoding="utf-8")
    source = load_source(tmp_path)
    assert source["reference"] == "iah_3_eveil"
    assert np.isnan(source["patients"]["p000"]["ahi"]) and source["patients"]["p001"]["ahi"] == 20


def test_missing_placement_needs_a_cause_and_is_counted(tmp_path, short_nights):
    rng = np.random.default_rng(1)
    patients = cohort(rng, 2)
    ahi, _, psg, _ = patients["p001"]
    patients["p001"] = (ahi, {"poignet": None}, psg, {})
    write_source(tmp_path, patients, header_extra=("cause_poignet",))
    assert pb.structure(tmp_path)["problems"] == ["p001 : poignet absent sans cause"]
    patients["p001"] = (ahi, {"poignet": None}, psg, {"cause_poignet": "batterie"})
    write_source(tmp_path, patients, header_extra=("cause_poignet",))
    checked = pb.structure(tmp_path)
    assert checked["problems"] == []
    measured = pb.counts(checked["source"], checked["status"]["poignet"]["principale"])
    assert measured["by_class"]["<15"] == {"batterie": 1, "retenue": 1} and measured["measurable_share"] == 0.75


@pytest.mark.parametrize(
    "positives, negatives, level",
    [(300, 19, "question 1 seulement"), (20, 300, "description"), (79, 80, "description"), (80, 80, "verdict")],
)
def test_publication_level_follows_the_smallest_class(positives, negatives, level):
    assert pb.publication_level(positives, negatives) == level


def test_one_patient_stays_in_the_same_half_everywhere(tmp_path):
    write_source(tmp_path, cohort(np.random.default_rng(2), 10, ("bras", "poignet")), ("bras", "poignet"))
    source = load_source(tmp_path)
    folds = pb.patient_folds(source)
    assert set(folds) == set(source["patients"])
    for sick in (30, 5):
        halves = [folds[n] for n, p in source["patients"].items() if p["ahi"] == sick]
        assert sorted(halves) == [0] * 5 + [1] * 5


def test_small_source_publishes_the_sensor_error_only(tmp_path, short_nights):
    write_source(tmp_path, cohort(np.random.default_rng(3), 4))
    report, _ = pb.analyse(tmp_path, pb.structure(tmp_path))
    wrist = report["principale"]["placements"]["poignet"]
    assert wrist["question_2"] == {"nights": 8, "positive_15": 4, "level": "question 1 seulement"}
    assert wrist["question_1"]["nights"] == 8 and wrist["contre_epreuve"] is None
    assert wrist["question_1"]["reading"] == "simulation trop sévère sur ce point"  # capteur parfait
    assert report["lecture"].startswith("sans verdict")


def test_slow_sensor_has_no_odi(tmp_path, short_nights):
    patients = cohort(np.random.default_rng(4), 2)
    for name, (ahi, signals, psg, extra) in patients.items():
        rare = np.full(len(psg), np.nan)
        rare[::20] = signals["poignet"][::20]
        patients[name] = (ahi, {"poignet": rare}, psg, extra)
    write_source(tmp_path, patients)
    checked = pb.structure(tmp_path)
    assert checked["sparse"] == ["poignet"]
    nights = pb.load_nights(tmp_path, checked, "poignet", "principale")
    assert len(nights) == 4 and all(np.isnan(n["odi"]) for n in nights)


def fake_nights(rng, per_class, gap, name="p"):
    """Nuits déjà lues, ODI fictifs : évite de synthétiser des centaines de signaux."""
    return [
        {
            "patient": f"{name}{i:03d}",
            "ahi": 30.0 if i % 2 == 0 else 5.0,
            "group": "patient" if i % 4 < 2 else "temoin",
            "skin": None,
            "odi": float(rng.normal(gap if i % 2 == 0 else 0, 1)),
            "psg_odi": float(rng.normal(20 if i % 2 == 0 else 2, 1)),
        }
        for i in range(2 * per_class)
    ]


def folds_of(nights):
    source = {"patients": {n["patient"]: {"ahi": n["ahi"]} for n in nights}}
    return pb.patient_folds(source)


def test_verdict_only_for_the_main_reading_with_enough_patients():
    rng = np.random.default_rng(5)
    nights = fake_nights(rng, 100, 4)
    folds = folds_of(nights)
    main = pb.screening_question(nights, folds, "bras", verdict_allowed=True)
    assert main["adaptation_du_seuil"]["success_criterion"]["success"] is True
    assert main["adaptation_du_seuil"]["sans_les_temoins"]["nights"] == 100
    assert "success_criterion" not in main["transfert_sans_reglage"]
    assert pb.final_reading(main, "bras", ["bras"]) == "critère atteint après adaptation du seuil, au bras"
    other = pb.screening_question(nights, folds, "poignet", verdict_allowed=False)
    assert "success_criterion" not in other["adaptation_du_seuil"]
    few = fake_nights(rng, 79, 4)
    described = pb.screening_question(few, folds_of(few), "bras", verdict_allowed=True)
    assert described["level"] == "description" and "success_criterion" not in described["adaptation_du_seuil"]


def test_failed_criterion_gives_the_planned_consequence():
    nights = fake_nights(np.random.default_rng(6), 100, 0.2)
    result = pb.screening_question(nights, folds_of(nights), "poignet", verdict_allowed=True)
    assert pb.final_reading(result, "poignet", ["poignet"]).endswith("la piste passe au bras ou au doigt")
    assert "laboratoire" in pb.final_reading(result, "bras", ["bras", "poignet"])


def test_threshold_of_a_patient_is_learned_without_them():
    nights = fake_nights(np.random.default_rng(7), 30, 2)
    folds = folds_of(nights)
    reference = pb.screening_question(nights, folds, "bras", True)
    half0 = [n for n in nights if folds[n["patient"]] == 0]
    for night in half0:
        night["odi"] += 100  # change le seuil appris sur la moitié 0, donc les décisions de la moitié 1 seulement
    moved = pb.screening_question(nights, folds, "bras", True)
    first, second = reference["adaptation_du_seuil"], moved["adaptation_du_seuil"]
    assert second["thresholds_by_fold"][0] == first["thresholds_by_fold"][0]
    assert second["thresholds_by_fold"][1] == pytest.approx(first["thresholds_by_fold"][1] + 100)


def test_placements_are_compared_on_common_patients_only():
    rng = np.random.default_rng(8)
    arm, wrist = fake_nights(rng, 40, 4), fake_nights(rng, 40, 0.5)[:70]
    folds = folds_of(arm)
    screening = {p: pb.screening_question(n, folds, p, False) for p, n in (("bras", arm), ("poignet", wrist))}
    gap = pb.compare_placements({"bras": arm, "poignet": wrist}, screening)["poignet_moins_bras"]
    assert gap["patients"] == 70 and gap["auc"]["diff"] < 0 and gap["auc"]["ci95"][1] < 0


def test_whole_passage_publishes_no_patient(tmp_path, short_nights, monkeypatch):
    rng = np.random.default_rng(9)
    placements = ("bras", "poignet")
    folder = tmp_path / "source"
    write_source(folder, cohort(rng, 22, placements, {"poignet": 0.6}), placements)
    plan = tmp_path / "plan.md"
    plan.write_text("# Plan\n", encoding="utf-8")
    monkeypatch.setattr(pb, "PLAN", plan)
    monkeypatch.setattr(pb, "ROOT", tmp_path)
    monkeypatch.setattr(pb, "MARKER_DIR", tmp_path / "runs")
    monkeypatch.setattr(pb, "uncommitted", lambda paths: [])
    monkeypatch.setattr(pb, "ignored_by_git", lambda path: True)
    monkeypatch.setattr(pb, "run_environment", lambda root: {"code_modified": False, "code_commit": "x"})
    monkeypatch.setattr(sys, "argv", ["evaluate_phase_b.py", "--data", str(folder)])
    with pytest.raises(SystemExit):  # section de réception absente
        pb.main()
    assert not (tmp_path / "runs").exists()
    sha = pb.precheck(folder)["data_sha256"]
    plan.write_text(f"# Plan\n\n## Réception : essai\n\n{sha}\n", encoding="utf-8")
    pb.main()
    text = (tmp_path / "results/phase_b_essai.json").read_text(encoding="utf-8")
    report = json.loads(text)
    assert not any(f"p{i:03d}" in text for i in range(44))
    arm = report["principale"]["placements"]["bras"]["question_2"]
    assert arm["level"] == "description" and arm["adaptation_du_seuil"]["sensitivity"] == 1.0
    assert report["principale"]["comparaisons"]["poignet_moins_bras"]["sensitivity"]["diff"] < 0
    assert report["principale"]["placements"]["bras"]["contre_epreuve"]["nights"] == 44
    assert json.loads((tmp_path / "runs/phase_b_essai.json").read_text(encoding="utf-8"))["state"] == "completed"
    with pytest.raises(SystemExit):  # un seul passage par source
        pb.main()


@pytest.mark.parametrize(
    "column, value",
    [
        ("cause_poignet", "retenue"),
        ("cause_poignet", "libre_test"),
        ("peau", "plutôt claire"),
        ("groupe", "suivi en 2025"),
    ],
)
def test_free_text_columns_accept_only_defined_codes(tmp_path, column, value):
    patients = cohort(np.random.default_rng(5), 2)
    ahi, signals, psg, _ = patients["p001"]
    patients["p001"] = (ahi, signals, psg, {column: value})
    write_source(tmp_path, patients, header_extra=(column,))
    with pytest.raises(ValueError, match="codes prévus"):
        load_source(tmp_path)


@pytest.mark.parametrize("names", [("P001", "p001"), ("../p001", "p002"), ("p 001", "p002")])
def test_patient_identifiers_are_simple_and_unique_ignoring_case(tmp_path, names):
    rng = np.random.default_rng(6)
    folder = tmp_path / "source"
    folder.mkdir()
    (folder / "source.json").write_text(
        json.dumps({"nom": "essai", "identifiant_stable": True, "emplacements": ["poignet"]}), encoding="utf-8"
    )
    (folder / "patients.csv").write_text("patient,iah_3\n" + "".join(f"{n},5\n" for n in names), encoding="utf-8")
    np.savez(folder / "p002.npz", psg=spo2(2, rng), poignet=spo2(2, rng))
    with pytest.raises(ValueError, match="identifiant"):
        load_source(folder)


def test_night_without_ahi_nor_signal_nor_cause_is_flagged(tmp_path, short_nights):
    patients = cohort(np.random.default_rng(7), 2)
    patients["p001"] = ("", {}, patients["p001"][2], {})
    write_source(tmp_path, patients, header_extra=("cause_poignet",))
    (tmp_path / "p001.npz").unlink()
    checked = pb.structure(tmp_path)
    assert checked["problems"] == ["p001 : poignet absent sans cause"]
    assert checked["status"]["poignet"]["principale"]["p001"] == "IAH absent"


def test_measurable_share_is_zero_without_any_signal(tmp_path, short_nights):
    patients = {f"p{i:03d}": (30 if i % 2 else 5, {}, np.zeros(1), {"cause_poignet": "batterie"}) for i in range(4)}
    write_source(tmp_path, patients, header_extra=("cause_poignet",))
    for name in patients:
        (tmp_path / f"{name}.npz").unlink()
    checked = pb.structure(tmp_path)
    measured = pb.counts(checked["source"], checked["status"]["poignet"]["principale"])
    assert checked["problems"] == [] and measured["measurable_share"] == 0
    assert all(set(c) == {"batterie"} for c in measured["by_class"].values())


def test_reception_section_must_be_exact_and_hold_its_own_fingerprint():
    a, b = "a" * 64, "b" * 64
    good = f"# Plan\n\n## Réception : essai\n\n{a}\n\n## Réception : essai-2\n\n{b}\n"
    assert pb.reception_blocker(good, "essai", a) is None and pb.reception_blocker(good, "essai-2", b) is None
    assert "absente" in pb.reception_blocker(good, "essai", b)  # empreinte croisée entre noms proches
    assert "absente ou en double" in pb.reception_blocker("## Réception : essai-2\n" + a, "essai", a)
    assert "absente ou en double" in pb.reception_blocker(good + f"\n## Réception : essai\n{a}\n", "essai", a)


def test_secondary_readings_are_never_labelled_verdict():
    rng = np.random.default_rng(5)
    nights = fake_nights(rng, 100, 4)
    other = pb.screening_question(nights, folds_of(nights), "poignet", verdict_allowed=False)
    assert other["level"] == "description" and other["sample_allows_verdict"] and not other["verdict_allowed"]
    main = pb.screening_question(nights, folds_of(nights), "bras", verdict_allowed=True)
    assert main["level"] == "verdict" and main["verdict_allowed"]


def test_same_night_under_two_identifiers_is_refused(tmp_path):
    rng = np.random.default_rng(7)
    night = spo2(2, rng)
    write_source(tmp_path, {"p001": (5, {"poignet": night}, night, {}), "p002": (5, {"poignet": night}, night, {})})
    with pytest.raises(ValueError, match="même contenu"):
        data_sha256(tmp_path, load_source(tmp_path)["patients"])
