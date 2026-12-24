"""ODI appris contre ODI brut : régression, application et lecture, sur des données synthétiques."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import evaluate_odi_calibration as ev  # noqa: E402


def test_the_fit_recovers_a_known_log_scale_and_the_estimate_is_never_negative():
    odi = np.array([0.0, 2.0, 5.0, 10.0, 30.0, 60.0])
    ahi = np.expm1(0.3 + 1.2 * np.log1p(odi))
    coef = ev.fit(odi, ahi)
    assert np.allclose(coef, [0.3, 1.2])
    assert np.allclose(ev.apply(coef, odi), ahi)
    assert ev.apply([-2.0, 0.5], np.array([0.0]))[0] == 0.0


def test_the_learned_scale_depends_on_the_training_nights_only():
    rng = np.random.default_rng(0)
    odi = rng.uniform(0, 40, 30)
    coef = ev.fit(odi, odi * 1.5)
    test = np.array([3.0, 12.0])
    assert ev.apply(coef, test).tolist() == ev.apply(ev.fit(odi, odi * 1.5), test).tolist()


def test_the_reading_follows_the_interval():
    assert ev.reading([0.01, 0.05]).startswith("L'ODI appris")
    assert ev.reading([-0.01, 0.05]) == "Aucun gain démontré sur l'ODI brut"
    assert ev.reading([-0.05, -0.01]) == "L'échelle apprise sur SHHS-1 ne se transporte pas"


def test_the_primary_comparison_is_mesa_with_the_signal_as_recorded():
    assert ev.PRIMARY_GROUP == "mesa_test" and ev.TRAIN == "shhs1_train" and ev.USED[0] == "A0"
