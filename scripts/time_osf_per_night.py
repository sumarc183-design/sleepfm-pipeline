"""Temps de calcul d'OSF par nuit sur ce PC, sans carte graphique : préparation puis représentations.

Mesure de coût annoncée dans les plans de comparaison (ajout du 21-12). Les représentations OSF ont été calculées sans
enregistrer leur durée ; ce script les chronomètre à part sur quelques nuits PhysioNet déjà téléchargées, une par une,
sans aucun score. À lancer sur le PC libre : le rapport note les autres programmes Python actifs au départ.

    python scripts/time_osf_per_night.py --nights 10
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from run_baseline import epoch_groups, extract  # noqa: E402
from scripts.embed_osf_physionet2018 import embed_night  # noqa: E402
from src.data.cache_contract import write_json_atomic  # noqa: E402
from src.data.epoch_dataset import PhysioNet2018EpochDataset  # noqa: E402
from src.models.osf_vit1d import load_osf_backbone  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

SOURCE = ROOT / "data/raw/physionet2018/training"
CHECKPOINT = ROOT / "third_party/osf/osf_backbone.pth"
OUT = ROOT / "results/osf_time_per_night.json"


def pick_nights(subjects: list[str], n: int, seed: int = 42) -> list[str]:
    """Nuits tirées d'avance, sans regarder leur contenu."""
    if not 1 <= n <= len(subjects):
        raise ValueError(f"Entre 1 et {len(subjects)} nuits")
    return sorted(np.random.default_rng(seed).choice(sorted(subjects), n, replace=False).tolist())


def summary(values: list[float]) -> dict:
    a = np.asarray(values, float)
    return {"median": round(float(np.median(a)), 1), "min": round(float(a.min()), 1), "max": round(float(a.max()), 1)}


def other_python_processes() -> int:
    """Nombre d'autres programmes Python actifs : une mesure prise sous charge est signalée, pas corrigée."""
    if os.name != "nt":
        return -1
    listing = subprocess.run(["tasklist", "/FI", "IMAGENAME eq python.exe"], capture_output=True).stdout or b""
    return max(listing.count(b"python.exe") - 1, 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nights", type=int, default=10)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Sortie existante : aucune mesure n'est écrasée")
    split = json.loads((ROOT / "configs/split_physionet2018.json").read_text(encoding="utf-8"))
    nights = pick_nights(split["test"], args.nights)
    busy = other_python_processes()
    torch.set_num_threads(args.threads)
    model = load_osf_backbone(CHECKPOINT).eval()
    rows = []
    for subject in nights:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw"
            shutil.copytree(SOURCE / subject, raw / subject)
            began = time.perf_counter()
            extract(raw, Path(tmp) / "processed", args.threads)
            prepared = time.perf_counter()
            dataset = PhysioNet2018EpochDataset(Path(tmp) / "processed")
            subjects, epoch_idx = epoch_groups(dataset)
            order = np.argsort(epoch_idx, kind="stable")
            epochs = np.stack([np.load(dataset.samples[i][0]).astype(np.float32) for i in order])
            embed_night(model, epochs, 256, "cpu")
            done = time.perf_counter()
        rows.append({"preparation_s": prepared - began, "representations_s": done - prepared, "epochs": len(epochs)})
        print(f"{subject} : préparation {prepared - began:.0f} s, représentations {done - prepared:.0f} s", flush=True)
    report = {
        "kind": "osf_time_per_night",
        "reading": "coût de calcul, aucun score",
        "nights": len(rows),
        "threads": args.threads,
        "device": "cpu",
        "machine": {"processor": platform.processor(), "cpus": os.cpu_count(), "system": platform.platform()},
        "other_python_processes_at_start": busy,
        "preparation_s": summary([r["preparation_s"] for r in rows]),
        "representations_s": summary([r["representations_s"] for r in rows]),
        "total_s": summary([r["preparation_s"] + r["representations_s"] for r in rows]),
        "epochs": summary([r["epochs"] for r in rows]),
        "environment": run_environment(ROOT),
    }
    write_json_atomic(args.out, report)
    print(f"OSF par nuit : {report['total_s']['median']} s (médiane)")


if __name__ == "__main__":
    main()
