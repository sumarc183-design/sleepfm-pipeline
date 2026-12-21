"""Réglage avant le gel : lecture des hypnogrammes DCSM et règle de choix du plan du 18-12."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import tune_tools_before_freeze as tune
from src.data.cache_contract import write_json_atomic


def test_dcsm_stage_is_read_at_the_middle_of_each_window(tmp_path):
    path = tmp_path / "hypnogram.ids"
    path.write_text("0,60,W\n60,45,N1\n105,30,REM\n200,30,N3\n", encoding="utf-8")
    labels = tune.dcsm_labels(path, np.arange(8) * 30.0)
    # milieux 15, 45 : W ; 75 : N1 ; 105 : REM (début inclus) ; 135, 165 : rien ; 195 : rien ; 225 : N3
    assert labels.tolist() == [0, 0, 1, 4, -1, -1, -1, 3]


def kappas(e0_osf, e0_sly, trial, value, combined=None):
    out = {
        "E0": {"osf": [e0_osf], "sleepyland_readapte": [e0_sly]},
        trial: {"osf": [value], "sleepyland_readapte": [0]},
    }
    if combined is not None:
        out[trial]["combinaison"] = [combined]
    return out


def test_choice_needs_a_mean_gain_on_both_sites_without_a_loss():
    gain = {"physionet2018": kappas(0.70, 0.74, "E2", 0.72), "dcsm": kappas(0.60, 0.62, "E2", 0.605)}
    assert tune.choose(gain)["choix"] == "E2"  # +0,02 et +0,005 : moyenne 0,0125
    loss = {"physionet2018": kappas(0.70, 0.74, "E2", 0.74), "dcsm": kappas(0.60, 0.62, "E2", 0.59)}
    assert tune.choose(loss)["choix"] == "E0"  # perte de 0,01 sur DCSM


def test_combination_must_also_beat_the_readapted_sleepyland():
    weak = {"physionet2018": kappas(0.70, 0.74, "E1", 0, 0.73), "dcsm": kappas(0.60, 0.62, "E1", 0, 0.63)}
    assert tune.choose(weak)["choix"] == "E0"  # gagne sur OSF, mais sous SLEEPYLAND réappris à PhysioNet
    strong = {"physionet2018": kappas(0.70, 0.74, "E1", 0, 0.75), "dcsm": kappas(0.60, 0.62, "E1", 0, 0.63)}
    assert tune.choose(strong)["choix"] == "E1"


@pytest.mark.parametrize("trial", ["E1", "E2", "E3"])
@pytest.mark.parametrize("value", [0.0, 0.9])
def test_every_reading_goes_through_the_real_json_writer(tmp_path, trial, value):
    kappa = {s: kappas(0.70, 0.74, trial, value, value if trial == "E1" else None) for s in ("physionet2018", "dcsm")}
    for decision in (tune.preselect(kappa), tune.choose(kappa)):
        write_json_atomic(tmp_path / "r.json", decision)
        assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8")) == decision


def test_preselection_names_two_finalists_and_never_a_choice():
    kappa = {
        s: {
            "E0": {"osf": [0.70], "sleepyland_readapte": [0.74]},
            "E1": {"osf": [0.0], "sleepyland_readapte": [0.0], "combinaison": [0.75]},
            "E2": {"osf": [0.72], "sleepyland_readapte": [0.0]},
            "E3": {"osf": [0.69], "sleepyland_readapte": [0.0]},
        }
        for s in ("physionet2018", "dcsm")
    }
    first = tune.preselect(kappa)
    assert first["finalistes"] == ["E1", "E2"] and "choix" not in first


@pytest.mark.parametrize(
    "sites, trials, seeds",
    [
        (["dcsm", "dcsm"], list(tune.TRIALS), [1]),
        (["physionet2018"], list(tune.TRIALS), [1]),
        (["physionet2018", "dcsm"], ["E0", "E1", "E1"], [1, 2, 3]),
        (["physionet2018", "dcsm"], ["E0", "E1", "E2"], [1, 1, 2]),
        (["physionet2018", "dcsm"], ["E0", "E1"], [1]),
        (["physionet2018", "dcsm"], ["E1", "E2", "E3"], [1, 2, 3]),
    ],
)
def test_requests_outside_the_two_planned_rounds_are_refused(sites, trials, seeds):
    with pytest.raises(SystemExit):
        tune.check_request(sites, trials, seeds)


def test_the_two_planned_rounds_are_accepted():
    assert tune.check_request(["physionet2018", "dcsm"], list(tune.TRIALS), [1]) == "présélection"
    assert tune.check_request(["dcsm", "physionet2018"], ["E0", "E1", "E2"], [1, 2, 3]) == "choix"


@pytest.mark.parametrize(
    "content, message",
    [
        ("", "vide"),
        ("0,30,W\n30,30,MOVE\n", "inconnus"),
        ("0,60,W\n30,30,N2\n", "chevauchent"),
        ("30,30,W\n0,30,N2\n", "chevauchent"),
    ],
)
def test_dcsm_hypnogram_errors_are_refused(tmp_path, content, message):
    path = tmp_path / "hypnogram.ids"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        tune.dcsm_labels(path, np.arange(3) * 30.0)


def test_resume_keeps_finished_trials_only_for_the_same_plan_and_seeds(tmp_path):
    path = tmp_path / "progression.json"
    assert tune.resume(path, "abc", [1]) == {}
    kappa = {"physionet2018": {"E0": {"osf": [0.7]}}}
    path.write_text(json.dumps({"plan_sha256": "abc", "seeds": [1], "kappa": kappa}), encoding="utf-8")
    assert tune.resume(path, "abc", [1]) == kappa
    for plan, seeds in (("autre", [1]), ("abc", [1, 2])):
        with pytest.raises(SystemExit, match="autre plan"):
            tune.resume(path, plan, seeds)
