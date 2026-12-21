import pytest

from scripts.time_osf_per_night import pick_nights, summary


def test_nights_are_drawn_in_advance_and_reproducible():
    subjects = [f"tr{i:02d}" for i in range(20)]
    assert pick_nights(subjects, 5) == pick_nights(list(reversed(subjects)), 5)
    assert len(set(pick_nights(subjects, 5))) == 5
    with pytest.raises(ValueError):
        pick_nights(subjects, 0)


def test_summary_gives_median_and_range():
    assert summary([1.0, 3.0, 2.0]) == {"median": 2.0, "min": 1.0, "max": 3.0}
