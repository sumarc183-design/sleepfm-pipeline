"""Répétition PhysioNet : chaque nuit est prédite sans elle, sur le bon nombre de nuits (données fictives)."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import rehearse_tools_physionet2018 as rehearsal


def test_a_night_never_trains_its_own_prediction(monkeypatch):
    subjects = [f"s{i:02d}" for i in range(20)]
    nights = {
        s: {
            "inputs": {"osf": np.full((4, 2), i, dtype=np.float32)},
            "epoch": np.arange(4),
            "onset": 30.0 * np.arange(4),
        }
        for i, s in enumerate(subjects)
    }
    labels = {s: np.array([0, 1, -1, 2]) for s in subjects}
    seen = []

    def spy(method, train, test):
        seen.append((set(train[2][0]), set(test[2][0])))
        return test[0][:, 0].astype(int)

    monkeypatch.setattr(rehearsal.ct, "fit_predict", spy)
    predicted = rehearsal.cross_predictions(nights, labels, subjects, "osf", 10, 1)
    assert len(seen) == 5 and all(len(train) == 10 and not train & test for train, test in seen)
    assert {s: p.tolist() for s, p in predicted.items()} == {s: [i] * 3 for i, s in enumerate(subjects)}
