import json
import sys
from pathlib import Path

import pytest

from scripts import after_extraction as ae
from scripts import report_ahi

ROOT = Path(__file__).resolve().parents[1]


def test_commands_chain_precheck_before_evaluation():
    steps = ae.commands("mesa", Path("prive/resultats/nsrr_ahi_mesa"))
    assert steps["precheck"] == [*steps["evaluate"], "--precheck-only"]
    assert "--official-csv" in steps["evaluate"]
    assert Path(steps["report"][-1]) == Path("prive/resultats/nsrr_ahi_mesa.json")
    assert "--official-csv" not in ae.commands("psgaudio", Path("x"))["evaluate"]


def test_incomplete_extraction_stops_before_any_step(monkeypatch):
    calls = []
    monkeypatch.setattr(ae, "coverage", lambda cohort, out: (["a"], [], ["b"]))
    monkeypatch.setattr(ae, "run", lambda step, command: calls.append(step))
    monkeypatch.setattr(sys, "argv", ["after_extraction.py", "--cohort", "mesa", "--evaluate"])
    with pytest.raises(SystemExit, match="incomplète"):
        ae.main()
    assert calls == []


def test_evaluation_only_on_request(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(ae, "coverage", lambda cohort, out: (["a"], [], []))
    monkeypatch.setattr(ae, "run", lambda step, command: calls.append(step))
    monkeypatch.setitem(ae.COHORTS, "mesa", ae.COHORTS["mesa"] | {"edf_dir": str(tmp_path / "vide")})
    monkeypatch.setattr(sys, "argv", ["after_extraction.py", "--cohort", "mesa"])
    ae.main()
    assert calls == ["recalcul de run_status.json", "précontrôle"]
    calls.clear()
    monkeypatch.setattr(sys, "argv", ["after_extraction.py", "--cohort", "mesa", "--evaluate"])
    ae.main()
    assert calls == ["recalcul de run_status.json", "précontrôle", "évaluation", "rapport"]


def test_failed_step_stops_the_chain(monkeypatch):
    monkeypatch.setattr(ae.subprocess, "call", lambda command, cwd: 3)
    with pytest.raises(SystemExit, match="précontrôle"):
        ae.run("précontrôle", ["x"])


def test_report_renders_ucddb_with_verified_sidecar():
    text = report_ahi.render(ROOT / "results/ucddb_ahi_v2.json")
    assert "descriptif, sans verdict" in text
    assert "empreinte de l'archive des nuits vérifiée" in text
    assert "| OSF | 100 % [59 ; 100] | 61 % [36 ; 83]" in text  # VPP, VPN de la seconde lecture


def test_report_refuses_other_schemas():
    with pytest.raises(ValueError, match="schéma non pris en charge"):
        report_ahi.render(ROOT / "results/respiratory_ahi_physionet2018.json")


def copy_report(tmp_path, change, sidecar=None):
    report = json.loads((ROOT / "results/ucddb_ahi_v2.json").read_text(encoding="utf-8"))
    change(report)
    path = tmp_path / "r.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    if sidecar is not None:
        (tmp_path / "r.secondary.json").write_text(json.dumps(sidecar), encoding="utf-8")
    return path


def test_report_never_shows_subject_identifiers(tmp_path):
    """Audit du 23-11, constat 2 : identifiants injectés dans missing, exclusions, erreurs et clés."""
    secret = "mesa-sleep-9999"

    def inject(report):
        report["cohort"] = secret
        report["nights"]["excluded"] = {secret: f"sommeil trop court ({secret})"}
        report["secondary_reading"] = {"error": f"ValueError: {secret}"}
        report["results"][secret] = report["results"]["osf"]
        block = {"nights": 24, "missing": [secret], "positive_15": 13, "results": {"osf": report["results"]["osf"]}}
        report["official_reference"] = {"csv_sha256": "x", "id_column": secret, "ahi_a0h3": block, secret: block}

    text = report_ahi.render(copy_report(tmp_path, inject))
    assert secret not in text and "9999" not in text
    assert "Nuits exclues : 1." in text
    assert "Seconde lecture : en échec (détail dans le rapport JSON)." in text
    assert "| ahi_a0h3 | OSF | 24 | 13 |" in text


def test_report_rejects_sidecar_from_another_run(tmp_path):
    """Audit du 23-11, constat 5 : un fichier secondaire d'un autre passage est écarté."""
    secondary = json.loads((ROOT / "results/ucddb_ahi_v2.secondary.json").read_text(encoding="utf-8"))
    secondary["source"]["sha256"] = "0" * 64
    text = report_ahi.render(copy_report(tmp_path, lambda r: None, secondary))
    assert "fichier compagnon écarté" in text and "| OSF | 100 %" not in text


def test_report_prefers_embedded_secondary(tmp_path):
    secondary = json.loads((ROOT / "results/ucddb_ahi_v2.secondary.json").read_text(encoding="utf-8"))
    embedded = json.loads(json.dumps(secondary))
    embedded["models"]["osf"]["at_15"]["ppv"] = 0.5

    def embed(report):
        report["secondary_reading"] = embedded

    text = report_ahi.render(copy_report(tmp_path, embed, secondary))
    assert "intégrée au rapport" in text and "| OSF | 50 %" in text


def test_psgaudio_reads_the_v2_cache():
    assert ae.COHORTS["psgaudio"]["embeddings"] == "embeddings/psgaudio_v2"
