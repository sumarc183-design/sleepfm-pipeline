"""Prépare DCSM (Copenhague, 100 nuits tirées) pour le réglage avant le gel, sans lire aucun stade.

Même sortie que `prepare_hmc.py` : un EDF neutre pour YASA et SLEEPYLAND, et les représentations OSF sur la grille
de 30 s. Les voies de DCSM sont en µV à 256 Hz (unité notée « unit » dans l'EDF, amplitudes vérifiées le 18-12).
Les sangles et le débit restent à zéro, comme pour HMC, pour garder les mêmes entrées d'OSF sur les deux centres.
Les fichiers `hypnogram.ids` ne sont jamais ouverts ici.

Source : archive publique « DCSM Sleep Staging Dataset » de l'université de Copenhague (ERDA, archive
db553715ecbe1f3ac66c1dc569826eef, créée le 15 mars 2021), 255 nuits, publiée avec l'article U-Sleep (Perslev et al.,
npj Digital Medicine 2021). Aucune licence indiquée par l'archive : voir docs/DROITS_DONNEES.md.

    python scripts/prepare_dcsm.py --source data/raw/dcsm
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.prepare_hmc import (  # noqa: E402
    ABSENT_OSF,
    EPOCH_S,
    FILE_KEYS,
    TOOL_CHANNELS,
    check_unverified,
    osf_epochs,
    resume,
    unchanged,
)
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.neutral_edf import write_neutral_edf  # noqa: E402
from src.data.nsrr_signals import read_edf  # noqa: E402
from src.data.osf_physionet2018 import SOURCE_EPOCH_SAMPLES, SOURCE_SAMPLE_RATE  # noqa: E402

# Voie DCSM -> voie neutre (mêmes voies neutres que HMC).
DCSM = {
    "F4-M1": "F4-M1",
    "C4-M1": "C4-M1",
    "O2-M1": "O2-M1",
    "C3-M2": "C3-M2",
    "E1-M2": "E1-M2",
    "E2-M2": "E2-M2",
    "CHIN": "Chin",
    "ECG-II": "ECG",
}


def subject_ids(source: Path) -> list[str]:
    return sorted(
        p.name for p in source.iterdir() if re.fullmatch(r"tp[0-9a-f_]+", p.name) and (p / "psg.edf").exists()
    )


def dcsm_signals(path: Path) -> dict[str, np.ndarray]:
    """Les huit voies à 256 Hz, depuis le début de l'enregistrement, dernière fenêtre incomplète retirée."""
    names = read_edf(path, wanted=[])["names"]
    wrong = [name for name in DCSM if names.count(name) != 1]
    if wrong:
        raise ValueError(f"Voies absentes ou en double : {wrong}")
    index = {name: names.index(name) for name in DCSM}
    edf = read_edf(path, wanted=sorted(index.values()))
    for name, i in index.items():
        if float(edf["sample_rates"][i]) != SOURCE_SAMPLE_RATE:
            raise ValueError(f"{name} : 256 Hz attendus")
    signals = {DCSM[name]: np.asarray(edf["signals"][i], dtype=np.float64) for name, i in index.items()}
    eeg = np.median(np.abs(signals["C3-M2"]))
    if not 1 <= eeg <= 200:  # µV attendus : une échelle en V ou en nV serait hors de cette plage
        raise ValueError(f"C3-M2 : amplitude médiane {eeg:.3g}, µV attendus")
    length = min(x.size for x in signals.values()) // SOURCE_EPOCH_SAMPLES * SOURCE_EPOCH_SAMPLES
    if length == 0:
        raise ValueError("Enregistrement de moins de 30 s")
    return {name: x[:length] for name, x in signals.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=ROOT / "data/raw/dcsm")
    parser.add_argument("--tools", type=Path, default=ROOT / "data/outils/dcsm")
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/dcsm")
    parser.add_argument("--osf-checkpoint", type=Path, default=ROOT / "third_party/osf/osf_backbone.pth")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--limit", type=int, help="Essai sur les premières nuits")
    parser.add_argument(
        "--rebuild-unverified", action="store_true", help="Reconstruire les nuits enregistrées sans empreintes"
    )
    args = parser.parse_args()

    from scripts.embed_osf_physionet2018 import embed_night
    from src.models.osf_vit1d import load_osf_backbone

    subjects = subject_ids(args.source)[: args.limit]
    if not subjects:
        parser.error(f"Aucune nuit dans {args.source}")
    (args.tools / "edf").mkdir(parents=True, exist_ok=True)
    args.embeddings.mkdir(parents=True, exist_ok=True)
    model = load_osf_backbone(args.osf_checkpoint).eval()
    checkpoint_sha = file_sha256(args.osf_checkpoint)
    path = args.tools / "nuits.json"
    nights, refused = resume(path, "dcsm", checkpoint_sha)
    check_unverified(nights, subjects, FILE_KEYS, args.rebuild_unverified)
    for k, subject in enumerate(subjects, 1):
        edf, cache = args.tools / "edf" / f"{subject}.edf", args.embeddings / f"{subject}.npz"
        files = dict(zip(FILE_KEYS, (args.source / subject / "psg.edf", edf, cache), strict=True))
        if subject in nights and unchanged(nights[subject], files):
            continue
        began = time.perf_counter()
        try:
            signals = dcsm_signals(files["source_sha256"])
            write_neutral_edf(edf, {name: signals[name] for name in TOOL_CHANNELS}, SOURCE_SAMPLE_RATE)
            X, flat = embed_night(model, osf_epochs(signals), args.batch_size, "cpu")
        except (OSError, ValueError, KeyError) as error:
            refused[subject] = f"{type(error).__name__} : {error}"
            nights.pop(subject, None)  # succès et refus exclusifs : une ancienne réussite ne reste pas comptée
            write_json_atomic(
                path, {"cohorte": "dcsm", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused}
            )
            continue
        epochs = np.arange(len(X))
        partial = cache.with_suffix(".part.npz")
        np.savez(partial, X_osf=X, epoch_idx=epochs, onset_s=epochs * float(EPOCH_S))
        partial.replace(cache)
        nights[subject] = {
            "epoques": len(X),
            "frequence": SOURCE_SAMPLE_RATE,
            "voies": TOOL_CHANNELS,
            "voies_plates": sorted(set(flat) - ABSENT_OSF),
            **{key: file_sha256(f) for key, f in files.items()},
        }
        refused.pop(subject, None)
        write_json_atomic(path, {"cohorte": "dcsm", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused})
        print(f"{k}/{len(subjects)} {subject} {len(X)} fenêtres {time.perf_counter() - began:.0f}s", flush=True)
    write_json_atomic(path, {"cohorte": "dcsm", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused})
    print(f"{len(nights)} nuits préparées, {len(refused)} refusées : {refused}")
    if refused:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
