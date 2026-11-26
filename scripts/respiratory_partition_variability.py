"""Fenêtres respiratoires : variabilité de l'écart OSF - SleepFM selon les nuits de validation.

Plan du 25 novembre 2026. Seul change le tirage des 40 nuits de validation parmi les 400 nuits
d'apprentissage (graines 42, 1, 2, 3, 4). Test, labels, embeddings, sonde, règle de seuil et
bootstrap sont ceux du 12 novembre. La graine 42 recalculée ici sert de référence (décision du
tuteur, 26-11) ; son écart avec le résultat publié est rapporté.
Analyse descriptive sur PhysioNet 2018 : aucune donnée NSRR, aucun des 494 sujets de confirmation.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_respiratory_osf import load_osf_partition, paired_ap  # noqa: E402
from scripts.respiratory_baseline import (  # noqa: E402
    binary_metrics,
    load_partition,
    partition_subjects,
    select_threshold,
)
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

SEEDS = (42, 1, 2, 3, 4)
PUBLISHED_SEED = 42
TOLERANCE = 1e-9
PLAN = ROOT / "docs/plans/Plan variabilité partition respiratoire SleepFM OSF 25-11.md"
OUT = ROOT / "results/respiratory_partition_variability.json"
CODE = (
    "scripts/respiratory_partition_variability.py",
    "scripts/compare_respiratory_osf.py",
    "scripts/respiratory_baseline.py",
)


def partition_with_seed(split: dict, seed: int) -> dict[str, list[str]]:
    """Même règle que ``partition_subjects``, seule la graine du tirage change."""
    reference = partition_subjects(split)
    train = np.array(sorted(split["train"]))
    shuffled = np.random.default_rng(seed).permutation(train)
    n_val = len(reference["validation"])
    parts = {
        "fit": sorted(shuffled[n_val:].tolist()),
        "validation": sorted(shuffled[:n_val].tolist()),
        "test": reference["test"],
    }
    if seed == PUBLISHED_SEED and parts != reference:
        raise ValueError("La graine 42 ne redonne pas la partition publiée")
    return parts


def summary(values: list[float]) -> dict:
    return {"min": float(np.min(values)), "median": float(np.median(values)), "max": float(np.max(values))}


def reading(cis: list[list[float]]) -> str:
    """Lecture fixée dans le plan : même signe et IC qui exclut 0 sur tous les tirages."""
    if all(low > 0 for low, _ in cis) or all(high < 0 for _, high in cis):
        return "stable vis-à-vis de la partition"
    return "sensible à la partition"


def fit_and_threshold(loader, parts: dict) -> tuple[LogisticRegression, float, bool]:
    model = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    X, y, _ = loader(parts["fit"])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        model.fit(X, y)
    del X, y
    X, y, _ = loader(parts["validation"])
    threshold = select_threshold(y, model.predict_proba(X)[:, 1])
    converged = not any(issubclass(w.category, ConvergenceWarning) for w in caught)
    return model, threshold, converged


def compare_published(seed_result: dict, published: dict) -> dict:
    """Décision du tuteur (26-11) : la graine 42 recalculée sur cette machine sert de référence.

    L'écart avec le résultat du 12-11 (autre machine, autre numpy) est rapporté, pas bloquant.
    """
    gaps = {
        name: {
            "threshold": seed_result["thresholds"][name] - published["thresholds"][name],
            **{
                k: seed_result["metrics"][name][k] - published["metrics"][name][k]
                for k in ("average_precision", "sensitivity", "precision")
            },
        }
        for name in ("sleepfm", "osf")
    }
    gaps["difference_osf_minus_sleepfm"] = (
        seed_result["difference_osf_minus_sleepfm"] - published["primary"]["difference_osf_minus_sleepfm"]
    )
    values = [v for name in ("sleepfm", "osf") for v in gaps[name].values()] + [gaps["difference_osf_minus_sleepfm"]]
    gaps["identical"] = all(abs(v) <= TOLERANCE for v in values)
    return gaps


def run(args) -> dict:
    if args.out.exists():
        raise ValueError("Sortie existante : aucun résultat n'est écrasé")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        raise ValueError("Code non commité : commiter avant le calcul")
    split = json.loads(args.split_file.read_text(encoding="utf-8"))
    published = json.loads(args.published.read_text(encoding="utf-8"))
    if published.get("status") != "terminé":
        raise ValueError("Comparaison du 12 novembre non terminée")
    loaders = {
        "sleepfm": lambda s: load_partition(s, args.sleepfm_dir, args.labels_dir),
        "osf": lambda s: load_osf_partition(s, args.osf_dir, args.labels_dir),
    }
    partitions = {seed: partition_with_seed(split, seed) for seed in SEEDS}
    test = partitions[PUBLISHED_SEED]["test"]
    probabilities = {seed: {} for seed in SEEDS}
    fits = {seed: {"thresholds": {}, "converged": {}} for seed in SEEDS}
    y_test = groups = None
    for name, loader in loaders.items():
        X_test, y_model, groups_model = loader(test)
        if y_test is None:
            y_test, groups = y_model, groups_model
        elif not (np.array_equal(y_test, y_model) and all(map(np.array_equal, groups, groups_model))):
            raise ValueError("Fenêtres de test différentes entre SleepFM et OSF")
        for seed in SEEDS:
            model, threshold, converged = fit_and_threshold(loader, partitions[seed])
            probabilities[seed][name] = model.predict_proba(X_test)[:, 1]
            fits[seed]["thresholds"][name] = threshold
            fits[seed]["converged"][name] = converged
            print(f"{name}, graine {seed} : seuil {threshold:.4f}", flush=True)
        del X_test
    draws = []
    for seed in SEEDS:
        p = probabilities[seed]
        primary = paired_ap(y_test, p["sleepfm"], p["osf"], groups[0])
        metrics = {name: binary_metrics(y_test, p[name], fits[seed]["thresholds"][name]) for name in p}
        result = {
            "seed": seed,
            "validation_subjects": len(partitions[seed]["validation"]),
            "validation_overlap_with_published": len(
                set(partitions[seed]["validation"]) & set(partitions[PUBLISHED_SEED]["validation"])
            ),
            "difference_osf_minus_sleepfm": primary["difference_osf_minus_sleepfm"],
            "ci95": primary["ci95"],
            "thresholds": fits[seed]["thresholds"],
            "converged": fits[seed]["converged"],
            "metrics": {
                name: {k: m[k] for k in ("average_precision", "sensitivity", "precision", "f1")}
                for name, m in metrics.items()
            },
        }
        if seed == PUBLISHED_SEED:
            reproduction = compare_published(result, published)
        draws.append(result)
        print(f"Graine {seed} : écart {result['difference_osf_minus_sleepfm']:+.4f} {result['ci95']}", flush=True)
    cis = [d["ci95"] for d in draws]
    report = {
        "kind": "respiratory_partition_variability",
        "plan_sha256": file_sha256(args.plan),
        "published_sha256": file_sha256(args.published),
        "split_sha256": file_sha256(args.split_file),
        "seeds": list(SEEDS),
        "reference": "graine 42 recalculée sur cette machine (décision du tuteur, 26-11)",
        "recomputed_minus_published_seed_42": reproduction,
        "test_epochs": int(len(y_test)),
        "test_subjects": len(test),
        "draws": draws,
        "summary": {
            "difference_osf_minus_sleepfm": summary([d["difference_osf_minus_sleepfm"] for d in draws]),
            **{
                f"{key}_{name}": summary(
                    [d[group][name] if group == "thresholds" else d[group][name][key] for d in draws]
                )
                for name in ("sleepfm", "osf")
                for key, group in (
                    ("threshold", "thresholds"),
                    ("average_precision", "metrics"),
                    ("sensitivity", "metrics"),
                    ("precision", "metrics"),
                )
            },
            "ci_excludes_zero": sum(low > 0 or high < 0 for low, high in cis),
        },
        "reading": reading(cis),
        "code_files": {name: file_sha256(ROOT / name) for name in CODE},
        "environment": environment,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.out, report)
    print(f"Lecture : {report['reading']} ({report['summary']['ci_excludes_zero']}/5 IC excluent 0)")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--published", type=Path, default=ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json"
    )
    parser.add_argument("--sleepfm-dir", type=Path, default=ROOT / "embeddings/physionet2018_v2")
    parser.add_argument("--osf-dir", type=Path, default=ROOT / "embeddings/physionet2018_osf")
    parser.add_argument("--labels-dir", type=Path, default=ROOT / "data/respiratory_labels")
    parser.add_argument("--split-file", type=Path, default=ROOT / "configs/split_physionet2018.json")
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Analyse arrêtée : {exc}\n")


if __name__ == "__main__":
    main()
