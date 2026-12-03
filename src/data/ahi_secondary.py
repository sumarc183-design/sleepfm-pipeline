"""Seconde lecture de l'IAH par nuit : mesures absentes des plans, ajoutées le 20-11.

Annoncées comme **seconde lecture** : aucune ne figure dans un plan fixé avant calcul ; elles ne changent
aucun verdict (le critère reste celui du plan : bornes basses de sensibilité et de spécificité).

Pour chaque modèle, à partir de l'IAH estimé par la règle figée, du taux brut (score de classement) et
de l'IAH de référence :

- seuil du plan (IAH ≥ 15) : sensibilité, spécificité, VPP, VPN, exactitude (IC exacts de
  Clopper-Pearson), F1 (IC bootstrap) ;
- AUC et AUPRC du taux (IC bootstrap), avec la prévalence, qui est l'AUPRC d'un score au hasard ;
- tableau de compromis : seuils 5, 10, 15, 20, 25, 30 /h appliqués à l'IAH estimé, cible IAH ≥ 15 ;
- autres cibles de sévérité (IAH ≥ 5, ≥ 30) au même seuil que la cible ;
- calibration de l'IAH : pente et ordonnée de la référence sur l'estimation (pente 1 et ordonnée 0 si
  l'IAH estimé est juste en moyenne ; IC bootstrap), et moyennes par classe de sévérité de référence.

Brier : non applicable. Les modèles ne donnent pas de probabilité d'apnée par nuit, mais un IAH estimé ;
le taux brut n'est pas une probabilité (le contrôle de calibration ci-dessus en tient lieu).

Bootstrap par nuit, 1 000 tirages, graine 42, mêmes tirages pour tous les modèles (comme le plan).
"""

from __future__ import annotations

import numpy as np

from src.data.ahi import AHI_CUTOFF, auc, bootstrap_draws, percentile_ci

TRADEOFF_CUTOFFS = (5.0, 10.0, 15.0, 20.0, 25.0, 30.0)
OTHER_TARGETS = (5.0, 30.0)
SEVERITY_CLASSES = ((0.0, 5.0), (5.0, 15.0), (15.0, 30.0), (30.0, float("inf")))
N_BOOT, SEED = 1000, 42
BRIER = "non applicable : IAH estimé par nuit, pas de probabilité ; le taux brut n'est pas une probabilité"


def clopper_pearson(hits: int, total: int, level: float = 0.95) -> list[float] | None:
    """IC exact d'une proportion (complément du bootstrap, décision du 18 novembre)."""
    from scipy.stats import beta

    if total == 0:
        return None
    alpha = 1 - level
    low = 0.0 if hits == 0 else float(beta.ppf(alpha / 2, hits, total - hits + 1))
    high = 1.0 if hits == total else float(beta.ppf(1 - alpha / 2, hits + 1, total - hits))
    return [low, high]


def _ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def f1_score(predicted: np.ndarray, truth: np.ndarray) -> float | None:
    tp = int((predicted & truth).sum())
    den = 2 * tp + int((predicted & ~truth).sum()) + int((~predicted & truth).sum())
    return 2 * tp / den if den else None


def binary_table(predicted, truth) -> dict:
    """Comptes et proportions avec IC exacts ; None quand le dénominateur est nul."""
    predicted, truth = np.asarray(predicted, dtype=bool), np.asarray(truth, dtype=bool)
    tp, fp = int((predicted & truth).sum()), int((predicted & ~truth).sum())
    fn, tn = int((~predicted & truth).sum()), int((~predicted & ~truth).sum())
    parts = {
        "sensitivity": (tp, tp + fn),
        "specificity": (tn, tn + fp),
        "ppv": (tp, tp + fp),
        "npv": (tn, tn + fn),
        "accuracy": (tp + tn, tp + tn + fp + fn),
    }
    table = {"true_positive": tp, "false_positive": fp, "false_negative": fn, "true_negative": tn}
    for name, (num, den) in parts.items():
        table[name] = _ratio(num, den)
        table[f"{name}_ci95"] = clopper_pearson(num, den)
    table["f1"] = f1_score(predicted, truth)
    return table


def average_precision(score, truth) -> float:
    """AUPRC en marches (précision moyenne aux rangs des positifs), ex æquo traités en bloc."""
    score, truth = np.asarray(score, dtype=float), np.asarray(truth, dtype=bool)
    if not truth.any():
        raise ValueError("Aucun positif")
    order = np.argsort(-score, kind="stable")
    s, t = score[order], truth[order]
    last = np.r_[np.flatnonzero(np.diff(s) != 0), len(s) - 1]  # dernier indice de chaque bloc d'ex æquo
    hits = np.cumsum(t)[last]
    precision = hits / (last + 1)
    gained = np.diff(np.r_[0, hits])
    return float((precision * gained).sum() / truth.sum())


def calibration_problem(estimated) -> str | None:
    estimated = np.asarray(estimated, dtype=float)
    if len(estimated) < 3:
        return "effectif insuffisant (moins de 3 nuits)"
    if np.ptp(estimated) == 0:
        return "IAH estimé constant"
    return None


def calibration_line(estimated, reference) -> dict | None:
    estimated, reference = np.asarray(estimated, dtype=float), np.asarray(reference, dtype=float)
    if calibration_problem(estimated):
        return None
    slope, intercept = np.polyfit(estimated, reference, 1)
    return {"slope": float(slope), "intercept": float(intercept)}


def by_severity(estimated, reference) -> list[dict]:
    rows = []
    for low, high in SEVERITY_CLASSES:
        mask = (reference >= low) & (reference < high)
        rows.append(
            {
                "reference_range": [low, None if np.isinf(high) else high],
                "nights": int(mask.sum()),
                "mean_reference": float(reference[mask].mean()) if mask.any() else None,
                "mean_estimated": float(estimated[mask].mean()) if mask.any() else None,
            }
        )
    return rows


def secondary_reading(reference, estimates: dict, scores: dict) -> dict:
    """`estimates` et `scores` : {modèle: tableau par nuit}, dans l'ordre de `reference`."""
    reference = np.asarray(reference, dtype=float)
    truth = reference >= AHI_CUTOFF
    two_classes = bool(truth.any() and not truth.all())
    models = sorted(estimates)
    out = {
        "status": "seconde lecture, hors plan (ajoutée le 20-11) : n'entre dans aucun verdict",
        "nights": int(len(reference)),
        "positive_15": int(truth.sum()),
        "prevalence_15": float(truth.mean()) if len(truth) else None,
        "brier": BRIER,
        "bootstrap": {"draws": N_BOOT, "seed": SEED, "unit": "nuit"},
        "models": {},
    }
    collected = {m: {"f1": [], "auc_rate": [], "auprc_rate": [], "calibration_slope": []} for m in models}
    skipped = 0
    if two_classes:
        for rows in bootstrap_draws(len(reference), N_BOOT, SEED):
            t = truth[rows]
            if t.all() or not t.any():
                skipped += 1
                continue
            for m in models:
                est, score = np.asarray(estimates[m])[rows], np.asarray(scores[m])[rows]
                collected[m]["f1"].append(f1_score(est >= AHI_CUTOFF, t))
                collected[m]["auc_rate"].append(auc(score, t))
                collected[m]["auprc_rate"].append(average_precision(score, t))
                line = calibration_line(est, reference[rows])
                if line is not None:
                    collected[m]["calibration_slope"].append(line["slope"])
    out["bootstrap"]["skipped_draws"] = skipped
    out["bootstrap"]["used_draws"] = (N_BOOT - skipped) if two_classes else 0
    if not two_classes:
        out["bootstrap"]["note"] = "aucun tirage : une seule classe IAH parmi les nuits"

    def ci(values):
        values = [v for v in values if v is not None]
        return percentile_ci(values) if len(values) >= 100 else None

    for m in models:
        est, score = np.asarray(estimates[m], dtype=float), np.asarray(scores[m], dtype=float)
        main = binary_table(est >= AHI_CUTOFF, truth)
        main["f1_ci95"] = ci(collected[m]["f1"])
        line = calibration_line(est, reference)
        out["models"][m] = {
            "at_15": main,
            "auc_rate": auc(score, truth) if two_classes else None,
            "auc_rate_ci95": ci(collected[m]["auc_rate"]),
            "auprc_rate": average_precision(score, truth) if truth.any() else None,
            "auprc_rate_ci95": ci(collected[m]["auprc_rate"]),
            "tradeoff_target_15": [{"estimated_cutoff": c, **binary_table(est >= c, truth)} for c in TRADEOFF_CUTOFFS],
            "other_targets": {f"ahi_{int(c)}": binary_table(est >= c, reference >= c) for c in OTHER_TARGETS},
            "calibration": {
                "line": line,
                "slope_ci95": ci(collected[m]["calibration_slope"]),
                "by_reference_severity": by_severity(est, reference),
                "constant_estimate": calibration_problem(est) == "IAH estimé constant",
                "not_computable": calibration_problem(est),
            },
        }
    return out
