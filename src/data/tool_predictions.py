"""Lecture des sorties des outils comparés et mise en face des fenêtres de 30 s du projet."""

from pathlib import Path

import numpy as np

SLEEPYLAND_MODELS = tuple(
    network + suffix for network in ("usleep", "deepresnet", "transformer") for suffix in ("", "_eeg", "_eog")
)
TOOLS = ("usleep", "sleepyland_ensemble", "yasa")


def window_index(onsets: np.ndarray, n_epochs: int, tolerance_s: float = 0.02) -> np.ndarray:
    """Numéro de l'époque de 30 s de chaque fenêtre. PhysioNet commence parfois un échantillon avant la grille."""
    position = np.asarray(onsets, dtype=float) / 30.0
    index = np.rint(position).astype(int)
    if index.size == 0 or np.abs(position - index).max() * 30 > tolerance_s:
        raise ValueError("Fenêtres hors de la grille de 30 s")
    if index.min() < 0 or index.max() >= n_epochs:
        raise ValueError("Fenêtre en dehors de la nuit exportée")
    if (np.diff(index) <= 0).any():  # une époque comptée deux fois, ou des fenêtres dans le désordre
        raise ValueError("Fenêtres répétées ou non croissantes")
    return index


def check_probabilities(name: str, p: np.ndarray, tolerance: float = 1e-3) -> np.ndarray:
    """Matrice (époques, 5) de probabilités : finies, positives, de somme 1 par époque."""
    if p.ndim != 2 or p.shape[1] != 5 or p.shape[0] == 0:
        raise ValueError(f"{name} : forme {p.shape}, (époques, 5) attendue")
    if not np.isfinite(p).all() or p.min() < -tolerance or np.abs(p.sum(axis=1) - 1).max() > tolerance:
        raise ValueError(f"{name} : probabilités invalides (négatives, manquantes ou de somme différente de 1)")
    return p


def night_probabilities(data: Path, subject: str) -> dict[str, np.ndarray]:
    """Probabilités (époques, W N1 N2 N3 REM) de chaque outil. Ensemble : moyenne simple des neuf modèles."""
    with np.load(data / "sleepyland" / f"{subject}.npz") as stored:
        models = {name: check_probabilities(name, stored[name].astype(np.float64)) for name in SLEEPYLAND_MODELS}
    with np.load(data / "yasa" / f"{subject}.npz") as stored:
        yasa = check_probabilities("yasa", stored["yasa"].astype(np.float64))
    result = {
        "usleep": models["usleep"],
        "sleepyland_ensemble": np.mean(list(models.values()), axis=0),
        "yasa": yasa,
    }
    shapes = {p.shape for p in result.values()}
    if len(shapes) != 1 or not all(np.isfinite(p).all() for p in result.values()):
        raise ValueError(f"{subject} : sorties incohérentes {sorted(shapes)}")
    return result
