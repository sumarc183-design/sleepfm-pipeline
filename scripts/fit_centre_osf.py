"""Sonde ridge locale, uniquement sur le train OSF PhysioNet figé."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
if not __package__:  # lancé comme fichier (python scripts/…) ; installé, le paquet suffit
    sys.path.insert(0, str(ROOT))

from src.data.osf_physionet2018 import preparation_contract

SPLIT = "d4b33aa2aacd556b2f248883a41fe9d9d065e6a8a458d005e5d642dd9554ef72"
BACKBONE = "c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857"
PROBE = ROOT / "prive/centre_osf_v1/ridge.npz"


def training_data():
    raw = (ROOT / "configs/split_physionet2018.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SPLIT:
        raise ValueError("Découpage inattendu")
    subjects = json.loads(raw)["train"]
    cache = ROOT / "embeddings/physionet2018_osf"
    expected = dict(
        preparation_contract(),
        model="OSF",
        embedding="CLS",
        osf_checkpoint_sha256=BACKBONE,
        extraction_preprocessing_version=2,
    )
    if (
        json.loads((cache / "manifest.json").read_bytes()) != expected
        or len(set(subjects)) != 400
        or len(subjects) != 400
    ):
        raise ValueError("Contrat OSF incompatible")
    for subject in subjects:
        with np.load(cache / f"{subject}.npz", allow_pickle=False) as data:
            yield data["X"], data["y"]


def fit(rows):
    # Statistiques cumulées, sans assembler toutes les nuits en mémoire.
    gram = np.zeros((769, 769))
    cross = np.zeros((769, 5))
    for x, y in rows:
        if (
            x.shape != (len(y), 768)
            or y.ndim != 1
            or not len(y)
            or y.dtype.kind not in "iu"
            or not np.isfinite(x).all()
            or not np.isin(y, range(5)).all()
        ):
            raise ValueError("Cache invalide")
        a = np.column_stack((x, np.ones(len(y))))
        gram += a.T @ a
        cross += a.T @ np.eye(5)[y]
    if not (cross[-1] > 0).all():
        raise ValueError("Classe absente")
    # Pénalité en unités standardisées, intercept exclu.
    variance = np.diag(gram)[:-1] / gram[-1, -1] - (gram[-1, :-1] / gram[-1, -1]) ** 2
    gram[np.diag_indices(769)] += np.r_[np.where(variance > 0, variance, 1.0), 0.0]
    weights = np.linalg.solve(gram, cross)
    if not np.isfinite(weights).all():
        raise ValueError("Poids non finis")
    return weights


if __name__ == "__main__":
    if PROBE.exists() or PROBE.with_suffix(".sha256").exists():
        sys.exit("Sonde déjà présente, aucun écrasement.")
    with threadpool_limits(3):
        weights = fit(training_data())
    PROBE.parent.mkdir(parents=True, exist_ok=True)
    with PROBE.open("xb") as stream:
        np.savez(stream, weights=weights, split=SPLIT, backbone=BACKBONE, version=1)
    digest = hashlib.sha256(PROBE.read_bytes()).hexdigest()
    with PROBE.with_suffix(".sha256").open("xb") as file:
        file.write((digest + "\n").encode())
    print("Sonde enregistrée, SHA-256", digest)
