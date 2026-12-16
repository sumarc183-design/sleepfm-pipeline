"""Erreur d'un capteur de SpO2 porté, face à l'oxymètre de la polysomnographie (phase B, question 1).

Suit le plan proposé du 11 décembre 2026, pas encore figé. Vérifié sur des signaux synthétiques seulement :
aucune donnée de capteur n'a été lue. Signaux attendus : SpO2 en %, une valeur par seconde, NaN si absente.
"""

from __future__ import annotations

import numpy as np

from src.data.ahi import bootstrap_draws, percentile_ci
from src.data.oximetry import desaturations

MAX_HOLD_S = 10  # une valeur est maintenue 10 s au plus après sa mesure
MAX_LAG_S = 60
MIN_OVERLAP_S = 600  # en dessous, ni décalage ni erreur
SLOW_LAG_S = 30
SIMULATED_CORRELATION_S = 60  # phase A : autocorrélation exp(-t / 60 s)
AUTOCORRELATION_LAGS_S = (10, 30, 60, 120, 300)
EVENT_MARGIN_S = 30


def hold_values(sensor) -> np.ndarray:
    """Maintient chaque valeur mesurée jusqu'à la suivante, 10 s au plus, mesure comprise."""
    sensor = np.asarray(sensor, float)
    seconds = np.arange(len(sensor))
    last = np.maximum.accumulate(np.where(np.isfinite(sensor), seconds, -1))
    held = (last >= 0) & (seconds - last < MAX_HOLD_S)
    return np.where(held, sensor[np.maximum(last, 0)], np.nan)


def shift(sensor, lag: int) -> np.ndarray:
    """Avance le capteur de `lag` secondes (retard positif), NaN aux bords."""
    sensor = np.asarray(sensor, float)
    out = np.full(len(sensor), np.nan)
    if lag >= 0:
        out[: len(sensor) - lag] = sensor[lag:]
    else:
        out[-lag:] = sensor[:lag]
    return out


def best_lag(sensor, reference) -> int | None:
    """Retard du capteur, entre -60 et +60 s, qui maximise la corrélation.

    `None` si le maximum tombe à un bord ou si aucune corrélation n'est calculable : nuit écartée de la question 1.
    """
    reference = np.asarray(reference, float)
    best, chosen = -np.inf, None
    for lag in range(-MAX_LAG_S, MAX_LAG_S + 1):
        moved = shift(sensor, lag)
        both = np.isfinite(moved) & np.isfinite(reference)
        if both.sum() < MIN_OVERLAP_S or np.ptp(moved[both]) == 0 or np.ptp(reference[both]) == 0:
            continue
        correlation = np.corrcoef(moved[both], reference[both])[0, 1]
        if correlation > best:
            best, chosen = correlation, lag
    return None if chosen is None or abs(chosen) == MAX_LAG_S else chosen


def autocovariance(error, lag: int) -> float:
    """Moyenne des produits à `lag` secondes d'écart, sur les paires valides ; `error` est déjà centrée."""
    products = error[:-lag] * error[lag:]
    valid = np.isfinite(products)
    return float(products[valid].mean()) if valid.any() else float("nan")


def slow_error_sd(error) -> float:
    """Écart-type de l'erreur lente, √(C(30 s) × e^0,5) ; 0 si C(30 s) ≤ 0.

    Exact si l'erreur suit le modèle de la phase A. Le bruit rapide et l'arrondi, sans mémoire, n'y comptent pas.
    """
    covariance = autocovariance(error, SLOW_LAG_S)
    return float(np.sqrt(max(covariance, 0.0) * np.exp(SLOW_LAG_S / SIMULATED_CORRELATION_S)))


def lost_segments(sensor, reference) -> np.ndarray:
    """Durées (s) des trous du capteur, comptés là où la polysomnographie est valide."""
    lost = np.isfinite(reference) & ~np.isfinite(sensor)
    edges = np.flatnonzero(np.diff(np.concatenate([[False], lost, [False]]).astype(int))).reshape(-1, 2)
    return edges[:, 1] - edges[:, 0]


def near_desaturation(reference) -> np.ndarray:
    """Secondes situées dans une désaturation de la polysomnographie, élargie de 30 s de chaque côté."""
    inside = np.zeros(len(reference), bool)
    for start, end in desaturations(reference):
        inside[max(start - EVENT_MARGIN_S, 0) : end + EVENT_MARGIN_S] = True
    return inside


def night_error(sensor, reference) -> dict | None:
    """Mesures d'une nuit déjà alignée ; `None` avec moins de 10 min valides des deux côtés."""
    sensor, reference = np.asarray(sensor, float), np.asarray(reference, float)
    if sensor.shape != reference.shape:
        raise ValueError(f"Durées différentes : {sensor.shape} et {reference.shape}")
    raw = sensor - reference
    valid = np.isfinite(raw)
    if valid.sum() < MIN_OVERLAP_S:
        return None
    offset = float(np.median(raw[valid]))
    error = raw - offset
    variance = float(np.mean(error[valid] ** 2))
    inside = near_desaturation(reference)

    def part(mask) -> dict:
        values = error[valid & mask]
        if not len(values):
            return {"seconds": 0, "bias": None, "rms": None}
        return {"seconds": len(values), "bias": float(values.mean()), "rms": float(np.sqrt(np.mean(values**2)))}

    segments = lost_segments(sensor, reference)
    return {
        "total_rms": float(np.sqrt(np.mean(raw[valid] ** 2))),
        "offset": offset,
        "slow_sd": slow_error_sd(error),
        # des désaturations longues et manquées ressemblent à une erreur lente : à lire à côté de `slow_sd`
        "slow_sd_out_of_desaturation": slow_error_sd(np.where(inside, np.nan, error)),
        "autocorrelation": {
            lag: autocovariance(error, lag) / variance if variance else None for lag in AUTOCORRELATION_LAGS_S
        },
        "lost_fraction": float(segments.sum() / np.isfinite(reference).sum()),
        "lost_median_s": float(np.median(segments)) if len(segments) else None,
        # biais et erreur après retrait du décalage de la nuit
        "in_desaturation": part(inside),
        "out_of_desaturation": part(~inside),
    }


def median_with_ci(values, n_boot: int = 1000, seed: int = 42) -> dict:
    """Médiane entre nuits et IC 95 % par bootstrap des nuits."""
    values = np.asarray(values, float)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("Une valeur finie par nuit est attendue")
    medians = np.median(values[bootstrap_draws(len(values), n_boot, seed)], axis=1)
    return {"nights": len(values), "median": float(np.median(values)), "ci95": percentile_ci(medians)}
