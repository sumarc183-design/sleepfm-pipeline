"""Export des signaux EEG, EOG et EMG pour les outils comparés (YASA, SLEEPYLAND), sans aucune annotation.

Chaque outil lit les mêmes EDF neutres et prédit à l'aveugle ; les stades ne sont lus qu'à la comparaison.

    python scripts/export_tool_signals.py --cohort physionet2018 --source data/raw/physionet2018/training \
        --subjects configs/split_physionet2018.json --group test --out data/outils/physionet2018
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.extract_physionet2018 import import_signal_names
from src.data.neutral_edf import write_neutral_edf
from src.data.nsrr_channels import VOLTAGE_TO_UV
from src.data.nsrr_signals import read_edf

EPOCH_S = 30
# Voie source -> voie neutre. Toutes les EEG disponibles, comme le font les auteurs de SLEEPYLAND.
PHYSIONET = {name: name for name in ("F3-M2", "F4-M1", "C3-M2", "C4-M1", "O1-M2", "O2-M1", "E1-M2")}
PHYSIONET["Chin1-Chin2"] = "Chin"
PSG_AUDIO = {
    "EEG C3-A2": "C3-M2",
    "EEG C4-A1": "C4-M1",
    "EOG LOC-A2": "E1-M2",
    "EOG ROC-A2": "E2-M2",
    "EMG Chin": "Chin",
}


def whole_epochs(signals: dict[str, np.ndarray], rate: int) -> dict[str, np.ndarray]:
    """Grille de 30 s depuis le début de l'enregistrement ; dernière époque incomplète retirée."""
    samples = EPOCH_S * rate
    length = min(x.size for x in signals.values()) // samples * samples
    if length == 0:
        raise ValueError("Enregistrement de moins de 30 s")
    return {name: x[:length] for name, x in signals.items()}


def physionet_signals(source: Path, subject: str) -> tuple[dict[str, np.ndarray], int]:
    from scipy.io import loadmat

    names, rate, _ = import_signal_names(str(source / subject / f"{subject}.hea"))
    values = loadmat(source / subject / f"{subject}.mat")["val"]
    return whole_epochs({out: values[names.index(name)] for name, out in PHYSIONET.items()}, rate), rate


def psg_audio_signals(source: Path, subject: str) -> tuple[dict[str, np.ndarray], int]:
    path = source / f"{subject}.edf"
    names = read_edf(path, wanted=[])["names"]
    missing = [name for name in PSG_AUDIO if names.count(name) != 1]
    if missing:
        raise ValueError(f"Voies absentes ou en double : {missing}")
    index = {name: names.index(name) for name in PSG_AUDIO}
    edf = read_edf(path, wanted=sorted(index.values()))
    rates = {float(edf["sample_rates"][i]) for i in index.values()}
    if len(rates) != 1 or not rates.copy().pop().is_integer():
        raise ValueError(f"Fréquences non prévues : {sorted(rates)}")
    rate = int(rates.pop())
    signals = {}
    for name, i in index.items():
        unit = edf["units"][i].strip().lower()
        if unit not in VOLTAGE_TO_UV:
            raise ValueError(f"{name} : unité de tension attendue, reçu {unit!r}")
        signals[PSG_AUDIO[name]] = VOLTAGE_TO_UV[unit] * edf["signals"][i]
    return whole_epochs(signals, rate), rate


READERS = {"physionet2018": physionet_signals, "psgaudio": psg_audio_signals}


def export(cohort: str, source: Path, subjects: list[str], out: Path) -> dict:
    """Écrit un EDF par nuit et `nuits.json` (nombre d'époques). Une nuit refusée est consignée avec son motif."""
    folder = out / "edf"
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "nuits.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    nights, refused = manifest.get("nuits", {}), {}
    for subject in subjects:
        target = folder / f"{subject}.edf"
        if subject in nights and target.exists():
            continue
        try:
            signals, rate = READERS[cohort](source, subject)
            write_neutral_edf(target, signals, rate)
        except (OSError, ValueError, KeyError) as error:
            refused[subject] = f"{type(error).__name__} : {error}"
            continue
        n_epochs = next(iter(signals.values())).size // (EPOCH_S * rate)
        nights[subject] = {"epoques": n_epochs, "frequence": rate, "voies": list(signals)}
    manifest = {"cohorte": cohort, "nuits": nights, "refus": refused}
    manifest_path.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cohort", choices=sorted(READERS), required=True)
    parser.add_argument("--source", type=Path, required=True, help="Dossier des enregistrements d'origine")
    parser.add_argument("--subjects", type=Path, required=True, help="JSON : liste, ou dictionnaire de listes")
    parser.add_argument("--group", help="Clé de la liste si le JSON est un dictionnaire")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    subjects = json.loads(args.subjects.read_text(encoding="utf-8"))
    if isinstance(subjects, dict):
        if args.group not in subjects:
            parser.error(f"--group parmi {sorted(subjects)}")
        subjects = subjects[args.group]
    manifest = export(args.cohort, args.source, subjects, args.out)
    print(f"{len(manifest['nuits'])} nuits exportées, {len(manifest['refus'])} refusées")
    for subject, reason in manifest["refus"].items():
        print(f"  {subject} : {reason}")
    if manifest["refus"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
