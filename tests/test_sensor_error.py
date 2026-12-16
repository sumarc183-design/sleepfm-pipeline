"""Erreur d'un capteur porté : les valeurs simulées en phase A doivent être retrouvées."""

import numpy as np
import pytest

from src.data.oximetry import Scenario, degrade
from src.data.sensor_error import (
    best_lag,
    hold_values,
    lost_segments,
    median_with_ci,
    near_desaturation,
    night_error,
    shift,
)

WATCH = Scenario(offset_sd=2.0, slow_sd=2.87, lost_fraction=0.32)  # A2, phase A


def reference_night(seed=0, hours=7):
    """SpO2 stable à 96 %, avec une désaturation de 5 points pendant 30 s toutes les 3 min environ."""
    rng = np.random.default_rng(seed)
    spo2 = np.full(hours * 3600, 96.0)
    for start in range(300, len(spo2) - 60, 180):
        begin = start + rng.integers(0, 60)
        spo2[begin : begin + 30] -= 5
    return spo2


def test_recovers_the_simulated_watch():
    nights = [reference_night(seed) for seed in range(40)]
    rng = np.random.default_rng(42)
    results = [night_error(degrade(night, WATCH, rng), night) for night in nights]
    assert np.median([r["slow_sd"] for r in results]) == pytest.approx(2.87, rel=0.07)
    assert np.median([r["slow_sd_out_of_desaturation"] for r in results]) == pytest.approx(2.87, rel=0.1)
    assert np.std([r["offset"] for r in results]) == pytest.approx(2.0, rel=0.3)
    assert [r["lost_fraction"] for r in results] == pytest.approx([0.32] * 40, abs=0.001)
    assert np.median([r["autocorrelation"][60] for r in results]) == pytest.approx(np.exp(-1), abs=0.06)
    assert np.sqrt(np.mean([r["total_rms"] ** 2 for r in results])) == pytest.approx(3.5, rel=0.1)


def test_fast_noise_is_not_slow_error():
    night = reference_night()
    noisy = night + np.random.default_rng(1).standard_normal(len(night)) * 3
    result = night_error(noisy, night)
    assert result["total_rms"] == pytest.approx(3, rel=0.02)
    assert result["slow_sd"] < 0.5


def test_perfect_and_constant_sensors():
    night = reference_night()
    result = night_error(night + 2, night)
    assert result["offset"] == 2
    assert result["total_rms"] == 2
    assert result["slow_sd"] == 0
    assert result["lost_fraction"] == 0
    assert result["lost_median_s"] is None
    assert result["autocorrelation"][30] is None


@pytest.mark.parametrize("lag", [-25, 0, 40])
def test_finds_the_sensor_delay(lag):
    night = reference_night()
    assert best_lag(shift(night, -lag), night) == lag


def test_delay_at_the_edge_or_flat_signal_is_refused():
    night = reference_night()
    assert best_lag(shift(night, -75), night) is None
    assert best_lag(np.full(len(night), 96.0), night) is None
    assert best_lag(np.full(len(night), np.nan), night) is None


def test_a_sensor_that_smooths_drops_is_wrong_where_it_matters():
    night = reference_night()
    result = night_error(np.full(len(night), 96.0), night)
    assert result["in_desaturation"]["bias"] > 1
    assert result["out_of_desaturation"]["rms"] == 0


def test_missed_long_drops_look_like_slow_error_only_inside_them():
    night = np.full(7 * 3600, 96.0)
    for start in range(300, len(night) - 120, 180):
        night[start : start + 60] -= 5
    result = night_error(np.full(len(night), 96.0), night)
    assert result["slow_sd"] > 2
    assert result["slow_sd_out_of_desaturation"] == 0


def test_values_are_held_ten_seconds_at_most():
    sparse = np.full(40, np.nan)
    sparse[[5, 9]] = 95, 97
    held = hold_values(sparse)
    assert np.isnan(held[:5]).all()
    np.testing.assert_array_equal(held[5:9], 95)
    np.testing.assert_array_equal(held[9:19], 97)
    assert np.isnan(held[19:]).all()


def test_losses_are_counted_only_where_the_reference_is_valid():
    reference, sensor = np.full(100, 96.0), np.full(100, 96.0)
    reference[:20] = np.nan
    sensor[10:30] = np.nan
    sensor[50:55] = np.nan
    np.testing.assert_array_equal(lost_segments(sensor, reference), [10, 5])


def test_desaturations_are_widened():
    night = np.full(1000, 96.0)
    night[500:520] = 90
    assert np.flatnonzero(near_desaturation(night))[[0, -1]].tolist() == [470, 549]


def test_short_or_mismatched_nights():
    night = reference_night()
    short = night.copy()
    short[500:] = np.nan
    assert night_error(short, night) is None
    with pytest.raises(ValueError):
        night_error(night[:-1], night)


def test_median_over_nights():
    result = median_with_ci(np.arange(1, 52))
    assert result["nights"] == 51
    assert result["median"] == 26
    assert result["ci95"][0] < 26 < result["ci95"][1]
    for bad in ([], [1.0, np.nan]):
        with pytest.raises(ValueError):
            median_with_ci(bad)
