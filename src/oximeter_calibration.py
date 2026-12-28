"""Échelle de l'ODI recalée sur les nuits notées d'un centre, à partir de la méthode validée le 24 décembre 2026.

À Athènes (`results/odi_recale_grand_public.json`, volet A), réapprendre l'échelle sur 50 nuits notées du centre
porte le κ de la classe de sévérité de 0,386 (échelle SHHS-1) à 0,599, écart +0,214 [0,079 ; 0,323]. Le gain est
déjà positif à 10 nuits (+0,135 [0,025 ; 0,225]). La méthode reste celle de ce passage : moindres carrés de
log(1 + IAH) sur log(1 + ODI), sans autre réglage.

Le fichier d'échelle ne contient que les deux coefficients, le nombre de nuits et l'étendue des valeurs :
ni chemin, ni nom de fichier, ni valeur par nuit.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SCHEMA = 1
MIN_NIGHTS = 10  # plus petit effectif validé à Athènes (gain positif, intervalle au-dessus de 0)
RECOMMENDED_NIGHTS = 50  # effectif du critère principal du 24 décembre
METHOD = "moindres carrés de log(1 + IAH) sur log(1 + ODI), plan du 24 décembre 2026"


def fit_scale(odi_values, ahi) -> list[float]:
    """(ordonnée, pente), identique à `scripts/evaluate_odi_calibration.fit` utilisé par le passage du 24 décembre."""
    odi_values, ahi = np.asarray(odi_values, float), np.asarray(ahi, float)
    if odi_values.shape != ahi.shape or odi_values.ndim != 1:
        raise ValueError("Un ODI et un IAH noté par nuit")
    if not (np.isfinite(odi_values).all() and np.isfinite(ahi).all()) or (odi_values < 0).any() or (ahi < 0).any():
        raise ValueError("ODI et IAH doivent être finis et positifs")
    if odi_values.size < MIN_NIGHTS:
        raise ValueError(f"Au moins {MIN_NIGHTS} nuits notées interprétables ({odi_values.size} fournies)")
    if np.ptp(odi_values) == 0:
        raise ValueError("ODI identique sur toutes les nuits : pente impossible à estimer")
    x = np.column_stack([np.ones(odi_values.size), np.log1p(odi_values)])
    return [float(c) for c in np.linalg.lstsq(x, np.log1p(ahi), rcond=None)[0]]


def scale_record(coefficients, odi_values, ahi) -> dict:
    nights = len(odi_values)
    warnings = []
    if nights < RECOMMENDED_NIGHTS:
        warnings.append(f"{nights} nuits : moins que les {RECOMMENDED_NIGHTS} du critère principal validé à Athènes.")
    return {
        "schema": SCHEMA,
        "method": METHOD,
        "coefficients": [float(c) for c in coefficients],
        "nights": nights,
        "odi_range": [round(float(np.min(odi_values)), 1), round(float(np.max(odi_values)), 1)],
        "ahi_range": [round(float(np.min(ahi)), 1), round(float(np.max(ahi)), 1)],
        "warnings": warnings,
    }


def write_scale(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode())


def load_scale(path: Path) -> dict:
    """Échelle d'un centre, vérifiée ; refuse tout fichier qui n'a pas la forme écrite par `write_scale`."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("Fichier d'échelle illisible") from exc
    if not isinstance(record, dict):
        raise ValueError("Fichier d'échelle incomplet ou d'un autre format")
    coefficients = record.get("coefficients")
    if (
        record.get("schema") != SCHEMA
        or not isinstance(coefficients, list)
        or len(coefficients) != 2
        or not all(isinstance(c, float | int) and np.isfinite(c) for c in coefficients)
        or not isinstance(record.get("nights"), int)
        or record["nights"] < MIN_NIGHTS
    ):
        raise ValueError("Fichier d'échelle incomplet ou d'un autre format")
    return record
