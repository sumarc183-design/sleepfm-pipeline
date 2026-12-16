"""Accéléromètre DREAMT → entrées et représentations AcceleRest par tranche de 30 s.

Préparation décrite par les auteurs : passage en g, 30 Hz, calibration sur la gravité (van Hees et al. 2014).
Les sorties par nuit restent locales : elles viennent de données PhysioNet à accès restreint.
"""

from __future__ import annotations

import numpy as np
import torch
from scipy.signal import resample_poly

from src.data.wrist_respiration import RATE as RAW_RATE
from src.data.wrist_respiration import UNIT_G
from src.models.accelerest_encoder import CONTEXT, PATCH, RATE

PATCH_S = PATCH // RATE
STRIDE = 32  # tranches entre deux contextes : 8 lectures par tranche en milieu de nuit
STILL_S, STILL_G, STILL_MIN = 10, 0.013, 50  # fenêtres immobiles pour la calibration
MAX_OFFSET_G, MAX_GAIN_ERROR = 0.3, 0.3
MIN_EVENT_S = 5  # une tranche compte comme respiratoire à partir de 5 s annotées
CLOCK_FACTOR = 0.9985  # dérive corrigée par les auteurs entre le bracelet et la polysomnographie
SLEEP = ("N1", "N2", "N3", "R")


def calibrate(acc: np.ndarray, max_iter: int = 1000, tol: float = 1e-4) -> tuple[np.ndarray, bool]:
    """(signal, calibré) : gain et décalage par axe qui ramènent la norme à 1 g sur les fenêtres immobiles.

    Moindres carrés pondérés répétés. Trop peu de fenêtres ou solution aberrante : signal rendu tel quel.
    """
    width = STILL_S * RATE
    windows = acc[: len(acc) // width * width].reshape(-1, width, 3)
    still = windows[(windows.std(axis=1) < STILL_G).all(axis=1)].mean(axis=1)
    if len(still) < STILL_MIN:
        return acc, False
    gain, offset = np.ones(3), np.zeros(3)
    best = (np.inf, gain, offset)
    for _ in range(max_iter):
        current = offset + gain * still
        target = current / np.linalg.norm(current, axis=1, keepdims=True)
        distance = np.linalg.norm(current - target, axis=1)
        error = distance.mean()
        previous = best[0]
        if error < best[0]:
            best = (error, gain, offset)
        if error == 0 or previous - error < tol * previous:
            break
        weight = np.maximum(1 - distance / np.quantile(distance, 0.995), 0)
        if not weight.any():  # toutes les fenêtres dans la même orientation
            return acc, False
        mean_x, mean_y = np.average(still, axis=0, weights=weight), np.average(target, axis=0, weights=weight)
        spread = np.average((still - mean_x) ** 2, axis=0, weights=weight)
        if (spread < 1e-8).any():
            return acc, False
        gain = np.average((still - mean_x) * (target - mean_y), axis=0, weights=weight) / spread
        offset = mean_y - gain * mean_x
    _, gain, offset = best
    if (np.abs(offset) > MAX_OFFSET_G).any() or (np.abs(gain - 1) > MAX_GAIN_ERROR).any():
        return acc, False
    return offset + gain * acc, True


def to_patches(acc_32hz: np.ndarray) -> tuple[np.ndarray, bool]:
    """(tranches × 900, 3) en g à 30 Hz, coupé aux tranches entières, et si la calibration a été appliquée."""
    acc = np.asarray(acc_32hz, float) * UNIT_G
    if acc.ndim != 2 or acc.shape[1] != 3 or not np.isfinite(acc).all():
        raise ValueError("Accélération attendue en trois colonnes, sans valeur manquante")
    acc, calibrated = calibrate(resample_poly(acc, RATE, RAW_RATE, axis=0, padtype="line"))
    return acc[: len(acc) // PATCH * PATCH].astype(np.float32), calibrated


def embed(signal: np.ndarray, model, batch: int = 8) -> np.ndarray:
    """Représentation de chaque tranche, moyennée sur les contextes de 128 min qui la contiennent."""
    patches = len(signal) // PATCH
    if not patches:
        raise ValueError("Enregistrement de moins de 30 s")
    length = min(CONTEXT, patches)
    starts = sorted({*range(0, patches - length + 1, STRIDE), patches - length})
    total, count = None, np.zeros(patches)
    for k in range(0, len(starts), batch):
        group = starts[k : k + batch]
        x = np.stack([signal[s * PATCH : (s + length) * PATCH].T for s in group])
        with torch.no_grad():
            out = model(torch.from_numpy(x)).numpy()
        if total is None:
            total = np.zeros((patches, out.shape[-1]))
        for s, values in zip(group, out, strict=True):
            total[s : s + length] += values
            count[s : s + length] += 1
    return (total / count[:, None]).astype(np.float32)


def patch_labels(stages: np.ndarray, event: np.ndarray, patches: int) -> tuple[np.ndarray, np.ndarray]:
    """(tranche endormie, tranche avec événement), à partir d'un stade et d'un événement par seconde de PSG.

    La seconde t du bracelet correspond à la seconde t × 0,9985 de la polysomnographie. Une tranche dort si au
    moins la moitié de ses secondes dorment. Hors de l'enregistrement PSG : ni sommeil, ni événement.
    """
    if len(stages) != len(event):
        raise ValueError("Stades et événements de durées différentes")
    second = np.floor((np.arange(patches * PATCH_S) + 0.5) * CLOCK_FACTOR).astype(int)
    inside = second < len(stages)
    second = np.minimum(second, len(stages) - 1)
    asleep = (np.isin(stages, SLEEP)[second] & inside).reshape(patches, PATCH_S)
    events = (np.asarray(event, bool)[second] & inside).reshape(patches, PATCH_S)
    return asleep.sum(axis=1) * 2 >= PATCH_S, events.sum(axis=1) >= MIN_EVENT_S
