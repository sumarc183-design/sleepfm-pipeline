"""Indice respiratoire tiré de l'accéléromètre du poignet (scénario C du plan de faisabilité, DREAMT).

Proposition de paramètres du 9 décembre 2026, pas encore figée : elle le sera après le contrôle de
structure de DREAMT, dans une section datée du plan, avant tout calcul d'indice. Règle simple, sans
modèle : composante respiratoire de la norme de l'accélération, puis chutes d'amplitude par heure,
comme un ODI.

Signal attendu : `ACC_X`, `ACC_Y`, `ACC_Z` en 1/64 g à 32 Hz, NaN là où la mesure manque.
"""

from __future__ import annotations

import warnings

import numpy as np
from scipy.signal import butter, sosfiltfilt

RATE = 32  # Hz, accéléromètre de l'Empatica E4
UNIT_G = 1 / 64  # une unité brute = 1/64 g
DETREND_S = 30  # moyenne glissante retirée
BAND_HZ = (0.1, 0.5)  # 6 à 30 respirations par minute
FILTER_ORDER = 2
WINDOW_S = 10  # fenêtre de l'amplitude et du mouvement
MOTION_G = 0.05  # écart-type d'un axe brut au-delà duquel la seconde est écartée
BASELINE_S = 120
BASELINE_MIN_VALID_S = 60
DROP_RATIO = 0.7  # chute : amplitude sous 70 % de la référence (baisse d'au moins 30 %)
MIN_EVENT_S = 10


def _moving_mean(values: np.ndarray, width: int) -> np.ndarray:
    kernel = np.ones(width) / width
    padded = np.pad(values, (width // 2, width - 1 - width // 2), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _per_second_std(values: np.ndarray, rate: int, window_s: int) -> np.ndarray:
    """Écart-type sur une fenêtre centrée de `window_s` secondes, une valeur par seconde."""
    seconds = len(values) // rate
    window = window_s * rate
    padded = np.pad(values[: seconds * rate], (window // 2, window - window // 2), mode="reflect")
    centres = np.arange(seconds) * rate + rate // 2
    views = np.lib.stride_tricks.sliding_window_view(padded, window)
    return views[centres].std(axis=1)


def from_dreamt_64hz(acc_xyz) -> np.ndarray:
    """Ramène l'accéléromètre des fichiers `data_64Hz` de DREAMT à ses 32 Hz d'origine.

    DREAMT répète chaque échantillon de 32 Hz deux fois pour l'aligner sur 64 Hz : on garde un
    échantillon sur deux, en partant du premier, après avoir vérifié que les paires sont identiques.
    """
    acc = np.asarray(acc_xyz, dtype=float)
    pairs = len(acc) // 2 * 2
    if not np.array_equal(acc[0:pairs:2], acc[1:pairs:2], equal_nan=True):
        raise ValueError("accéléromètre non doublé : pas un 32 Hz répété à 64 Hz")
    return acc[::2]


def respiratory_amplitude(acc_xyz, rate: int = RATE) -> tuple[np.ndarray, np.ndarray]:
    """(amplitude respiratoire par seconde, seconde valide) à partir des trois axes bruts.

    Une seconde est invalide si un échantillon manque dans sa fenêtre de 10 s ou si le poignet bouge
    (écart-type d'un des trois axes bruts au-delà de 0,05 g : une rotation du poignet change les axes
    sans changer la norme). Les manques sont interpolés pour le filtrage seulement.
    """
    acc = np.asarray(acc_xyz, float) * UNIT_G
    if acc.ndim != 2 or acc.shape[1] != 3:
        raise ValueError("Accélération attendue en trois colonnes (X, Y, Z)")
    norm = np.linalg.norm(acc, axis=1)
    missing = ~np.isfinite(norm)
    if missing.all():
        seconds = len(norm) // rate
        return np.full(seconds, np.nan), np.zeros(seconds, bool)
    index = np.arange(len(norm))
    filled = np.interp(index, index[~missing], norm[~missing])
    axes = [np.interp(index, index[~missing], acc[~missing, k]) for k in range(3)]
    detrended = filled - _moving_mean(filled, DETREND_S * rate)
    sos = butter(FILTER_ORDER, BAND_HZ, btype="bandpass", fs=rate, output="sos")
    breathing = sosfiltfilt(sos, detrended)
    amplitude = _per_second_std(breathing, rate, WINDOW_S)
    motion = np.any([_per_second_std(axis, rate, WINDOW_S) > MOTION_G for axis in axes], axis=0)
    gap = _per_second_std(missing.astype(float), rate, WINDOW_S) > 0
    valid = ~(motion | gap)
    return np.where(valid, amplitude, np.nan), valid


def amplitude_baseline(amplitude: np.ndarray) -> np.ndarray:
    """Médiane des 120 s précédentes (secondes valides) ; NaN avec moins de 60 s valides."""
    padded = np.concatenate([np.full(BASELINE_S, np.nan), amplitude])
    windows = np.lib.stride_tricks.sliding_window_view(padded, BASELINE_S)[: len(amplitude)]
    count = np.isfinite(windows).sum(axis=1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # fenêtres entièrement vides
        reference = np.nanmedian(windows, axis=1)
    return np.where(count >= BASELINE_MIN_VALID_S, reference, np.nan)


def amplitude_drops(amplitude: np.ndarray) -> np.ndarray:
    """(début, fin exclue) en secondes : au moins 10 s d'affilée sous 70 % de la référence."""
    amplitude = np.asarray(amplitude, float)
    low = amplitude < DROP_RATIO * amplitude_baseline(amplitude)  # faux si NaN : un manque coupe l'événement
    edges = np.flatnonzero(np.diff(np.concatenate([[False], low, [False]]).astype(int))).reshape(-1, 2)
    return edges[edges[:, 1] - edges[:, 0] >= MIN_EVENT_S]


def drop_index(amplitude: np.ndarray, asleep: np.ndarray | None = None) -> float:
    """Chutes par heure : de sommeil si `asleep` (booléen par seconde) est donné, sinon de signal valide.

    Une chute compte pour le sommeil si elle commence pendant une seconde de sommeil ; le dénominateur
    ne garde que les secondes valides et endormies.
    """
    amplitude = np.asarray(amplitude, float)
    valid = np.isfinite(amplitude)
    events = amplitude_drops(amplitude)
    if asleep is None:
        hours = valid.sum() / 3600
        count = len(events)
    else:
        asleep = np.asarray(asleep, bool)[: len(amplitude)]
        if len(asleep) != len(amplitude):
            raise ValueError("Masque de sommeil plus court que le signal")
        hours = (valid & asleep).sum() / 3600
        count = int(asleep[events[:, 0]].sum()) if len(events) else 0
    return count / hours if hours else float("nan")


def asleep_per_second(stages, seconds: int, epoch_s: int = 30) -> np.ndarray:
    """Seconde endormie d'après les stades par époque de 30 s (N1, N2, N3, R) ; le reste est éveil."""
    asleep_epochs = np.isin(np.asarray(stages, str), ["N1", "N2", "N3", "R"])
    return np.repeat(asleep_epochs, epoch_s)[:seconds]
