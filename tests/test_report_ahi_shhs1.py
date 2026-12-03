"""Rapport Markdown du passage SHHS-1, sur un rapport synthétique (aucune donnée SHHS-1 lue)."""

import json

from scripts import report_ahi


def synthetic_report() -> dict:
    return {
        "kind": "shhs1_mesa_rule_confirmation",
        "cohort": "shhs1",
        "nights": {
            "sample": 1600,
            "evaluated": 1380,
            "positive_15": 400,
            "excluded": 220,
            "exclusion_reasons": ["AIRFLOW", "ABD"],
        },
        "rule": {"threshold": 0.6454, "a": -3.359, "b": 0.801},
        "primary": {
            "reference": "ahi_a0h3",
            "sensitivity": 0.70,
            "specificity": 0.80,
            "auc": 0.83,
            "bootstrap_ci95": {"sensitivity": [0.65, 0.75], "specificity": [0.77, 0.83], "auc": [0.80, 0.86]},
        },
        "clopper_pearson_ci95": {"sensitivity": [0.652, 0.748], "specificity": [0.774, 0.825]},
        "success_criterion": {
            "lower_bound": 0.60,
            "min_nights_per_class": 80,
            "by_class": {"sensitivity": "réussi", "specificity": "réussi"},
            "verdict": "réussi",
            "success": True,
        },
        "secondary_references": {
            "ahi_a0h4": {"nights": 1380, "sensitivity": 0.85, "specificity": 0.70},
            "reference_13_novembre": {"nights": 1378, "sensitivity": 0.55, "specificity": 0.90},
        },
        "reference_comparisons": {
            "demography_fit_nights_mesa": 2050,
            "demography": {
                "nights": 1370,
                "auc": 0.71,
                "auc_rule_same_nights": 0.83,
                "auc_difference_rule_minus_reference_ci95": [0.09, 0.15],
            },
            "odi": {"nights": 12, "auc": None},
        },
        "secondary_reading": {"error": "ValueError"},
    }


def write(tmp_path, report) -> str:
    path = tmp_path / "shhs1.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return report_ahi.render(path)


def test_shhs1_report_shows_counts_criterion_and_verdict(tmp_path):
    text = write(tmp_path, synthetic_report())
    assert "IAH officiel `ahi_a0h3`" in text
    assert "évaluées : 1380 ; exclues : 220" in text
    assert "positives (IAH ≥ 15) : 400 ; négatives : 980" in text
    assert "| Sensibilité | 70 % | [65 ; 75] | [65 ; 75] | réussi |" in text
    assert "| AUC de l'IAH estimé | 0.83 | — | [0.80 ; 0.86] | — |" in text
    assert "**Verdict** : réussi\n" in text
    assert "dépasser 60 %, avec au moins 80 nuits par classe" in text


def test_shhs1_report_secondary_and_comparisons(tmp_path):
    text = write(tmp_path, synthetic_report())
    assert "| IAH officiel à 4 % (`ahi_a0h4`) | 1380 | 85 % | 70 % |" in text
    assert "| Démographie (âge, sexe, IMC), ajustée sur MESA | 1370 | 0.71 | 0.83 | [0.09 ; 0.15] |" in text
    assert "| ODI à 3 % | 12 | couverture insuffisante | — | — |" in text
    assert "Seconde lecture : en échec" in text


def test_shhs1_report_never_prints_error_text_or_reasons(tmp_path):
    report = synthetic_report()
    report["reference_comparisons"] = {"error": "KeyError: 'shhs1-200001'"}
    report["primary"]["reference"] = "<script>"
    text = write(tmp_path, report)
    assert "Comparaisons en échec" in text
    assert "shhs1-200001" not in text and "<script>" not in text
    assert "AIRFLOW" not in text


def test_shhs1_report_tolerates_missing_fields(tmp_path):
    text = write(tmp_path, {"kind": "shhs1_mesa_rule_confirmation"})
    assert "**Verdict** : n.d.\n" in text
