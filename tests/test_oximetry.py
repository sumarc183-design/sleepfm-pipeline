import numpy as np
import pytest

from src.data.oximetry import Scenario, degrade, desaturations, lose_segments, odi, slow_error, to_one_hertz


def night(hours=2, drops=(), depth=4, length=20):
    spo2 = np.full(hours * 3600, 96.0)
    for start in drops:
        spo2[start : start + length] -= depth
    return spo2


def test_counts_each_desaturation_once():
    spo2 = night(drops=range(600, 6600, 60))
    assert len(desaturations(spo2)) == 100
    assert odi(spo2) == pytest.approx(50)


@pytest.mark.parametrize(("depth", "length", "expected"), [(3, 10, 1), (2, 60, 0), (3, 9, 0), (10, 600, 1)])
def test_depth_and_duration_limits(depth, length, expected):
    assert len(desaturations(night(drops=[1000], depth=depth, length=length))) == expected


def test_constant_offset_does_not_change_events():
    spo2 = night(drops=range(600, 6600, 90))
    np.testing.assert_array_equal(desaturations(spo2), desaturations(spo2 + 7))


def test_missing_signal_is_not_a_desaturation_and_leaves_the_denominator():
    spo2 = night(drops=[1000])
    spo2[3600:] = np.nan
    assert odi(spo2) == pytest.approx(1)
    assert np.isnan(odi(np.full(100, np.nan)))


def test_no_event_before_one_minute_of_baseline():
    assert len(desaturations(night(drops=[40]))) == 0


def test_to_one_hertz_rejects_artifacts_and_odd_rates():
    out = to_one_hertz([96, 98, 0, 97, 95, 95, 96], 2)
    np.testing.assert_array_equal(out, [97, np.nan, 95])
    np.testing.assert_array_equal(to_one_hertz([100.0008, 95.998], 1), [100, 96])
    with pytest.raises(ValueError):
        to_one_hertz([96], 0.5)


def test_slow_error_has_requested_spread_and_correlation():
    error = slow_error(400_000, 2.0, np.random.default_rng(0))
    assert error.std() == pytest.approx(2.0, rel=0.05)
    assert np.corrcoef(error[:-60], error[60:])[0, 1] == pytest.approx(np.exp(-1), abs=0.05)


def test_losses_are_exact_and_ignore_already_missing_signal():
    spo2 = night()
    spo2[:1000] = np.nan
    out = lose_segments(spo2, 0.32, np.random.default_rng(1))
    assert np.isfinite(out).sum() == 6200 - round(0.32 * 6200)
    assert np.isnan(out[:1000]).all()


def test_degrade_is_reproducible_rounded_and_leaves_the_input():
    spo2 = night()
    scenario = Scenario(offset_sd=2, slow_sd=2.87, lost_fraction=0.32)
    first, second = (degrade(spo2, scenario, np.random.default_rng(42)) for _ in range(2))
    np.testing.assert_array_equal(first, second)
    valid = first[np.isfinite(first)]
    np.testing.assert_array_equal(valid, np.round(valid))
    assert (spo2 == 96).all()


def test_total_error_matches_the_scenario():
    rng = np.random.default_rng(3)
    scenario = Scenario(offset_sd=2, slow_sd=np.sqrt(3.5**2 - 2**2), lost_fraction=0, integer=False)
    errors = np.concatenate([degrade(night(), scenario, rng) - 96 for _ in range(400)])
    assert np.sqrt((errors**2).mean()) == pytest.approx(3.5, rel=0.08)
