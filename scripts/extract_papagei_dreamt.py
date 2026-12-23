"""Pouls optique DREAMT → représentations PaPaGei-S par tranche de 30 s, sans lire l'IAH.

Plan du 23 décembre 2026 (`docs/plans/Plan pouls optique PaPaGei DREAMT 23-12.md`). À lancer dans l'environnement
à part `../outils-comparaison/papagei-env`, avec le code officiel de PaPaGei, utilisé tel quel et jamais copié ici :
prétraitement publié (filtre 0,5-12 Hz de pyPPG), segments de 10 s, 125 Hz, z-score par segment, encodeur figé.
Une tranche de 30 s reçoit la moyenne de ses trois segments ; un segment incomplet écarte la tranche.

    ../outils-comparaison/papagei-env/Scripts/python.exe scripts/extract_papagei_dreamt.py
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.wrist_embeddings import CLOCK_FACTOR, PATCH_S, patch_labels  # noqa: E402

RATE = 64  # Hz, colonne BVP de DREAMT
TARGET = 125  # Hz, entrée de PaPaGei
SEGMENT_S = 10
SEGMENTS_PER_PATCH = PATCH_S // SEGMENT_S
EVENTS = ("Obstructive_Apnea", "Central_Apnea", "Hypopnea", "Multiple_Events")
STAGE_CLASS = {"W": 0, "N1": 1, "N2": 1, "N3": 2, "R": 3}  # veille, léger, profond, paradoxal
WEIGHTS = ROOT / "models/papagei/papagei_s.pt"
WEIGHTS_SHA256 = "79d68671e51bdc951fee853e5a8241099e38148ff26ed888b843849332e0b988"
EMBEDDINGS = ROOT / "embeddings/dreamt_papagei"
CODE_DIR = ROOT.parent / "outils-comparaison/papagei-code"
MODEL_CONFIG = {"base_filters": 32, "kernel_size": 3, "stride": 2, "groups": 1, "n_block": 18, "n_classes": 512}
N_EXPERTS = 3
BATCH = 256


def read_night(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(pouls optique à 64 Hz, NaN si vide ; stade par seconde ; seconde avec au moins un événement annoté)."""
    bvp, stages, marks = [], [], []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        column, stage = header.index("BVP"), header.index("Sleep_Stage")
        events = [header.index(c) for c in EVENTS]
        for row in reader:
            bvp.append(float(row[column]) if row[column] else np.nan)
            stages.append(row[stage])
            marks.append(any(row[k] for k in events))
    seconds = len(stages) // RATE
    per_second = np.asarray(marks[: seconds * RATE]).reshape(seconds, RATE).mean(axis=1) >= 0.5
    return np.asarray(bvp[: seconds * RATE], float), np.asarray(stages[: seconds * RATE : RATE]), per_second


def patch_stages(stages: np.ndarray, patches: int) -> np.ndarray:
    """Classe de stade de chaque tranche (0 à 3), -1 sans majorité stricte ; même horloge que les événements."""
    second = np.floor((np.arange(patches * PATCH_S) + 0.5) * CLOCK_FACTOR).astype(int)
    inside = second < len(stages)
    second = np.minimum(second, len(stages) - 1)
    classes = np.array([STAGE_CLASS.get(s, -1) for s in stages])[second]
    classes = np.where(inside, classes, -1).reshape(patches, PATCH_S)
    out = np.full(patches, -1, np.int8)
    for i, row in enumerate(classes):
        values, counts = np.unique(row[row >= 0], return_counts=True)
        if len(values) and counts.max() * 2 > PATCH_S:
            out[i] = values[np.argmax(counts)]
    return out


def segments(bvp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(segments filtrés de 10 s, segment complet) : filtre de PaPaGei sur chaque bloc sans trou, puis découpe."""
    from preprocessing.ppg import preprocess_one_ppg_signal

    length = SEGMENT_S * RATE
    count = len(bvp) // length
    filtered = np.full(count * length, np.nan)
    valid = np.isfinite(bvp[: count * length])
    edges = np.flatnonzero(np.diff(np.concatenate([[0], valid.astype(int), [0]])))
    for start, end in zip(edges[::2], edges[1::2], strict=True):
        if end - start >= length:
            filtered[start:end] = preprocess_one_ppg_signal(waveform=bvp[start:end], frequency=RATE)[0]
    blocks = filtered.reshape(count, length)
    return blocks, np.isfinite(blocks).all(axis=1)


def load_model():
    """PaPaGei-S figé ; même retrait du préfixe `module.` que `load_model_without_module_prefix`, sur ce PC sans GPU."""
    import torch
    from models.resnet import ResNet1DMoE

    if file_sha256(WEIGHTS) != WEIGHTS_SHA256:
        raise SystemExit("Poids de PaPaGei-S inattendus")
    model = ResNet1DMoE(in_channels=1, n_experts=N_EXPERTS, **MODEL_CONFIG)
    state = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict({k.removeprefix("module."): v for k, v in state.items()})
    return model.eval()


def embed(blocks: np.ndarray, valid: np.ndarray, model) -> np.ndarray:
    """Représentation de 512 valeurs par segment complet (NaN sinon), au rééchantillonnage et z-score de PaPaGei."""
    import torch
    from linearprobing.utils import resample_batch_signal
    from torch_ecg._preprocessors import Normalize

    norm = Normalize(method="z-score")
    out = np.full((len(blocks), MODEL_CONFIG["n_classes"]), np.nan, np.float32)
    rows = np.flatnonzero(valid)
    for start in range(0, len(rows), BATCH):
        index = rows[start : start + BATCH]
        x = resample_batch_signal(blocks[index], fs_original=RATE, fs_target=TARGET, axis=-1)
        x = np.vstack([norm.apply(s, TARGET)[0] for s in x])
        with torch.no_grad():
            out[index] = model(torch.tensor(x, dtype=torch.float32).unsqueeze(1))[0].numpy()
    return out


def to_patches(per_segment: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(moyenne des trois segments de chaque tranche de 30 s, tranche complète)."""
    patches = len(per_segment) // SEGMENTS_PER_PATCH
    grouped = per_segment[: patches * SEGMENTS_PER_PATCH].reshape(patches, SEGMENTS_PER_PATCH, -1)
    complete = np.isfinite(grouped).all(axis=(1, 2))
    x = np.where(complete[:, None], np.nan_to_num(grouped).mean(axis=1), 0.0).astype(np.float32)
    return x, complete


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/dreamt")
    parser.add_argument("--papagei-code", type=Path, default=CODE_DIR)
    args = parser.parse_args()
    sys.path.insert(0, str(args.papagei_code))
    import torch

    torch.set_num_threads(4)
    model = load_model()
    EMBEDDINGS.mkdir(parents=True, exist_ok=True)
    for path in sorted((args.data / "data_64Hz").glob("*_whole_df.csv")):
        target = EMBEDDINGS / f"{path.name.split('_')[0]}.npz"
        if target.exists():
            continue
        began = time.perf_counter()
        bvp, stages, event = read_night(path)
        blocks, valid = segments(bvp)
        x, complete = to_patches(embed(blocks, valid, model))
        asleep, events = patch_labels(stages, event, len(x))
        seconds = time.perf_counter() - began
        partial = target.with_suffix(".partiel.npz")
        np.savez(
            partial,
            x=x,
            valid=complete,
            asleep=asleep,
            event=events,
            stage=patch_stages(stages, len(x)),
            seconds=seconds,
        )
        partial.replace(target)
        print(target.stem, f"{len(x)} tranches, {complete.mean():.0%} complètes, {seconds:.0f} s", flush=True)
    files = sorted(p for p in EMBEDDINGS.glob("*.npz") if ".partiel" not in p.name)
    manifest = {
        "weights_sha256": WEIGHTS_SHA256,
        "script_sha256": file_sha256(Path(__file__)),
        "papagei_code_commit": subprocess.run(
            ["git", "-C", str(args.papagei_code), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip(),
        "files": {p.stem: file_sha256(p) for p in files},
    }
    write_json_atomic(EMBEDDINGS / "manifest.json", manifest)
    print(len(files), "nuits prêtes")


if __name__ == "__main__":
    main()
