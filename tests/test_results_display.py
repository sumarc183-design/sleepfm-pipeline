"""Affichage des écarts entre sondes : pas de verdict statistique avec trop peu de nuits de test."""

import numpy as np
import pytest

import run_baseline as rb
from src.models.linear_probe import compare_probes


@pytest.mark.parametrize(
    ("ci95", "nights", "expected"),
    [
        ([0.067, 0.067], 1, "trop peu de nuits pour conclure"),
        ([0.01, 0.05], 9, "trop peu de nuits pour conclure"),
        ([0.01, 0.05], 10, "significatif"),
        ([-0.05, -0.01], 10, "significatif"),
        ([-0.01, 0.05], 100, "non significatif"),
    ],
)
def test_verdict_needs_enough_nights(ci95, nights, expected):
    assert rb.difference_verdict(ci95, nights) == expected


@pytest.mark.parametrize("nights", [1, 12])
def test_printed_reading_depends_on_the_number_of_test_nights(nights, capsys):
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
