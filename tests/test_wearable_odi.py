"""Étude de faisabilité : extraction de la SpO2 et évaluation, sur signaux et fichiers synthétiques."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from scripts import evaluate_wearable_odi as ev
from scripts import extract_spo2_nsrr as ex


def spo2_night(events_per_hour, hours=6):
    spo2 = np.full(hours * 3600, 96.0, np.float32)
    for start in np.linspace(300, len(spo2) - 300, events_per_hour * hours).astype(int):
        spo2[start : start + 25] -= 4
    return spo2


@pytest.mark.nsrr_lists
def test_frozen_list_is_the_committed_one_and_groups_are_disjoint():
    assert ev.file_sha256(ex.NIGHTS) == ev.NIGHTS_SHA256
    nights = json.loads(ex.NIGHTS.read_text(encoding="utf-8"))
    assert [len(nights[g]) for g in (ev.TRAIN, *ev.TESTS)] == [400, 679, 500]
    assert len(set(ex.cohort_nights(nights, "shhs1"))) == 1079
    assert ex.cohort_nights(nights, "mesa") == nights["mesa_test"]


def test_scenarios_match_the_plan():
    a1, a2 = ev.SCENARIOS["A1"], ev.SCENARIOS["A2"]
    assert (round(a1.offset_sd, 2), round(a1.slow_sd, 2), a1.lost_fraction) == (1.14, 1.64, 0.04)
    assert (round(a2.offset_sd, 2), round(a2.slow_sd, 2), a2.lost_fraction) == (2.0, 2.87, 0.32)
    assert [s.slow_sd for n, s in ev.SCENARIOS.items() if n.startswith("A2_")] == [0, 0.5, 1, 2]


def test_extract_lot_keeps_spo2_only_and_always_deletes_edf(monkeypatch, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    for name in ("a", "b"):
        (tmp_path / f"{name}.edf").write_bytes(b"x")

    def read(edf, cohort):
        if edf.stem == "b":
            raise ValueError("signal SPO2 trouvé 0 fois")
        return {"spo2": spo2_night(1), "rate": 1.0, "unit": ""}

    monkeypatch.setattr(ex, "read_spo2", read)
    ex.extract_lot("shhs1", ["a", "b", "c"], tmp_path, out)
    assert not list(tmp_path.glob("*.edf"))
    assert ex.pending(["a", "b", "c"], out) == ["c"]  # c, non téléchargée, sera retentée
    assert len(ev.load_spo2(out / "a.npz")) == 6 * 3600
    assert "SPO2" in (out / "b.skipped").read_text(encoding="utf-8")


def test_load_spo2_refuses_fractions(tmp_path):
    ex.save_night(tmp_path, "n", {"spo2": np.full(100, 0.96), "rate": 1.0, "unit": ""})
    with pytest.raises(ValueError):
        ev.load_spo2(tmp_path / "n.npz")


def test_degraded_odi_depends_only_on_the_night():
    spo2 = spo2_night(10).astype(float)
    first, again, other = (ev.night_odis(s, spo2) for s in ("shhs1-1", "shhs1-1", "shhs1-2"))
    assert first == again
    assert first["A0"] == other["A0"] == pytest.approx(10)
    assert first["A2"] != other["A2"]


def test_thresholds_come_from_training_and_only_a2_gets_a_verdict():
    rng = np.random.default_rng(0)

    def table(n, shift=0.0):
        ahi = rng.uniform(0, 40, n)
        return {ev.REFERENCE: ahi, **{k: ahi + shift for k in ("technicien", *ev.SCENARIOS)}}

    tables = {ev.TRAIN: table(400), "shhs1_test": table(500), "mesa_test": table(500, shift=10)}
    out = ev.summarize(tables)
    assert out["thresholds"]["A2"] == pytest.approx(15, abs=0.5)
    assert out["shhs1_test"]["A2"]["success_criterion"]["success"]
    assert out["mesa_test"]["A2"]["specificity"] < 0.5  # seuil appliqué tel quel
    assert "success_criterion" not in out["shhs1_test"]["A0"]
    by_class = out["shhs1_test"]["A0"]["positive_by_severity"]
    assert sum(c["nights"] for c in by_class.values()) == 500
    assert by_class["<5"]["positive"] == 0


@pytest.fixture
def study(monkeypatch, tmp_path):
    nights = {
        "shhs1_train": [f"shhs1-{i}" for i in range(1, 21)],
        "shhs1_test": [f"shhs1-{i}" for i in range(21, 41)],
        "mesa_test": [f"mesa-sleep-{i:04d}" for i in range(1, 21)],
    }
    path = tmp_path / "nights.json"
    path.write_text(json.dumps(nights), encoding="utf-8")
    csvs = {}
    for cohort, key in (("shhs1", "nsrrid"), ("mesa", "mesaid")):
        folder = tmp_path / cohort / "spo2"
        folder.mkdir(parents=True)
        lines = [",".join((key, ev.REFERENCE, *ev.TECHNICIAN[cohort]))]
        for subject in ex.cohort_nights(nights, cohort):
            number = ev.subject_number(subject)
            rate = 2 + 28 * (number % 2)
            ex.save_night(folder, subject, {"spo2": spo2_night(rate), "rate": 1.0, "unit": "%"})
            lines.append(f"{number},{rate},{rate * 6},360")
        csvs[cohort] = tmp_path / f"{cohort}.csv"
        csvs[cohort].write_text("\n".join(lines) + "\n", encoding="utf-8")
    for name, value in {
        "NIGHTS": path, "NIGHTS_SHA256": ev.file_sha256(path), "MARKER": tmp_path / "marker.json",
        "OUT": tmp_path / "out.json", "PRIVATE": tmp_path / "prive/nuits.npz",
        "uncommitted": lambda paths: [], "ignored_by_git": lambda p: True,
        "run_environment": lambda root: {"code_modified": False, "code_commit": "abc", "untracked_code": []},
    }.items():  # fmt: skip
        monkeypatch.setattr(ev, name, value)
    monkeypatch.setattr(type(ev.NIGHTS), "relative_to", lambda self, *a: self)
    argv = ["x", "--data", str(tmp_path), "--shhs1-csv", str(csvs["shhs1"]), "--mesa-csv", str(csvs["mesa"])]
    return SimpleNamespace(root=tmp_path, argv=argv, monkeypatch=monkeypatch)


def test_single_pass_end_to_end(study):
    short = study.root / "shhs1/spo2/shhs1-21.npz"
    short.unlink()
    ex.save_night(short.parent, "shhs1-21", {"spo2": spo2_night(2, hours=3), "rate": 1.0, "unit": "%"})
    study.monkeypatch.setattr("sys.argv", [*study.argv, "--precheck-only"])
    ev.main()
    assert not ev.MARKER.exists()
    study.monkeypatch.setattr("sys.argv", study.argv)
    ev.main()
    report = json.loads(ev.OUT.read_text(encoding="utf-8"))
    assert report["nights"]["shhs1_test"] == {"kept": 19, "excluded": {"moins de 4 h de SpO2 valide": 1}}
    assert report["shhs1_test"]["A0"]["auc"] == 1.0
    assert "shhs1-2" not in ev.OUT.read_text(encoding="utf-8")  # aucun identifiant dans le rapport publié
    assert json.loads(ev.MARKER.read_text(encoding="utf-8"))["state"] == "completed"
    with pytest.raises(SystemExit, match="un seul passage"):
        ev.main()


def test_precheck_refuses_missing_nights(study):
    (study.root / "mesa/spo2/mesa-sleep-0003.npz").unlink()
    study.monkeypatch.setattr("sys.argv", study.argv)
    with pytest.raises(SystemExit, match="1 nuit"):
        ev.main()
    assert not ev.MARKER.exists()
