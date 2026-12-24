"""Montre et oxymètre MESA : alignement, ODI au sommeil, validation croisée et lecture, sur des données synthétiques."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_mesa_watch_oximeter as ev  # noqa: E402


def write_watch(path: Path, rows: list[tuple[int, str, str]]) -> None:
    lines = ["mesaid,line,linetime,offwrist,activity,wake,interval"]
    lines += [f"1,{line},00:00:00,{off},0,{wake},REST-S" for line, off, wake in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_a_second_maps_to_its_30_s_epoch_and_unworn_or_unscored_epochs_are_dropped(tmp_path):
    path = tmp_path / "w.csv"
    # Lignes 10 à 13 : portée et éveil, retirée, portée sans état, portée et sommeil.
    write_watch(path, [(10, "0", "1"), (11, "1", "0"), (12, "0", ""), (13, "0", "0")])
    worn, sleep = ev.watch_seconds(path, start_line=11, seconds=100)
    assert not worn[:60].any()  # lignes 11 et 12
    assert worn[60:90].all() and sleep[60:90].all()  # ligne 13
    assert not worn[90:].any()  # ligne 14 absente du fichier


def dip(spo2: np.ndarray, start: int) -> None:
    spo2[start : start + 20] = 90.0


def test_only_desaturations_starting_in_watch_sleep_count_toward_the_sleep_odi():
    spo2 = np.full(4 * 3600, 97.0)
    for start in range(600, 4 * 3600, 600):
        dip(spo2, start)  # 23 désaturations
    worn = np.ones(spo2.size, bool)
    sleep = np.zeros(spo2.size, bool)
    sleep[: 2 * 3600] = True  # 11 désaturations commencent dans les deux premières heures
    values = ev.night_values(spo2, worn, sleep)
    assert np.isclose(values["odi_enreg"], 23 / 4)
    assert np.isclose(values["odi_sommeil"], 11 / 2)
    assert np.isclose(values["part_sommeil"], 0.5)


def test_seconds_without_the_watch_are_left_out_of_both_denominators():
    spo2 = np.full(4 * 3600, 97.0)
    worn = np.ones(spo2.size, bool)
    worn[:3600] = False
    values = ev.night_values(spo2, worn, worn.copy())
    assert values["odi_enreg"] == 0 and np.isclose(values["sommeil_montre_min"], 180)


def test_folds_are_balanced_and_fixed_by_the_seed():
    fold = ev.folds(499)
    assert np.bincount(fold).tolist() == [100, 100, 100, 100, 99]
    assert (fold == ev.folds(499)).all()


def test_a_night_is_estimated_by_a_model_that_never_saw_its_own_ahi():
    rng = np.random.default_rng(0)
    n = 50
    table = {
        "ahi_a0h3": rng.uniform(0, 60, n),
        "odi_enreg": rng.uniform(0, 40, n),
        "odi_sommeil": rng.uniform(0, 50, n),
        "part_sommeil": rng.uniform(0.5, 1, n),
    }
    fold = ev.folds(n)
    first = ev.cross_fitted(table, "M", fold)
    changed = dict(table, ahi_a0h3=table["ahi_a0h3"].copy())
    changed["ahi_a0h3"][0] = 500.0
    second = ev.cross_fitted(changed, "M", fold)
    assert first[0] == second[0]
    assert not np.allclose(first[fold != fold[0]], second[fold != fold[0]])


def test_c_and_m_differ_only_by_the_watch_columns():
    table = {
        "odi_enreg": np.array([1.0, 9.0]),
        "odi_sommeil": np.array([2.0, 12.0]),
        "part_sommeil": np.array([0.8, 0.7]),
    }
    assert ev.features(table, "C").shape == (2, 2)
    assert (ev.features(table, "M")[:, :2] == ev.features(table, "C")).all()


def test_identical_estimates_give_a_zero_gap_and_the_reading_follows_the_interval():
    ahi = np.array([1.0, 7, 20, 40] * 10)
    gap = ev.kappa_gap_ci(ahi, ahi * 1.1, ahi * 1.1)
    assert gap["gap"] == 0 and gap["ci95"] == [0.0, 0.0]
    assert ev.reading([0.01, 0.05]).startswith("La montre améliore")
    assert ev.reading([-0.02, 0.05]) == "Aucun gain démontré de la montre"
    assert ev.reading([-0.05, -0.01]) == "La montre dégrade l'estimation"
