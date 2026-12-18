"""Réglage avant le gel : lecture des hypnogrammes DCSM et règle de choix du plan du 18-12."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import tune_tools_before_freeze as tune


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
