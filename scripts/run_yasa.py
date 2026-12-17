"""Stades et caractéristiques de YASA sur des EDF neutres. Se lance avec l'environnement de YASA, à part.

Entrées recommandées par les auteurs : EEG centrale C4-M1, EOG gauche, EMG du menton. Ni âge ni sexe fournis.

    ../outils-comparaison/yasa-env/Scripts/python.exe scripts/run_yasa.py --data data/outils/physionet2018
"""

import argparse
import json
import time
import warnings
from pathlib import Path

import numpy as np

COLUMNS = {"W": ("W", "WAKE"), "N1": ("N1",), "N2": ("N2",), "N3": ("N3",), "R": ("R", "REM")}


def ordered_probabilities(columns: list[str], values: np.ndarray) -> np.ndarray:
    """Colonnes dans l'ordre W, N1, N2, N3, R, quel que soit leur nom dans la version de YASA."""
    found = [[i for i, c in enumerate(columns) if c in names] for names in COLUMNS.values()]
    if any(len(c) != 1 for c in found) or len(columns) != len(COLUMNS):
        raise ValueError(f"Colonnes inattendues : {list(columns)}")
    return np.asarray(values, dtype=np.float32)[:, [c[0] for c in found]]


def stage_night(path: Path) -> dict:
    import mne
    import yasa

    raw = mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
    staging = yasa.SleepStaging(raw, eeg_name="C4-M1", eog_name="E1-M2", emg_name="Chin")
    features = staging.get_features()
    proba = staging.predict().proba
    return {
        "yasa": ordered_probabilities(list(proba.columns), proba.to_numpy()),
        "features": features.to_numpy(np.float32),
        "feature_names": np.array(features.columns, dtype=str),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="Sortie de export_tool_signals.py")
    args = parser.parse_args()
    nights = json.loads((args.data / "nuits.json").read_text(encoding="utf-8"))["nuits"]
    out = args.data / "yasa"
    out.mkdir(exist_ok=True)
    failures = {}
    for i, (subject, night) in enumerate(nights.items(), 1):
        target = out / f"{subject}.npz"
        if target.exists():
            continue
        start = time.time()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                result = stage_night(args.data / "edf" / f"{subject}.edf")
            for key in ("yasa", "features"):
                if len(result[key]) != night["epoques"]:
                    raise ValueError(f"{len(result[key])} époques au lieu de {night['epoques']}")
        except (OSError, ValueError, AssertionError) as error:
            failures[subject] = f"{type(error).__name__} : {error}"
            continue
        partial = out / f"{subject}.part.npz"
        np.savez(partial, **result, seconds=time.time() - start)
        partial.replace(target)
        print(f"{i}/{len(nights)} {subject} {time.time() - start:.0f}s", flush=True)
    for subject, reason in failures.items():
        print(f"échec {subject} : {reason}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
