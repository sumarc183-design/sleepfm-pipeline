"""Écart apparié entre deux méthodes quand l'une (ou les deux) a été apprise sur plusieurs tirages de nuits."""

from __future__ import annotations

import numpy as np

from src.models.linear_probe import (
    _draw_counts,
    _kappa_from_confusion,
    _macro_f1_from_confusion,
    _subject_confusions,
)

METRICS = {"cohen_kappa": _kappa_from_confusion, "macro_f1": _macro_f1_from_confusion}


def paired_draws_diff(
    y_true: np.ndarray,
    candidate: list[np.ndarray],
    reference: list[np.ndarray],
    subjects: np.ndarray,
    n_boot: int = 1000,
    seed: int = 42,
) -> dict:
    """Moyenne sur les tirages (candidat − référence), IC à 95 % par bootstrap des patients de test.

    La métrique est calculée tirage par tirage puis moyennée : ce n'est pas un vote entre tirages. Chaque
    rééchantillon prend les mêmes patients pour toutes les prédictions. `reference` contient une seule
    prédiction (outil non adapté) ou autant que `candidate`, apprises sur les mêmes nuits.
    """
    if not candidate or len(reference) not in (1, len(candidate)):
        raise ValueError("Nombre de tirages incohérent entre les deux méthodes")
    unique, confusions = _subject_confusions(y_true, [*candidate, *reference], subjects)
    stacked = np.stack(confusions, axis=1)  # (patients, prédictions, stades, stades)
    n = len(candidate)

    def gaps(counts: np.ndarray) -> dict[str, float]:
        total = np.tensordot(counts, stacked, axes=1)
        values = {name: np.array([metric(cm) for cm in total]) for name, metric in METRICS.items()}
        return {name: float(v[:n].mean() - v[n:].mean()) for name, v in values.items()}

    rng = np.random.default_rng(seed)
    draws = [gaps(_draw_counts(rng, unique)) for _ in range(n_boot)]
    full = gaps(np.ones(len(unique), dtype=int))
    result = {
        name: {
            "diff": full[name],
            "ci95": [float(np.percentile([d[name] for d in draws], q)) for q in (2.5, 97.5)],
        }
        for name in METRICS
    }
    return result | {"n_boot": n_boot, "n_subjects": len(unique), "n_draws": n}
