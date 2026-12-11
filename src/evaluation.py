"""Critères communs des évaluations par nuit : seuil appris, proportions, intervalles et verdict."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score

from src.data.ahi import bootstrap_draws, percentile_ci
from src.data.ahi_secondary import clopper_pearson

N_BOOT = 1000
SEED = 42
SUCCESS_LOWER_BOUND = 0.60
# Décisions du tuteur du 18 novembre (plan, dernière section), fixées avant tout passage NSRR ou PSG-Audio.
MIN_NIGHTS_PER_CLASS = 80  # en dessous : « non concluant (effectif insuffisant) » pour la classe concernée


def class_verdict(lower: float | None, nights: int) -> str:
    if nights < MIN_NIGHTS_PER_CLASS:
        return "non concluant (effectif insuffisant)"
    return "réussi" if lower is not None and lower > SUCCESS_LOWER_BOUND else "échoué"


def proportions(truth, predicted) -> dict:
    truth, predicted = np.asarray(truth, bool), np.asarray(predicted, bool)
    tp, fn = int((predicted & truth).sum()), int((~predicted & truth).sum())
    tn, fp = int((~predicted & ~truth).sum()), int((predicted & ~truth).sum())
    return {
        "true_positive": tp,
        "false_negative": fn,
        "true_negative": tn,
        "false_positive": fp,
        "sensitivity": tp / (tp + fn) if tp + fn else None,
        "specificity": tn / (tn + fp) if tn + fp else None,
    }


def verdict(ci: dict, positives: int, negatives: int) -> dict:
    parts = {
        "sensitivity": class_verdict(ci["sensitivity"][0], positives),
        "specificity": class_verdict(ci["specificity"][0], negatives),
    }
    if "échoué" in parts.values():
        overall = "échoué"
    elif all(v == "réussi" for v in parts.values()):
        overall = "réussi"
    else:
        overall = "non concluant (effectif insuffisant)"
    return {
        "sensitivity_lower": ci["sensitivity"][0],
        "specificity_lower": ci["specificity"][0],
        "by_class": parts,
        "verdict": overall,
        "success": overall == "réussi",
    }


def best_threshold(score, truth) -> float:
    """Seuil (décision `score >= seuil`) qui maximise la moyenne sensibilité-spécificité ; à égalité, le plus bas."""
    score, truth = np.asarray(score, float), np.asarray(truth, bool)
    if not (truth.any() and (~truth).any()):
        raise ValueError("Calibration sans les deux classes")
    best, chosen = -1.0, None
    for threshold in np.unique(score):
        predicted = score >= threshold
        balanced = (predicted[truth].mean() + (~predicted[~truth]).mean()) / 2
        if balanced > best + 1e-12:
            best, chosen = balanced, float(threshold)
    return chosen


def safe_ci(values) -> list[float] | None:
    """IC percentile, ou `None` si aucun tirage n'est valide (sous-ensemble vide ou à une seule classe)."""
    return percentile_ci(values) if len(values) else None


def bootstrap_decision(truth, predicted, draws) -> dict:
    sens, spec = [], []
    for rows in draws:
        t, p = truth[rows], predicted[rows]
        if t.all() or not t.any():
            continue
        sens.append(float(p[t].mean()))
        spec.append(float((~p[~t]).mean()))
    none = [None, None]  # `verdict` lit la borne basse ; `class_verdict` traite `None`
    return {
        "sensitivity": safe_ci(sens) or none,
        "specificity": safe_ci(spec) or none,
        "valid_draws": len(sens),
    }


def two_classes(truth) -> bool:
    return bool(truth.any() and (~truth).any())


def balanced(truth, predicted) -> float:
    return float((predicted[truth].mean() + (~predicted[~truth]).mean()) / 2)


def judge(truth, predicted) -> dict:
    """Verdict d'un candidat aux seuils figés : mêmes critères que les passages précédents.

    Un sous-ensemble vide ou à une seule classe donne « non concluant », sans erreur (audit du 1er décembre).
    """
    truth, predicted = np.asarray(truth, bool), np.asarray(predicted, bool)
    positives, negatives = int(truth.sum()), int((~truth).sum())
    draws = bootstrap_draws(len(truth), N_BOOT, SEED) if len(truth) else []
    ci = bootstrap_decision(truth, predicted, draws)
    counts = proportions(truth, predicted)
    return {
        "nights": len(truth),
        "positive_15": positives,
        **counts,
        "bootstrap_ci95": ci,
        "clopper_pearson_ci95": {
            "sensitivity": clopper_pearson(counts["true_positive"], positives),
            "specificity": clopper_pearson(counts["true_negative"], negatives),
        },
        "success_criterion": {
            "lower_bound": SUCCESS_LOWER_BOUND,
            "min_nights_per_class": MIN_NIGHTS_PER_CLASS,
            **verdict(ci, positives, negatives),
        },
    }


def auc_or_none(truth, score) -> float | None:
    return float(roc_auc_score(truth, score)) if two_classes(np.asarray(truth, bool)) else None


def fmt(value) -> str:
    return "n.c." if value is None else f"{value:.3f}"
