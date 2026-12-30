"""Échelle de l'ODI recalée sur les nuits notées d'un centre, à partir de la méthode validée le 24 décembre 2026.

À Athènes (`results/odi_recale_grand_public.json`, volet A), réapprendre l'échelle sur 50 nuits notées du centre
porte le κ de la classe de sévérité de 0,386 (échelle SHHS-1) à 0,599, écart +0,214 [0,079 ; 0,323]. Le gain est
déjà positif à 10 nuits (+0,135 [0,025 ; 0,225]). La méthode reste celle de ce passage : moindres carrés de
log(1 + IAH) sur log(1 + ODI), sans autre réglage.

Le fichier d'échelle ne contient que les deux coefficients, le nom du centre, le nombre de nuits (et de patients
s'il est fourni) et l'étendue des valeurs : ni chemin, ni nom de fichier, ni valeur par nuit. Une pente nulle ou
négative (IAH qui baisse quand l'ODI monte) est refusée à l'écriture comme à la lecture.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np

SCHEMA = 3  # 2 : nom du centre et patients ; 3 : profil de voies (29 décembre 2026) ; schémas 1 et 2 à refaire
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
    if np.ptp(ahi) == 0:
        raise ValueError("IAH noté identique sur toutes les nuits : aucune variation à relier à l'ODI")
    x = np.column_stack([np.ones(odi_values.size), np.log1p(odi_values)])
    coefficients = [float(c) for c in np.linalg.lstsq(x, np.log1p(ahi), rcond=None)[0]]
    check_coefficients(coefficients)
    return coefficients


def check_coefficients(coefficients) -> None:
    """Deux nombres finis, pente strictement positive : l'IAH estimé doit monter avec l'ODI."""
    if (
        not isinstance(coefficients, list | tuple)
        or len(coefficients) != 2
        or not all(isinstance(c, float | int) and not isinstance(c, bool) and np.isfinite(c) for c in coefficients)
    ):
        raise ValueError("Coefficients de l'échelle absents ou non finis")
    if coefficients[1] <= 1e-6:  # nulle aux arrondis près : l'ODI ne prédit rien
        raise ValueError(
            f"Pente {coefficients[1]:.2f} : l'IAH noté baisse ou ne varie pas avec l'ODI ; vérifier les IAH du tableau"
        )


def quadratic_kappa(ahi, estimate) -> float | None:
    """κ pondéré quadratique des classes de sévérité (< 5, 5-15, 15-30, ≥ 30), comme au passage du 24 décembre ;
    `None` si une seule classe rend le κ indéfini."""
    from src.data.ahi import severity

    truth, predicted = severity(ahi), severity(estimate)
    observed = np.zeros((4, 4))
    np.add.at(observed, (truth, predicted), 1)
    expected = np.outer(observed.sum(1), observed.sum(0)) / observed.sum()
    grid = np.arange(4)
    weights = (grid[:, None] - grid[None, :]) ** 2 / 9
    denominator = (weights * expected).sum()
    return float(1 - (weights * observed).sum() / denominator) if denominator else None


def cross_validation(odi_values, ahi, shhs1_coefficients, groups=None) -> dict:
    """Sur les nuits du recalage, en laissant de côté chaque patient (`groups`, un identifiant par nuit), ou chaque nuit
    si les patients ne sont pas indiqués : κ de l'échelle réapprise sans lui, contre celui de l'échelle de SHHS-1 sur
    les mêmes nuits. Une autre nuit du même patient ne sert jamais à estimer la sienne. Descriptif : mêmes nuits,
    aucun intervalle, pas une validation."""
    odi_values, ahi = np.asarray(odi_values, float), np.asarray(ahi, float)
    x = np.column_stack([np.ones(odi_values.size), np.log1p(odi_values)])
    labels = np.arange(odi_values.size) if groups is None else np.asarray([str(g) for g in groups])
    if labels.size != odi_values.size:
        raise ValueError("Un identifiant de patient par nuit attendu")
    centre = np.empty(odi_values.size)
    for label in np.unique(labels):
        out = labels == label
        intercept, slope = np.linalg.lstsq(x[~out], np.log1p(ahi[~out]), rcond=None)[0]
        centre[out] = np.maximum(np.expm1(intercept + slope * np.log1p(odi_values[out])), 0.0)
    intercept, slope = shhs1_coefficients
    shhs1 = np.maximum(np.expm1(intercept + slope * np.log1p(odi_values)), 0.0)
    kappa_centre, kappa_shhs1 = quadratic_kappa(ahi, centre), quadratic_kappa(ahi, shhs1)
    gap = None if kappa_centre is None or kappa_shhs1 is None else kappa_centre - kappa_shhs1
    return {
        "method": ("une nuit" if groups is None else "un patient (toutes ses nuits)")
        + " laissé de côté à la fois, κ quadratique des classes de sévérité",
        "kappa_centre_scale": kappa_centre,
        "kappa_shhs1_scale": kappa_shhs1,
        "gap": gap,
    }


def centre_name(value: str) -> str:
    """Nom court du centre, sans chemin : lettres, chiffres, espaces, tirets, points ; 1 à 60 caractères."""
    name = (value or "").strip()
    if not re.fullmatch(r"[\w .'-]{1,60}", name):
        raise ValueError("Nom du centre attendu : 1 à 60 lettres, chiffres, espaces, tirets ou points")
    return name


def fingerprint(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scale_record(
    coefficients,
    odi_values,
    ahi,
    centre: str,
    patients: int | None = None,
    profile_sha256: str | None = None,
    groups=None,
) -> dict:
    """`patients` : nombre de patients distincts s'il est connu ; il doit aussi atteindre `MIN_NIGHTS`.

    `profile_sha256` : empreinte du profil de voies des EDF du recalage (`mapping_sha256`), profil standard par défaut ;
    l'application n'applique l'échelle qu'aux examens lus avec ce même profil. `groups` : patient de chaque nuit, pour
    que la validation croisée laisse de côté un patient entier."""
    from src.data.centre_edf import mapping_sha256

    check_coefficients(list(coefficients))
    nights = len(odi_values)
    if patients is not None and not MIN_NIGHTS <= patients <= nights:
        raise ValueError(f"Au moins {MIN_NIGHTS} patients distincts ({patients} fournis)")
    warnings = []
    if nights < RECOMMENDED_NIGHTS:
        warnings.append(f"{nights} nuits : moins que les {RECOMMENDED_NIGHTS} du critère principal validé à Athènes.")
    if patients is None:
        warnings.append(
            "Patients non indiqués : plusieurs nuits d'un même patient comptent comme des nuits distinctes."
        )
    from src.oximeter_estimate import COEFFICIENTS

    check = cross_validation(odi_values, ahi, COEFFICIENTS, groups)
    if check["gap"] is None:
        warnings.append("Validation croisée impossible : une seule classe de sévérité parmi les nuits notées.")
    elif check["gap"] <= 0:
        warnings.append(
            f"Sur ces nuits, en validation croisée, l'échelle recalée ne fait pas mieux que celle de SHHS-1 "
            f"(κ {check['kappa_centre_scale']:.2f} contre {check['kappa_shhs1_scale']:.2f}) : à vérifier avant usage."
        )
    return {
        "schema": SCHEMA,
        "method": METHOD,
        "centre": centre_name(centre),
        "profile_sha256": mapping_sha256({}) if profile_sha256 is None else profile_sha256,
        "coefficients": [float(c) for c in coefficients],
        "nights": nights,
        "patients": patients,
        "odi_range": [round(float(np.min(odi_values)), 1), round(float(np.max(odi_values)), 1)],
        "ahi_range": [round(float(np.min(ahi)), 1), round(float(np.max(ahi)), 1)],
        "cross_validation": check,
        "warnings": warnings,
    }


def seal_path(path: Path) -> Path:
    """Sceau écrit à côté de l'échelle par le recalage : son empreinte SHA-256."""
    path = Path(path)
    return path.with_name(path.name + ".sha256")


def write_scale(path: Path, record: dict) -> None:
    """Écrit l'échelle et son sceau ; une échelle copiée ou modifiée hors de l'outil n'a pas de sceau valide."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode())
    seal_path(path).write_text(fingerprint(path) + "\n", encoding="ascii")


def load_scale(path: Path) -> dict:
    """Échelle d'un centre, vérifiée ; refuse tout fichier qui n'a pas la forme écrite par `write_scale`,
    ou dont le sceau manque ou ne correspond plus (échelle remplacée ou modifiée hors de l'outil de recalage)."""
    try:
        seal = seal_path(path).read_text(encoding="ascii").strip()
    except OSError as exc:
        raise ValueError("Sceau de l'échelle absent : échelle non écrite par l'outil de recalage") from exc
    if seal != fingerprint(path):
        raise ValueError("Échelle modifiée depuis le recalage (sceau différent)")
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("Fichier d'échelle illisible") from exc
    if not isinstance(record, dict):
        raise ValueError("Fichier d'échelle incomplet ou d'un autre format")
    if record.get("schema") in (1, 2):
        raise ValueError(
            "Échelle d'une version antérieure, sans nom de centre ou sans profil de voies : refaire le recalage"
        )
    odi_range = record.get("odi_range")
    if (
        record.get("schema") != SCHEMA
        or not isinstance(record.get("nights"), int)
        or record["nights"] < MIN_NIGHTS
        or not isinstance(record.get("centre"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", str(record.get("profile_sha256")))
        or not isinstance(odi_range, list)
        or len(odi_range) != 2
        or not all(isinstance(v, float | int) and np.isfinite(v) for v in odi_range)
    ):
        raise ValueError("Fichier d'échelle incomplet ou d'un autre format")
    check_coefficients(record.get("coefficients"))
    centre_name(record["centre"])
    return record
