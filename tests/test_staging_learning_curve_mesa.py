"""Courbe d'apprentissage MESA : fonctions pures, sans donnée NSRR."""

import pytest

from scripts import staging_learning_curve_mesa as lc


def train() -> list[str]:
    return [f"mesa-sleep-{i:04d}" for i in range(1556)]


def test_draws_are_reproducible_subsets_without_replacement():
    a = lc.draw_nights(train(), 50, 1)
    assert a == lc.draw_nights(list(reversed(train())), 50, 1)  # ne dépend pas de l'ordre fourni
    assert len(set(a)) == 50 and set(a) <= set(train())
    assert a != lc.draw_nights(train(), 50, 2)


def test_draw_size_is_checked():
    with pytest.raises(ValueError):
        lc.draw_nights(train(), 0, 1)
    with pytest.raises(ValueError):
        lc.draw_nights(train(), 1557, 1)


def test_sufficient_size_needs_every_draw_within_margin():
    kappas = {50: [0.70, 0.75, 0.76], 100: [0.75, 0.751, 0.76], 200: [0.76, 0.77, 0.765]}
    assert lc.sufficient_size(kappas, 0.766) == 100
    assert lc.sufficient_size({50: [0.6], 800: [0.7]}, 0.766) is None


def test_plan_draws_match_sizes():
    assert set(lc.DRAWS) == set(lc.SIZES)
    assert all(len(lc.DRAWS[s]) == 3 for s in (50, 100, 200, 400)) and lc.DRAWS[800] == (1,)
