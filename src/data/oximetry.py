"""ODI automatique et SpO2 dégradée comme celle d'un objet connecté (plan de faisabilité du 7 décembre 2026).

Signal attendu : SpO2 en %, une valeur par seconde, NaN là où la mesure manque.
L'ODI est rapporté aux heures de signal valide, pas aux heures de sommeil : un oxymètre seul ne connaît
pas le sommeil. Le modèle d'erreur est une hypothèse de modélisation, pas la mesure d'un capteur.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import lfilter

SPO2_RANGE = (50.0, 100.0)  # hors de cette plage : artefact ou capteur débranché
BASELINE_S = 120  # fenêtre passée qui donne la valeur de référence
BASELINE_MIN_VALID_S = 60
BASELINE_QUANTILE = 0.9
DROP = 3.0  # points de SpO2 sous la référence
MIN_EVENT_S = 10
CORRELATION_S = 60.0
LOSS_SEGMENT_S = (60, 300)


@dataclass(frozen=True)
class Scenario:
    offset_sd: float  # décalage constant de la nuit, en points
    slow_sd: float  # erreur lente, en points
    lost_fraction: float  # part du signal valide perdue
    integer: bool = True  # résolution de 1 %


def to_one_hertz(signal, rate: float) -> np.ndarray:
    """SpO2 à 1 Hz, NaN hors plage ; une seconde n'est valide que si tous ses échantillons le sont.

    Arrondi à 0,1 point d'abord : la conversion EDF rend 95,998 pour 96, ce qui décalerait les seuils.
    """
    step = round(rate)
    if step < 1 or abs(rate - step) > 1e-9:
        raise ValueError(f"Fréquence de SpO2 non prise en charge : {rate} Hz")
    values = np.round(np.asarray(signal, float), 1)
    values = np.where((values >= SPO2_RANGE[0]) & (values <= SPO2_RANGE[1]), values, np.nan)
    return values[: len(values) // step * step].reshape(-1, step).mean(axis=1)


def baseline(spo2: np.ndarray) -> np.ndarray:
    """90e centile (valeur observée) des 120 s précédentes ; NaN avec moins de 60 s valides."""
    padded = np.concatenate([np.full(BASELINE_S, np.nan), spo2])
    windows = np.lib.stride_tricks.sliding_window_view(padded, BASELINE_S)[: len(spo2)]
    ordered = np.sort(windows, axis=1)  # NaN rangés à la fin
    count = np.isfinite(windows).sum(axis=1)
    rank = np.maximum(np.ceil(BASELINE_QUANTILE * count).astype(int) - 1, 0)
    reference = ordered[np.arange(len(spo2)), rank]
    return np.where(count >= BASELINE_MIN_VALID_S, reference, np.nan)


def desaturations(spo2: np.ndarray) -> np.ndarray:
    """(début, fin exclue) en secondes : au moins 10 s d'affilée à 3 points ou plus sous la référence."""
    spo2 = np.asarray(spo2, float)
    low = baseline(spo2) - spo2 >= DROP - 1e-9  # faux si l'un des deux est NaN : une perte coupe l'événement
    edges = np.flatnonzero(np.diff(np.concatenate([[False], low, [False]]).astype(int))).reshape(-1, 2)
    return edges[edges[:, 1] - edges[:, 0] >= MIN_EVENT_S]


def odi(spo2: np.ndarray) -> float:
    """Désaturations par heure de signal valide ; NaN sans signal."""
    hours = np.isfinite(spo2).sum() / 3600
    return len(desaturations(spo2)) / hours if hours else float("nan")


def slow_error(n: int, sd: float, rng: np.random.Generator) -> np.ndarray:
    """Bruit gaussien stationnaire d'ordre 1, autocorrélation exp(-t / 60 s)."""
    phi = np.exp(-1 / CORRELATION_S)
    steps = rng.standard_normal(n) * sd * np.sqrt(1 - phi**2)
    start = rng.standard_normal() * sd
    return lfilter([1.0], [1.0, -phi], steps, zi=[phi * start])[0]


def lose_segments(spo2: np.ndarray, fraction: float, rng: np.random.Generator) -> np.ndarray:
    """Efface des segments de 1 à 5 min tirés au hasard jusqu'à la part voulue du signal valide (exacte)."""
    out = spo2.copy()
    remaining = round(fraction * np.isfinite(out).sum())
    while remaining > 0:
        start = rng.integers(len(out))
        length = rng.integers(LOSS_SEGMENT_S[0], LOSS_SEGMENT_S[1] + 1)
        hit = start + np.flatnonzero(np.isfinite(out[start : start + length]))[:remaining]
        out[hit] = np.nan
        remaining -= len(hit)
    return out


def degrade(spo2: np.ndarray, scenario: Scenario, rng: np.random.Generator) -> np.ndarray:
    """Décalage et erreur lente, puis arrondi, puis pertes.

    Pas de plafond à 100 % : il couperait les valeurs hautes et ferait dépendre l'ODI du décalage.
    """
    out = np.asarray(spo2, float) + rng.standard_normal() * scenario.offset_sd
    out = out + slow_error(len(out), scenario.slow_sd, rng)
    if scenario.integer:
        out = np.floor(out + 0.5)
    return lose_segments(out, scenario.lost_fraction, rng)
