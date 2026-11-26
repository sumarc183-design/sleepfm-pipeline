"""Courbe d'apprentissage de la sonde BiGRU de stadification sur MESA (plan du 26 novembre 2026).

Combien de nuits annotées faut-il pour réapprendre la sonde d'un centre ? Mêmes 500 nuits de test et
mêmes réglages que le passage du 26-11 ; seules changent les nuits d'apprentissage (50 à 800, tirées
au sort parmi les 1 556). Analyse descriptive : les nuits de test ont déjà été évaluées.
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_osf_sleepfm import SEED, scores  # noqa: E402
from scripts.compare_staging_mesa import load_split, mesa_labels, mesa_part  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.linear_probe import predict_labels, train_probe  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

PLAN = ROOT / "docs/plans/Plan courbe d'apprentissage sonde MESA 26-11.md"
REFERENCE = ROOT / "results/staging_mesa.json"
OUT = ROOT / "results/staging_learning_curve_mesa.json"
SIZES = (50, 100, 200, 400, 800)
DRAWS = {50: (1, 2, 3), 100: (1, 2, 3), 200: (1, 2, 3), 400: (1, 2, 3), 800: (1,)}
MODELS = ("osf", "sleepfm")
MARGIN = 0.02


def draw_nights(train: list[str], size: int, seed: int) -> list[str]:
    """Tirage sans remise sur les identifiants triés : ne dépend d'aucune donnée."""
    if not 0 < size <= len(train):
        raise ValueError("Taille de tirage invalide")
    ordered = np.array(sorted(train))
    return sorted(np.random.default_rng(seed).choice(ordered, size=size, replace=False).tolist())


def sufficient_size(kappas: dict[int, list[float]], reference: float, margin: float = MARGIN) -> int | None:
    """Lecture fixée dans le plan : plus petite taille dont tous les tirages atteignent référence − marge."""
    for size in sorted(kappas):
        if kappas[size] and min(kappas[size]) >= reference - margin:
            return size
    return None


def summary(values: list[float]) -> dict:
    return {"min": float(np.min(values)), "median": float(np.median(values)), "max": float(np.max(values))}


def reference_kappas(path: Path = REFERENCE) -> dict[str, float]:
    models = json.loads(path.read_text(encoding="utf-8"))["models"]
    return {model: float(models[f"{model}/sequence"]["cohen_kappa"]) for model in MODELS}


def run(args) -> dict:
    if args.out.exists():
        raise ValueError("Sortie existante : aucun résultat n'est écrasé")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        raise ValueError("Code non commité : commiter avant le calcul")
    split = load_split()
    reference = reference_kappas()
    labels, _ = mesa_labels(split["train"] + split["test"], args.embeddings, args.annotations_dir, args.xml_pattern)
    draws = {(size, seed): draw_nights(split["train"], size, seed) for size in SIZES for seed in DRAWS[size]}
    results = {model: [] for model in MODELS}
    total, done, began = len(draws) * len(MODELS), 0, time.perf_counter()
    for model in MODELS:
        X_test, y_test, g_test = mesa_part(split["test"], labels, args.embeddings, model)
        for (size, seed), nights in draws.items():
            start = time.perf_counter()
            X, y, groups = mesa_part(nights, labels, args.embeddings, model)
            probe = train_probe("sequence", X, y, seed=SEED, groups=groups)
            del X, y, groups
            measured = scores(y_test, predict_labels(probe, X_test, g_test))
            del probe
            gc.collect()
            results[model].append(
                {
                    "size": size,
                    "seed": seed,
                    "cohen_kappa": measured["cohen_kappa"],
                    "macro_f1": measured["macro_f1"],
                    "seconds": round(time.perf_counter() - start, 1),
                }
            )
            done += 1
            elapsed = time.perf_counter() - began
            print(
                f"{model}, {size} nuits, tirage {seed} : κ {measured['cohen_kappa']:.3f} "
                f"({results[model][-1]['seconds']:.0f} s ; {done}/{total} ; écoulé {elapsed / 60:.0f} min)",
                flush=True,
            )
        del X_test, y_test, g_test
        gc.collect()
    curves = {}
    for model in MODELS:
        kappas = {size: [r["cohen_kappa"] for r in results[model] if r["size"] == size] for size in SIZES}
        curves[model] = {
            "reference_kappa_1556": reference[model],
            "by_size": {
                str(size): {
                    "kappa": summary(kappas[size]),
                    "gap_to_reference_median": float(np.median(kappas[size]) - reference[model]),
                    "draws": len(kappas[size]),
                }
                for size in SIZES
            },
            "sufficient_size": sufficient_size(kappas, reference[model]),
        }
    report = {
        "kind": "staging_learning_curve_mesa",
        "plan_sha256": file_sha256(PLAN),
        "reference_sha256": file_sha256(REFERENCE),
        "test_nights": len(split["test"]),
        "probe": "sequence (BiGRU), graine 42",
        "margin": MARGIN,
        "reading": "taille suffisante = plus petite taille dont tous les tirages atteignent κ de référence − 0,02",
        "curves": curves,
        "runs": results,
        "environment": environment,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.out, report)
    for model in MODELS:
        print(f"{model} : taille suffisante {curves[model]['sufficient_size'] or 'plus de 800 nuits'}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/nsrr_mesa")
    parser.add_argument("--annotations-dir", type=Path, default=ROOT / "data/nsrr/mesa/annotations-events-nsrr")
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Analyse arrêtée : {exc}\n")


if __name__ == "__main__":
    main()
