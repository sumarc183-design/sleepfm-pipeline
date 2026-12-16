import json

import numpy as np
import pytest
import torch

from scripts import evaluate_wrist_accelerest as script
from src.data import wrist_embeddings as prep
from src.evaluation import best_threshold
from src.models.accelerest_encoder import PATCH, AcceleRestEncoder, load_encoder, rotate


def test_encoder_shape_and_input_checks():
    model = AcceleRestEncoder().eval()
    with torch.no_grad():
        assert model(torch.zeros(1, 3, 2 * PATCH)).shape == (1, 2, 256)
    for shape in ((1, 2, PATCH), (1, 3, PATCH + 1), (1, 3, 257 * PATCH)):
        with pytest.raises(ValueError, match="Entrée attendue"):
            model(torch.zeros(shape))


def test_rotation_keeps_length_and_depends_on_relative_position():
    x = torch.randn(1, 1, 1, 8).repeat(1, 1, 5, 1)
    turned = rotate(x)[0, 0]
    assert torch.allclose(turned.norm(dim=-1), x[0, 0].norm(dim=-1))
    assert torch.allclose(turned[0] @ turned[1], turned[3] @ turned[4], atol=1e-5)


def test_weights_with_another_hash_are_refused(tmp_path):
    (tmp_path / "w.pt").write_bytes(b"autre")
    with pytest.raises(ValueError, match="empreinte"):
        load_encoder(tmp_path / "w.pt")


def orientations(n=200):
    u = np.random.default_rng(0).normal(size=(n, 3))
    return np.repeat(u / np.linalg.norm(u, axis=1, keepdims=True), 900, axis=0)


def test_calibration_recovers_one_g():
    true = orientations()
    raw = (true - [0.04, -0.03, 0.02]) / [1.03, 0.97, 1.01]
    fixed, ok = prep.calibrate(raw)
    assert ok
    assert np.abs(fixed - true).max() < 2e-3


def test_calibration_left_out_when_impossible():
    still = np.tile([0.0, 0.0, 1.02], (900 * 100, 1))  # une seule orientation : gains indéterminés
    for signal in (still, still[: 900 * 2], np.random.default_rng(0).normal(0, 1, (90000, 3))):
        fixed, ok = prep.calibrate(signal)
        assert not ok
        assert fixed is signal


def test_patches_are_whole_and_resampled_to_30_hz():
    raw = np.full((32 * 95, 3), 64.0)
    signal, _ = prep.to_patches(raw)
    assert signal.shape == (3 * PATCH, 3)
    assert np.allclose(signal, 1, atol=1e-3)
    raw[5] = np.nan
    with pytest.raises(ValueError, match="manquante"):
        prep.to_patches(raw)


class FirstSample:
    """Faux encodeur : la première valeur de la tranche et le rang de la tranche dans le contexte."""

    def __call__(self, x):
        value = x[:, 0, ::PATCH]
        return torch.stack([value, torch.arange(value.shape[1]).expand_as(value).float()], dim=-1)


@pytest.mark.parametrize("patches", [3, 256, 300])
def test_every_patch_is_read_at_its_own_place(patches):
    signal = np.zeros((patches * PATCH, 3), np.float32)
    signal[::PATCH, 0] = np.arange(patches)
    out = prep.embed(signal, FirstSample(), batch=2)
    assert np.allclose(out[:, 0], np.arange(patches))


def test_labels_follow_the_clock_drift():
    stages = np.full(30000, "W", dtype="<U2")
    event = np.zeros(30000, bool)
    stages[20000:21000], event[20000:20010] = "N2", True
    asleep, events = prep.patch_labels(stages, event, 1010)
    assert np.flatnonzero(events).tolist() == [int(20005 / prep.CLOCK_FACTOR) // 30]
    assert asleep.sum() in (33, 34)
    assert not asleep[int(30000 / prep.CLOCK_FACTOR) // 30 + 1 :].any()  # après la fin de la PSG


def test_short_marks_are_not_events():
    event = np.zeros(60, bool)
    event[2:6] = True
    assert not prep.patch_labels(np.full(60, "N2"), event, 2)[1].any()


def fake_nights(signal, n=40, seed=0):
    rng = np.random.default_rng(seed)
    truth, nights = np.arange(n) % 2 == 1, []
    for positive in truth:
        event = rng.random(120) < (0.4 if positive else 0.1)
        x = rng.normal(size=(120, 6))
        x[:, 0] += signal * event
        nights.append({"x": x, "event": event, "asleep": rng.random(120) < 0.8, "calibrated": True})
    return nights, truth


def test_detector_finds_a_real_signal_and_nothing_in_noise():
    nights, truth = fake_nights(signal=3)
    fold = script.two_folds(truth)
    found = script.cross_detect(nights, truth, fold)
    assert script.fold_auc(truth, found["score"][:, 0], fold) > 0.95
    assert min(found["patch_auc_by_fold"]) > 0.9
    noise = []
    for seed in range(6):
        nights, truth = fake_nights(signal=0, seed=seed)
        noise.append(script.fold_auc(truth, script.cross_detect(nights, truth, fold)["score"][:, 0], fold))
    assert abs(np.mean(noise) - 0.5) < 0.12


def test_a_night_is_never_scored_by_a_detector_that_learned_it(monkeypatch):
    nights, truth = fake_nights(signal=1, n=20)
    for k, night in enumerate(nights):
        night["id"] = k
    real_fit, real_scores = script.fit, script.scores

    def fit(group):
        model = real_fit(group)
        model.learned = {n["id"] for n in group}
        return model

    def scores(model, night):
        assert night["id"] not in model.learned
        return real_scores(model, night)

    monkeypatch.setattr(script, "fit", fit)
    monkeypatch.setattr(script, "scores", scores)
    script.cross_detect(nights, truth, script.two_folds(truth))


def test_comparison_and_reading():
    truth = np.arange(80) % 2 == 1
    fold = script.two_folds(truth)
    good = truth + np.random.default_rng(0).normal(0, 0.3, 80)
    bad = np.random.default_rng(1).normal(size=80)
    result = script.compare(truth, good, bad, fold)
    assert result["difference"] == pytest.approx(result["auc_accelerest"] - result["auc_simple_rule"])
    assert script.reading(result["difference_ci95"]).startswith("gain")
    assert script.reading(script.compare(truth, bad, good, fold)["difference_ci95"]).startswith("moins bien")
    assert script.reading(script.compare(truth, good, good, fold)["difference_ci95"]) == "aucun gain démontré"


def test_threshold_rule_is_the_published_one():
    assert script.best_threshold is best_threshold


def test_old_representations_are_refused(tmp_path, monkeypatch):
    for name in ("MARKER", "OUT", "PRIVATE"):
        monkeypatch.setattr(script, name, tmp_path / name)
    monkeypatch.setattr(script, "EMBEDDINGS", tmp_path)
    monkeypatch.setattr(script, "uncommitted", lambda _: [])
    manifest = {"weights_sha256": script.WEIGHTS_SHA256, "preparation_sha256": {}, "files": {}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(SystemExit, match="autre code"):
        script.precheck()
    (tmp_path / "MARKER").touch()
    with pytest.raises(SystemExit, match="un seul passage"):
        script.precheck()
