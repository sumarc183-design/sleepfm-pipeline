"""Prépare HMC (La Haye, PhysioNet, CC BY 4.0) pour la comparaison aux outils existants, sans lire aucun stade.

Par nuit : un EDF neutre pour YASA et SLEEPYLAND, et les représentations OSF sur la même grille de 30 s.
HMC n'a ni sangles ni débit : ces entrées d'OSF restent à zéro, comme un canal absent dans son code officiel.
Les fichiers `*_sleepscoring` ne sont jamais ouverts ici.

    python scripts/prepare_hmc.py --source data/raw/hmc/recordings --osf-checkpoint third_party/osf/osf_backbone.pth
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.cache_contract import file_sha256, write_json_atomic
from src.data.extract_physionet2018 import ALL_CHANNELS
from src.data.neutral_edf import write_neutral_edf
from src.data.nsrr_signals import read_edf
from src.data.osf_physionet2018 import SOURCE_EPOCH_SAMPLES, SOURCE_SAMPLE_RATE

EPOCH_S = 30
# Voie HMC -> voie neutre.
HMC = {
    "EEG F4-M1": "F4-M1",
    "EEG C4-M1": "C4-M1",
    "EEG O2-M1": "O2-M1",
    "EEG C3-M2": "C3-M2",
    "EOG E1-M2": "E1-M2",
    "EOG E2-M2": "E2-M2",
    "EMG chin": "Chin",
    "ECG": "ECG",
}
TOOL_CHANNELS = [name for name in HMC.values() if name != "ECG"]
# Voie neutre -> position PhysioNet attendue par `night_to_osf` ; les mêmes entrées OSF que sur les autres cohortes.
OSF_INPUTS = {"C3-M2": "C3-M2", "C4-M1": "C4-M1", "E1-M2": "E1-M2", "Chin": "Chin1-Chin2", "ECG": "ECG"}
ABSENT_OSF = {"ABD", "THX", "NP"}


def subject_ids(source: Path) -> list[str]:
    return sorted(p.stem for p in source.glob("SN*.edf") if re.fullmatch(r"SN\d{3}", p.stem))


def hmc_signals(path: Path) -> dict[str, np.ndarray]:
    """Les huit voies en µV à 256 Hz, depuis le début de l'enregistrement, dernière fenêtre incomplète retirée."""
    names = read_edf(path, wanted=[])["names"]
    wrong = [name for name in HMC if names.count(name) != 1]
    if wrong:
        raise ValueError(f"Voies absentes ou en double : {wrong}")
    index = {name: names.index(name) for name in HMC}
    edf = read_edf(path, wanted=sorted(index.values()))
    for name, i in index.items():
        if float(edf["sample_rates"][i]) != SOURCE_SAMPLE_RATE or edf["units"][i].strip().lower() not in ("uv", "µv"):
            raise ValueError(f"{name} : 256 Hz en µV attendus")
    signals = {HMC[name]: np.asarray(edf["signals"][i], dtype=np.float64) for name, i in index.items()}
    length = min(x.size for x in signals.values()) // SOURCE_EPOCH_SAMPLES * SOURCE_EPOCH_SAMPLES
    if length == 0:
        raise ValueError("Enregistrement de moins de 30 s")
    return {name: x[:length] for name, x in signals.items()}


FILE_KEYS = ("source_sha256", "edf_sha256", "cache_sha256")


def osf_epochs(signals: dict[str, np.ndarray]) -> np.ndarray:
    """(fenêtres, 13, 7680) dans l'ordre `ALL_CHANNELS` ; voies absentes à zéro."""
    n = next(iter(signals.values())).size // SOURCE_EPOCH_SAMPLES
    epochs = np.zeros((n, len(ALL_CHANNELS), SOURCE_EPOCH_SAMPLES), dtype=np.float32)
    for name, target in OSF_INPUTS.items():
        epochs[:, ALL_CHANNELS.index(target)] = signals[name].reshape(n, -1)
    return epochs


def resume(path: Path, cohort: str, checkpoint_sha: str) -> tuple[dict, dict]:
    """Nuits et refus déjà enregistrés ; reprise refusée si la cohorte ou les poids d'OSF ont changé."""
    if not path.exists():
        return {}, {}
    stored = json.loads(path.read_text(encoding="utf-8"))
    if stored.get("cohorte") != cohort or stored.get("osf_sha256") != checkpoint_sha:
        raise SystemExit(
            f"Reprise refusée : {path} décrit d'autres poids ou une autre cohorte ; repartir d'un dossier vide"
        )
    return stored["nuits"], dict(stored.get("refus", {}))


def unchanged(entry: dict, files: dict[str, Path]) -> bool:
    """Nuit déjà faite sautée seulement si chaque fichier (source, EDF neutre, cache) a l'empreinte enregistrée.

    Une entrée sans empreinte ne prouve rien : elle n'est jamais tenue pour inchangée (voir `unverified`).
    """
    return all(path.exists() and entry.get(key) == file_sha256(path) for key, path in files.items())


def unverified(nights: dict, subjects: list[str], keys) -> list[str]:
    """Nuits enregistrées sans toutes leurs empreintes (anciens runs) : caches « non vérifiés »."""
    return [s for s in subjects if s in nights and any(key not in nights[s] for key in keys)]


def check_unverified(nights: dict, subjects: list[str], keys, rebuild: bool) -> None:
    """Refuse la reprise sur des caches non vérifiés, sauf reconstruction demandée explicitement."""
    missing = unverified(nights, subjects, keys)
    if missing and not rebuild:
        raise SystemExit(
            f"Reprise refusée : {len(missing)} nuits sans empreinte de la source, de l'EDF neutre ou du cache "
            "(caches non vérifiés). Les comparer à un manifeste de référence, ou les reconstruire avec "
            "--rebuild-unverified si c'est autorisé : une empreinte calculée aujourd'hui ne décrit que l'état actuel."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=ROOT / "data/raw/hmc/recordings")
    parser.add_argument("--tools", type=Path, default=ROOT / "data/outils/hmc")
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/hmc")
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
    nights, refused = resume(path, "hmc", checkpoint_sha)
    check_unverified(nights, subjects, FILE_KEYS, args.rebuild_unverified)
    for k, subject in enumerate(subjects, 1):
        edf, cache = args.tools / "edf" / f"{subject}.edf", args.embeddings / f"{subject}.npz"
        files = dict(zip(FILE_KEYS, (args.source / f"{subject}.edf", edf, cache), strict=True))
        if subject in nights and unchanged(nights[subject], files):
            continue
        began = time.perf_counter()
        try:
            signals = hmc_signals(files["source_sha256"])
            write_neutral_edf(edf, {name: signals[name] for name in TOOL_CHANNELS}, SOURCE_SAMPLE_RATE)
            X, flat = embed_night(model, osf_epochs(signals), args.batch_size, "cpu")
        except (OSError, ValueError, KeyError) as error:
            refused[subject] = f"{type(error).__name__} : {error}"
            nights.pop(subject, None)  # succès et refus exclusifs : une ancienne réussite ne reste pas comptée
            write_json_atomic(path, {"cohorte": "hmc", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused})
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
        write_json_atomic(path, {"cohorte": "hmc", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused})
        print(f"{k}/{len(subjects)} {subject} {len(X)} fenêtres {time.perf_counter() - began:.0f}s", flush=True)
    write_json_atomic(path, {"cohorte": "hmc", "osf_sha256": checkpoint_sha, "nuits": nights, "refus": refused})
    print(f"{len(nights)} nuits préparées, {len(refused)} refusées : {refused}")
    if refused:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
