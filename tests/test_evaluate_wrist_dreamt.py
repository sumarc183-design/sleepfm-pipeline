import numpy as np

from scripts import evaluate_wrist_dreamt as ev

HEADER = (
    "TIMESTAMP,BVP,ACC_X,ACC_Y,ACC_Z,TEMP,EDA,HR,IBI,Sleep_Stage,"
    "Obstructive_Apnea,Central_Apnea,Hypopnea,Multiple_Events"
)


def fake_night(path, seconds=3, stages=("W", "N2", "R")):
    lines = [HEADER]
    for s in range(seconds):
        for k in range(64):
            x = s * 32 + k // 2  # 32 Hz doublé à 64 Hz
            lines.append(f"{(s * 64 + k) / 64},0,{x},1,64,0,0,0,,{stages[s]},,,,")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_read_night_halves_rate_and_keeps_one_stage_per_second(tmp_path):
    path = tmp_path / "S001_whole_df.csv"
    fake_night(path)
    acc, stages = ev.read_night(path, with_acc=True)
    assert acc.shape == (96, 3)
    np.testing.assert_array_equal(acc[:3, 0], [0, 1, 2])
    assert list(stages) == ["W", "N2", "R"]
    assert ev.read_night(path, with_acc=False)[0] is None


def test_two_folds_are_stratified_and_reproducible():
    truth = np.array([True] * 41 + [False] * 41)
    fold = ev.two_folds(truth)
    assert abs(int(fold[truth].sum()) - 20.5) <= 0.5
    assert abs(int(fold[~truth].sum()) - 20.5) <= 0.5
    np.testing.assert_array_equal(fold, ev.two_folds(truth))


def test_cross_fitting_never_uses_a_night_to_set_its_own_threshold():
    truth = np.array([True, True, False, False, True, False])
    fold = np.array([0, 0, 0, 1, 1, 1])
    score = np.array([9.0, 8.0, 1.0, 2.0, 7.0, 3.0])
    predicted, thresholds = ev.cross_fitted(score, truth, fold)
    assert thresholds == [7.0, 8.0]  # pli 0 lu avec le seuil du pli 1, et inversement
    np.testing.assert_array_equal(predicted, [True, True, False, False, False, False])
