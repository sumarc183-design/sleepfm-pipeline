import numpy as np

from scripts.simulate_phase_b_sample_size import chances, passes


def test_criterion_needs_both_bounds():
    assert passes(75, 80, 75, 80)
    assert not passes(75, 80, 50, 80)
    assert not passes(50, 80, 75, 80)


def test_chances_follow_signal():
    weak = chances(0.6, 80, 80, np.random.default_rng(0), draws=30)
    strong = chances(0.99, 80, 80, np.random.default_rng(0), draws=30)
    assert max(weak) < 0.2 and min(strong) > 0.9
