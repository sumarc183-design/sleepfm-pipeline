"""Variabilité selon les nuits de validation : fonctions pures, sans donnée PhysioNet."""

from scripts import respiratory_partition_variability as rpv
from scripts.respiratory_baseline import partition_subjects


def split() -> dict:
    return {
        "train": [f"tr{i:04d}" for i in range(400)],
        "test": [f"te{i:04d}" for i in range(100)],
    }


def test_seed_42_gives_published_partition():
    assert rpv.partition_with_seed(split(), 42) == partition_subjects(split())


def test_other_seeds_change_only_validation():
    reference = partition_subjects(split())
    for seed in (1, 2, 3, 4):
        parts = rpv.partition_with_seed(split(), seed)
        assert parts["test"] == reference["test"]
        assert len(parts["validation"]) == 40 and len(parts["fit"]) == 360
        assert set(parts["fit"]) | set(parts["validation"]) == set(split()["train"])
        assert parts["validation"] != reference["validation"]


def test_reading_fixed_in_plan():
    assert rpv.reading([[0.02, 0.1]] * 5) == "stable vis-à-vis de la partition"
    assert rpv.reading([[-0.1, -0.01]] * 5) == "stable vis-à-vis de la partition"
    assert rpv.reading([[0.02, 0.1]] * 4 + [[-0.01, 0.08]]) == "sensible à la partition"
    assert rpv.reading([[0.02, 0.1]] * 4 + [[-0.1, -0.02]]) == "sensible à la partition"


def test_summary():
    assert rpv.summary([3.0, 1.0, 2.0]) == {"min": 1.0, "median": 2.0, "max": 3.0}


def published() -> dict:
    metrics = {"average_precision": 0.6, "sensitivity": 0.7, "precision": 0.5}
    return {
        "thresholds": {"sleepfm": 0.69, "osf": 0.76},
        "metrics": {"sleepfm": dict(metrics), "osf": dict(metrics)},
        "primary": {"difference_osf_minus_sleepfm": 0.068},
    }


def test_compare_published_reports_gaps_without_stopping():
    result = published()
    result["difference_osf_minus_sleepfm"] = 0.068
    assert rpv.compare_published(result, published())["identical"] is True
    result["thresholds"]["osf"] += 0.04
    gaps = rpv.compare_published(result, published())
    assert gaps["identical"] is False and abs(gaps["osf"]["threshold"] - 0.04) < 1e-12
