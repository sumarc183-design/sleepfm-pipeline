import json
import sys

import pytest

from scripts import confirm_tuning_reserved as cr


def kappa(e0_osf, trial, value, sleepyland=0.70):
    method = "combinaison" if trial == "E1" else "osf"
    return {
        "E0": {"osf": [e0_osf] * 3, "sleepyland_readapte": [sleepyland] * 3},
        trial: {"osf": [e0_osf] * 3, "sleepyland_readapte": [sleepyland] * 3} | {method: [value] * 3},
    }


@pytest.mark.parametrize(
    "trial, value, sleepyland, retained",
    [("E2", 0.695, 0.70, "E2"), ("E2", 0.685, 0.70, "E0"), ("E1", 0.71, 0.70, "E1"), ("E1", 0.71, 0.72, "E0")],
)
def test_confirmation_applies_the_choice_rule_on_the_reserved_nights(trial, value, sleepyland, retained):
    reading = cr.confirmation(kappa(0.68, trial, value, sleepyland), trial)
    assert reading["retained"] == retained
    assert isinstance(reading["confirmed"], bool)
    json.dumps(reading)


def test_only_the_choice_report_is_accepted():
    assert cr.chosen_trial({"kind": "tuning_tools_before_freeze", "phase": "choix", "choix": "E2"}) == "E2"
    for bad in ({"kind": "tuning_tools_before_freeze", "phase": "présélection", "choix": "E2"}, {"phase": "choix"}):
        with pytest.raises(SystemExit):
            cr.chosen_trial(bad)


def test_nothing_is_opened_when_E0_is_kept(tmp_path, monkeypatch, capsys):
    choice = tmp_path / "choix.json"
    choice.write_text(json.dumps({"kind": "tuning_tools_before_freeze", "phase": "choix", "choix": "E0"}), "utf-8")
    monkeypatch.setattr(cr.tune, "load_site", lambda *a, **k: pytest.fail("nuit réservée ouverte"))
    monkeypatch.setattr(cr, "run_environment", lambda root: {"code_modified": False, "code_commit": "x"})
    monkeypatch.setattr(sys, "argv", ["confirm", "--choice", str(choice), "--out", str(tmp_path / "out.json")])
    cr.main()
    assert "rien à confirmer" in capsys.readouterr().out
    assert not (tmp_path / "out.json").exists()
