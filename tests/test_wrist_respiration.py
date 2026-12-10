"""Indice respiratoire du poignet (scénario C) : signaux synthétiques seulement, aucune donnée DREAMT."""

import numpy as np
import pytest

from src.data import wrist_respiration as wr

RATE = wr.RATE


def breathing(seconds, amplitude_g=0.01, breaths_per_min=15, drops=(), drop_factor=0.3, seed=0):
    """Trois axes bruts (1/64 g) : gravité sur Z, respiration sur X, chutes d'amplitude aux secondes données."""
    t = np.arange(seconds * RATE) / RATE
    envelope = np.full(len(t), amplitude_g)
    for start, length in drops:
        envelope[start * RATE : (start + length) * RATE] *= drop_factor
    rng = np.random.default_rng(seed)
    x = envelope * np.sin(2 * np.pi * breaths_per_min / 60 * t) + rng.normal(0, 1e-4, len(t))
    acc = np.column_stack([x, np.zeros_like(t), np.ones_like(t)])
    return acc / wr.UNIT_G


def test_steady_breathing_gives_no_drop():
    amplitude, valid = wr.respiratory_amplitude(breathing(1800))
    assert valid.mean() > 0.99
    assert wr.drop_index(amplitude) == 0


def test_drops_of_twenty_seconds_are_counted():
    drops = [(300 + 240 * k, 20) for k in range(5)]
    amplitude, _ = wr.respiratory_amplitude(breathing(1800, drops=drops))
    events = wr.amplitude_drops(amplitude)
    assert len(events) == 5
    assert wr.drop_index(amplitude) == pytest.approx(5 / (1800 / 3600), rel=0.02)


def test_short_or_shallow_drops_are_ignored():
    short = wr.respiratory_amplitude(breathing(1800, drops=[(600, 5)]))[0]
    shallow = wr.respiratory_amplitude(breathing(1800, drops=[(600, 30)], drop_factor=0.85))[0]
    assert len(wr.amplitude_drops(short)) == 0
    assert len(wr.amplitude_drops(shallow)) == 0


def test_movement_is_excluded_and_cuts_events():
    acc = breathing(1800, drops=[(600, 30)])
    acc[610 * RATE : 615 * RATE, 2] += 0.5 / wr.UNIT_G * np.sin(np.arange(5 * RATE))  # secousse de 0,5 g sur Z
    amplitude, valid = wr.respiratory_amplitude(acc)
    assert not valid[605:620].any()
    assert len(wr.amplitude_drops(amplitude)) == 0  # la chute est coupée en morceaux de moins de 10 s


def test_wrist_rotation_counts_as_movement():
    """Une rotation déplace la gravité d'un axe à l'autre sans changer la norme."""
    acc = breathing(1800)
    angle = np.linspace(0, np.pi / 2, 5 * RATE)
    acc[900 * RATE : 905 * RATE, 1] = np.sin(angle) / wr.UNIT_G
    acc[900 * RATE : 905 * RATE, 2] = np.cos(angle) / wr.UNIT_G
    acc[905 * RATE :, 1], acc[905 * RATE :, 2] = 1 / wr.UNIT_G, 0
    _, valid = wr.respiratory_amplitude(acc)
    assert not valid[898:907].any()


def test_missing_samples_invalidate_their_window():
    acc = breathing(1800)
    acc[900 * RATE : 902 * RATE] = np.nan
    amplitude, valid = wr.respiratory_amplitude(acc)
    assert not valid[896:906].any() and valid[:880].all()
    assert np.isnan(amplitude[900])


def test_index_per_hour_of_sleep_uses_sleep_mask():
    drops = [(300 + 240 * k, 20) for k in range(5)]  # chutes à 300, 540, 780, 1020, 1260 s
    amplitude, _ = wr.respiratory_amplitude(breathing(1800, drops=drops))
    stages = ["W"] * 30 + ["N2"] * 30  # éveil les 900 premières secondes
    asleep = wr.asleep_per_second(stages, len(amplitude))
    assert wr.drop_index(amplitude, asleep) == pytest.approx(2 / (900 / 3600), rel=0.02)


def test_wrong_shape_is_refused():
    with pytest.raises(ValueError):
        wr.respiratory_amplitude(np.zeros((100, 2)))


def test_dreamt_64hz_is_brought_back_to_32hz():
    acc32 = np.arange(30, dtype=float).reshape(10, 3)
    acc64 = np.repeat(acc32, 2, axis=0)
    np.testing.assert_array_equal(wr.from_dreamt_64hz(acc64), acc32)
    acc64[3, 0] += 1
    with pytest.raises(ValueError):
        wr.from_dreamt_64hz(acc64)
