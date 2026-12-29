"""Estimation de l'IAH par l'oxymètre seul : ODI lu sur la SpO2, puis échelle apprise sur SHHS-1.

L'échelle vient du passage unique du 24 décembre 2026 (`results/odi_appris_shhs1_mesa.json`, coefficients A0) :
régression de log(1 + IAH) sur log(1 + ODI), apprise sur 399 nuits SHHS-1. Elle classe la sévérité mieux que l'ODI
brut sur MESA (κ +0,056 [0,034 ; 0,077]), mais aucun gain n'est démontré à Athènes sans recalage local. Ce n'est
pas un diagnostic : outil de recherche, à recaler sur les nuits notées d'un centre avant tout usage.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.data.ahi import severity
from src.data.oximetry import MIN_EVENT_S, baseline, odi, to_one_hertz

SOURCE = "results/odi_appris_shhs1_mesa.json"
COEFFICIENTS = (-0.11611589121481374, 1.1100024777343043)  # [constante, pente], A0, appris sur SHHS-1
MIN_VALID_HOURS = 4.0  # même seuil que la règle d'exclusion des passages ODI, appliqué ici aux heures évaluables
# Part minimale de la SpO2 valide où une désaturation peut être vue. L'ODI divise par toutes les heures valides :
# une nuit hachée (secondes valides isolées) le dilue sans rien mesurer. Règle du produit, fixée le 29 décembre 2026
# sur 50 nuits MESA (au moins 97,2 % évaluables), non validée sur un critère clinique ; les passages figés ne
# l'appliquent pas.
MIN_EVALUABLE_SHARE = 0.9
CLASSES = ("< 5", "5-15", "15-30", "≥ 30")
NOT_INTERPRETABLE = "non interprétable"


@dataclass(frozen=True)
class OximeterEstimate:
    valid_hours: float  # secondes de SpO2 dans la plage
    evaluable_hours: float  # secondes où une désaturation peut être détectée (voir `evaluable_seconds`)
    interpretable: bool
    odi: float  # NaN si la nuit n'est pas interprétable
    estimated_ahi: float
    severity: str
    warnings: tuple[str, ...]
    reason: str | None = None  # motif court d'une nuit non interprétable, pour le rapport


def duration_text(hours: float) -> str:
    """« 3 h 59 min » : minutes arrondies par défaut, pour ne jamais afficher 4 h une nuit refusée à 3 h 59."""
    minutes = int(np.floor(hours * 60 + 1e-9))
    return f"{minutes // 60} h {minutes % 60:02d} min"


def learned_ahi(odi_value: float, coefficients=COEFFICIENTS) -> float:
    intercept, slope = coefficients
    return float(max(np.expm1(intercept + slope * np.log1p(odi_value)), 0.0))


def evaluable_seconds(per_second: np.ndarray) -> np.ndarray:
    """Secondes où une désaturation peut être vue : SpO2 et référence présentes, sur au moins 10 s d'affilée.

    Une nuit trouée ou trop fragmentée a des heures « valides » sans aucune place pour un événement : l'ODI y vaut 0
    sans rien mesurer. Ces secondes-là n'en font pas partie.
    """
    usable = np.isfinite(per_second) & np.isfinite(baseline(per_second))
    edges = np.flatnonzero(np.diff(np.concatenate([[0], usable.astype(int), [0]]))).reshape(-1, 2)
    keep = np.zeros(per_second.size, bool)
    for begin, end in edges[edges[:, 1] - edges[:, 0] >= MIN_EVENT_S]:
        keep[begin:end] = True
    return keep


def estimate(
    spo2, rate: float, coefficients=COEFFICIENTS, centre_nights: int | None = None, odi_range=None
) -> OximeterEstimate:
    """ODI et IAH estimé d'une nuit, à partir de la SpO2 en % (une seule voie) et de sa fréquence.

    `centre_nights` : nombre de nuits du centre sur lesquelles `coefficients` a été recalé
    (`src/oximeter_calibration.py`) ; sans lui, l'échelle est celle de SHHS-1. `odi_range` : étendue des ODI de ce
    recalage ; un ODI en dehors est signalé (extrapolation)."""
    signal = np.asarray(spo2, float)
    if signal.ndim != 1:
        raise ValueError(f"Une seule voie de SpO2 attendue (tableau à {signal.ndim} dimensions)")
    if signal.size and np.nanmax(signal) <= 1.5:
        raise ValueError("SpO2 en % attendue, pas en fraction")
    per_second = to_one_hertz(signal, rate)
    hours = float(np.isfinite(per_second).sum() / 3600)
    if hours == 0:
        raise ValueError("Aucune seconde de SpO2 valide")
    if np.nanmax(per_second) == np.nanmin(per_second):
        raise ValueError("SpO2 constante sur toute la nuit : capteur à vérifier")
    evaluable = float(evaluable_seconds(per_second).sum() / 3600)
    warnings = [f"Couverture : {duration_text(evaluable)} évaluables sur {duration_text(hours)} de SpO2 valide."]
    reason = None
    if evaluable < MIN_VALID_HOURS:
        reason = f"moins de {MIN_VALID_HOURS:g} h où une désaturation peut être vue"
    elif evaluable < MIN_EVALUABLE_SHARE * hours:
        reason = (
            f"SpO2 trop hachée : {100 * evaluable / hours:.0f} % des secondes valides exploitables, "
            f"{100 * MIN_EVALUABLE_SHARE:.0f} % demandés"
        )
    if reason:
        warnings.append(reason[0].upper() + reason[1:] + " : nuit non interprétable, aucune classe donnée.")
        return OximeterEstimate(
            hours, evaluable, False, float("nan"), float("nan"), NOT_INTERPRETABLE, tuple(warnings), reason
        )
    value = odi(per_second)
    ahi = learned_ahi(value, coefficients)
    if centre_nights is None:
        warnings.append("Échelle apprise sur SHHS-1 : à recaler sur les nuits notées du centre avant tout usage.")
    else:
        warnings.append(f"Échelle recalée sur {centre_nights} nuits notées du centre.")
        if odi_range is not None and not odi_range[0] <= value <= odi_range[1]:
            warnings.append(
                f"ODI {value:.1f} hors de l'étendue du recalage ({odi_range[0]:g} à {odi_range[1]:g}) : extrapolation."
            )
    grade = CLASSES[int(severity([ahi])[0])]
    return OximeterEstimate(hours, evaluable, True, float(value), ahi, grade, tuple(warnings))
