import numpy as np

from scripts.fit_mesa_ahi_rule import balanced_accuracy, choose, window_labels


def test_window_labels_follow_physionet_rule():
    onsets = np.array([0.0, 30.0, 60.0, 90.0])
    # 12 s dans la fenêtre 0 ; 5 s dans la fenêtre 1 ; rien dans la 2 ; 10 s pile dans la 3
    events = np.array([[10.0, 22.0, 0], [50.0, 55.0, 3], [95.0, 105.0, 1]])
    assert window_labels(onsets, events).tolist() == [1, -1, 0, 1]


def test_window_labels_merge_overlapping_events():
    # deux événements qui se chevauchent : 8 s de couverture réelle, pas 12 s
    events = np.array([[0.0, 6.0, 0], [2.0, 8.0, 3]])
    assert window_labels(np.array([0.0]), events).tolist() == [-1]


def test_window_labels_without_event():
    assert window_labels(np.array([0.0, 30.0]), np.empty((0, 3))).tolist() == [0, 0]


def test_choose_needs_more_than_002_gain():
    assert choose(0.70, 0.72) == "A"
    assert choose(0.70, 0.7201) == "B"
    assert choose(0.70, 0.65) == "A"


def test_balanced_accuracy():
    result = balanced_accuracy([1, 1, 0, 0], [1, 0, 0, 0])
    assert result == {"sensitivity": 0.5, "specificity": 1.0, "balanced": 0.75}
