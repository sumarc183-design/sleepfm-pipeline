"""Restitution des écarts et des intervalles selon le nombre de nuits de test."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

import run_baseline as rb
from src.models.linear_probe import compare_probes


@pytest.mark.parametrize(
    ("ci95", "nights", "expected"),
    [
        ([0.067, 0.067], 1, "trop peu de nuits pour conclure"),
        ([0.01, 0.05], 9, "trop peu de nuits pour conclure"),
        ([np.nan, np.nan], 12, "IC non estimable, aucune conclusion"),
        ([0.01, np.inf], 12, "IC non estimable, aucune conclusion"),
        ([0.03, 0.01], 12, "IC non estimable, aucune conclusion"),
        ([0.01, 0.05], 10, "significatif"),
        ([-0.05, -0.01], 10, "significatif"),
        ([-0.01, 0.05], 100, "non significatif"),
    ],
)
def test_verdict_needs_enough_nights(ci95, nights, expected):
    assert rb.difference_verdict(ci95, nights) == expected


@pytest.mark.parametrize("nights", [1, 12])
def test_reading_depends_on_the_number_of_test_nights(nights, capsys, tmp_path):
    rng = np.random.default_rng(0)

    def part(count, prefix):
        y = np.tile(np.arange(5), 8 * count)
        X = rng.normal(size=(len(y), 6)) + y[:, None] * 0.3
        groups = (np.repeat([f"{prefix}{i:02d}" for i in range(count)], 40), np.tile(np.arange(40), count))
        return X, y, groups

    X, y, groups = part(6, "a")
    X_test, y_test, test_groups = part(nights, "b")
    results = compare_probes(
        ["logistic", "logistic_unweighted"], X, y, X_test, y_test, train_groups=groups, test_groups=test_groups
    )
    rb.print_results(results, "données", "poids", False)
    out = capsys.readouterr().out
    assert ("non estimable" in out) == (nights == 1)
    assert ("significatif" in out) == (nights == 12)

    args = SimpleNamespace(
        test_fraction=0.2, seed=42, probes=list(results), max_iter=1000, cv_folds=5, min_gain=0.02, max_gap=0.15
    )
    path = tmp_path / "run.json"
    rb.save_results_json(path, results, None, "données", "poids", args, list(set(groups[0])), list(set(test_groups[0])))
    probes = json.loads(path.read_text(encoding="utf-8"))["probes"]
    absolute = probes["logistic"]["test"]["ci95"]
    paired = probes["logistic_unweighted"]["vs_baseline"]
    assert absolute["n_subjects"] == paired["n_subjects"] == nights
    original_absolute = results["logistic"]["test"]["ci95"]
    original_paired = results["logistic_unweighted"]["vs_baseline"]
    for metric in ("cohen_kappa", "macro_f1"):
        assert absolute[metric] == (None if nights == 1 else original_absolute[metric])
        assert paired[metric]["ci95"] == (None if nights == 1 else original_paired[metric]["ci95"])
        assert paired[metric]["diff"] == original_paired[metric]["diff"]

    if nights == 12:
        # Un intervalle de kappa invalide ne doit pas masquer celui du F1.
        original_absolute["cohen_kappa"] = [np.nan, np.nan]
        original_paired["cohen_kappa"]["ci95"] = [0.01, np.inf]
        results["logistic"]["test"]["roc_auc_macro"] = np.nan
        rb.print_results(results, "données", "poids", False)
        out = capsys.readouterr().out
        assert "IC non estimable" in out and "significatif" not in out
        rb.save_results_json(
            path, results, None, "données", "poids", args, list(set(groups[0])), list(set(test_groups[0]))
        )
        exported = json.loads(path.read_text(encoding="utf-8"), parse_constant=pytest.fail)["probes"]
        test = exported["logistic"]["test"]
        assert test["roc_auc_macro"] is None
        assert test["ci95"]["cohen_kappa"] is None
        assert test["ci95"]["macro_f1"] == absolute["macro_f1"]
        comparison = exported["logistic_unweighted"]["vs_baseline"]
        assert comparison["cohen_kappa"]["ci95"] is None
        assert comparison["macro_f1"] == paired["macro_f1"]


@pytest.mark.parametrize("synthetic", [True, False])
def test_synthetic_scores_are_announced_first_and_not_compared_to_the_paper(synthetic, capsys):
    rng = np.random.default_rng(1)
    y = np.tile(np.arange(5), 48)
    X = rng.normal(size=(len(y), 6)) + y[:, None] * 0.3
    groups = (np.repeat([f"s{i}" for i in range(6)], 40), np.tile(np.arange(40), 6))
    results = compare_probes(["logistic"], X, y, X, y, train_groups=groups, test_groups=groups)
    rb.print_results(results, "données", "poids", synthetic)
    lines = capsys.readouterr().out.splitlines()
    assert (lines[1] == rb.NOT_INTERPRETABLE) == synthetic
    assert any("article SleepFM 2024" in line for line in lines) != synthetic
