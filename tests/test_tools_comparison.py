"""Outils existants : EDF neutre, lancement de SLEEPYLAND et YASA, contrôle d'installation (données synthétiques)."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import export_tool_signals, run_sleepyland, run_yasa
from scripts.check_tools_physionet2018 import check
from src.data.neutral_edf import edf_bytes, write_neutral_edf
from src.data.nsrr_signals import read_edf
from src.data.tool_predictions import SLEEPYLAND_MODELS, night_probabilities, window_index


def test_neutral_edf_roundtrip(tmp_path):
    rng = np.random.default_rng(0)
    signals = {"C4-M1": 40 * rng.standard_normal(2000), "Chin": 3000 * rng.standard_normal(2000)}
    write_neutral_edf(tmp_path / "n.edf", signals, 200)
    edf = read_edf(tmp_path / "n.edf")
    assert edf["names"] == ["C4-M1", "Chin"] and edf["units"] == ["uV", "uV"] and edf["duration_s"] == 10
    for i, x in enumerate(signals.values()):
        step = np.ceil(np.abs(x).max()) / 32767
        assert np.abs(edf["signals"][i] - x).max() <= 0.51 * step


@pytest.mark.parametrize(
    "signals, rate",
    [
        ({"a": np.zeros(250)}, 200),
        ({"a": np.zeros(200), "b": np.zeros(400)}, 200),
        ({"a": np.array([np.nan] * 200)}, 200),
        ({"un libellé bien trop long"[:3] + "x" * 17: np.zeros(200)}, 200),
        ({"a": np.zeros(200)}, 0),
    ],
)
def test_neutral_edf_refuses_invalid_signals(signals, rate):
    with pytest.raises(ValueError):
        edf_bytes(signals, rate)


def psg_audio_like(path, rename=None):
    rng = np.random.default_rng(1)
    names = [*export_tool_signals.PSG_AUDIO, "ECG I"]
    write_neutral_edf(path, {(rename or {}).get(n, n): rng.standard_normal(200 * 70) for n in names}, 200)


def test_export_keeps_whole_epochs_and_no_label(tmp_path):
    psg_audio_like(tmp_path / "s1.edf")
    psg_audio_like(tmp_path / "s2.edf", {"EOG ROC-A2": "autre"})
    manifest = export_tool_signals.export("psgaudio", tmp_path, ["s1", "s2"], tmp_path / "out")
    assert manifest["nuits"] == {
        "s1": {"epoques": 2, "frequence": 200, "voies": list(export_tool_signals.PSG_AUDIO.values())}
    }
    assert "EOG ROC-A2" in manifest["refus"]["s2"]
    edf = read_edf(tmp_path / "out/edf/s1.edf")
    assert edf["names"] == ["C3-M2", "C4-M1", "E1-M2", "E2-M2", "Chin"] and edf["duration_s"] == 60


def test_sleepyland_command_gives_each_model_its_channels():
    channels = ["C4-M1", "E1-M2", "E2-M2", "Chin"]
    assert run_sleepyland.channel_arguments(channels, ("EEG",)) == ["C4-M1==EEG"]
    assert run_sleepyland.channel_arguments(channels, ("EEG", "EOG")) == ["C4-M1==EEG", "E1-M2==EOG", "E2-M2==EOG"]
    with pytest.raises(ValueError):
        run_sleepyland.channel_arguments(["C4-M1", "Chin"], ("EEG",))
    script = run_sleepyland.container_script("s1", channels)
    assert script.count("predict_one") == 9 and "Chin" not in script
    assert tuple(run_sleepyland.MODELS) == SLEEPYLAND_MODELS
    assert "--project_dir ./u-sleep-nsrr-2024_eog" in script


def test_sleepyland_output_is_checked():
    good = np.full((4, 5), 0.2)
    assert run_sleepyland.check_probabilities(good, 4).dtype == np.float32
    for bad, n in ((good, 5), (good * 2, 4), (np.full((4, 5), np.nan), 4)):
        with pytest.raises(ValueError):
            run_sleepyland.check_probabilities(bad, n)


def test_yasa_columns_are_reordered():
    values = np.array([[0.1, 0.2, 0.3, 0.15, 0.25]])
    ordered = run_yasa.ordered_probabilities(["N1", "N2", "N3", "REM", "WAKE"], values)
    assert np.allclose(ordered, [[0.25, 0.1, 0.2, 0.3, 0.15]])
    for columns in (["N1", "N2", "N3", "REM", "?"], ["W", "WAKE", "N2", "N3", "REM"]):
        with pytest.raises(ValueError):
            run_yasa.ordered_probabilities(columns, values)


def test_window_index_tolerates_one_sample_only():
    assert window_index(np.array([29.995, 90.0]), 4).tolist() == [1, 3]
    for onsets, n in (([15.0], 4), ([90.0], 3), ([], 3)):
        with pytest.raises(ValueError):
            window_index(np.array(onsets), n)


def write_outputs(data, subject, y, accuracy_by_model):
    (data / "sleepyland").mkdir(parents=True, exist_ok=True)
    (data / "yasa").mkdir(exist_ok=True)
    perfect = np.eye(5)[y] * 0.9 + 0.02
    flat = np.full((len(y), 5), 0.2)
    models = {m: perfect if accuracy_by_model else flat for m in SLEEPYLAND_MODELS}
    np.savez(data / "sleepyland" / f"{subject}.npz", **models, seconds=1.0)
    np.savez(data / "yasa" / f"{subject}.npz", yasa=flat, features=flat, seconds=1.0)


def test_check_reads_outputs_and_flags_gap(tmp_path):
    y = np.tile(np.arange(5), 4)
    labels = tmp_path / "labels"
    labels.mkdir()
    for subject in ("s1", "s2"):
        write_outputs(tmp_path / "data", subject, y, True)
        np.savez(labels / f"{subject}.npz", y=y, onset_s=30.0 * np.arange(len(y)))
    report = check(tmp_path / "data", labels, ["s1", "s2"])
    assert report["tools"]["sleepyland_ensemble"]["macro_f1_mean"] == 1.0
    assert report["tools"]["yasa"]["kappa_mean"] == 0.0
    assert report["installed_correctly"] is False  # 100 % au lieu de 69,4 % : écart signalé aussi
    json.dumps(report)


def test_ensemble_is_the_plain_mean_of_nine_models(tmp_path):
    y = np.arange(5)
    write_outputs(tmp_path, "s", y, True)
    with np.load(tmp_path / "sleepyland/s.npz") as stored:
        models = {k: stored[k] for k in stored.files}
    models["usleep_eog"] = np.full((5, 5), 0.2)
    np.savez(tmp_path / "sleepyland/s.npz", **models)
    p = night_probabilities(tmp_path, "s")
    assert np.allclose(p["sleepyland_ensemble"], (8 * p["usleep"] + 0.2) / 9)


@pytest.mark.parametrize(
    "bad",
    [
        np.full((2, 4), 2.0),
        np.full((5, 5), 2.0),
        np.full((5, 5), np.nan),
        np.zeros((0, 5)),
        np.tile([1.2, -0.2, 0, 0, 0], (5, 1)),
    ],
)
def test_reader_refuses_matrices_that_are_not_probabilities(tmp_path, bad):
    write_outputs(tmp_path, "s", np.arange(5), True)
    with np.load(tmp_path / "sleepyland/s.npz") as stored:
        models = {k: stored[k] for k in stored.files}
    models["usleep"] = bad
    np.savez(tmp_path / "sleepyland/s.npz", **models)
    with pytest.raises(ValueError, match="usleep"):
        night_probabilities(tmp_path, "s")


@pytest.mark.parametrize("onsets", [[0, 0, 60], [0, 60, 30]])
def test_window_grid_refuses_repeated_or_unordered_epochs(onsets):
    with pytest.raises(ValueError, match="répétées ou non croissantes"):
        window_index(np.array(onsets, float), 3)


@pytest.mark.parametrize("outcome", ["absent", "stopped", "ready"])
def test_sleepyland_refuses_to_start_without_docker(monkeypatch, outcome):
    def fake_run(command, **kwargs):
        if outcome == "absent":
            raise FileNotFoundError("docker")
        return subprocess.CompletedProcess(command, 1 if outcome == "stopped" else 0)

    monkeypatch.setattr(run_sleepyland.subprocess, "run", fake_run)
    blocker = run_sleepyland.docker_blocker()
    assert (blocker is None) == (outcome == "ready")
    if blocker:
        assert "Docker Desktop" in blocker
