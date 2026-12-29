"""Stades sans EEG sur MESA : OSF avec les voies d'une polygraphie, face au temps d'enregistrement, un seul passage.

Réplique de l'étude d'Athènes (même sonde, mêmes tailles, même mesure, même marge) sur 300 nuits MESA : 100 de test
tirées dans le test du 25 novembre, 200 d'adaptation tirées dans son apprentissage.
Plan : docs/plans/Plan stades sans EEG polygraphie MESA 28-12.md.

    python scripts/evaluate_staging_polygraphy_mesa.py --precheck-only   # aucun stade lu
    python scripts/evaluate_staging_polygraphy_mesa.py                   # passage unique, après le gel du plan
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_osf_sleepfm import SEED  # noqa: E402
from scripts.compare_staging_mesa import AHI_COLUMN, night_labels, official_ahi  # noqa: E402
from scripts.compare_tools_psgaudio import assemble, fit_predict, private_output_blocker  # noqa: E402
from scripts.embed_osf_reduced_mesa import code_sha256  # noqa: E402
from scripts.embed_osf_reduced_psgaudio import VARIANTS  # noqa: E402
from scripts.evaluate_staging_polygraphy_psgaudio import (  # noqa: E402
    ahi_summary,
    describe,
    freeze_blocker,
    paired_mean_ci,
    per_night_minutes,
)
from scripts.staging_learning_curve_mesa import draw_nights  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import parse_nsrr_xml  # noqa: E402
from src.models.paired_draws import paired_draws_diff  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan stades sans EEG polygraphie MESA 28-12.md"
NIGHTS = ROOT / "configs/mesa_staging_reduced.json"
MARKER = MARKER_DIR / "stades_polygraphie_mesa_28-12.json"
OUT = ROOT / "results/staging_polygraphy_mesa.json"
PRIVATE = ROOT / "prive/resultats/staging_polygraphy_mesa.npz"
CANDIDATE = "polygraphie"
METHODS = ("polygraphie", "ecg", "complet")
REDUCED = ("polygraphie", "ecg")  # calculées par embed_osf_reduced_mesa.py ; « complet » = nsrr_mesa (X_osf)
SIZES = {25: (1, 2, 3, 4, 5), 100: (1, 2, 3, 4, 5), 200: (1,)}
PRIMARY_SIZE = 100
MARGIN_MIN = 15.0
N_BOOT = 1000
N_TEST, N_ADAPTATION = 100, 200


def folders(embeddings: Path) -> dict[str, Path]:
    return {"complet": embeddings / "nsrr_mesa", **{v: embeddings / f"mesa_{v}" for v in REDUCED}}


def read_nights(path: Path = NIGHTS) -> dict[str, list[str]]:
    stored = json.loads(path.read_text(encoding="utf-8"))
    test, adaptation = sorted(stored["test"]), sorted(stored["adaptation"])
    if len(test) != N_TEST or len(adaptation) != N_ADAPTATION or set(test) & set(adaptation):
        raise SystemExit("Liste des nuits MESA incohérente (100 de test, 200 d'adaptation, aucune en commun)")
    return {"test": test, "adaptation": adaptation}


def manifest_problems(folder: Path, variant: str, subjects: list[str], nights_sha: str) -> list[str]:
    """Manifeste du calcul à voies réduites : variante, nuits, code actuel, chaque nuit présente et intacte."""
    path = folder / "nuits.json"
    if not path.exists():
        return [f"{variant} : manifeste absent"]
    stored = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if stored.get("variante") != variant or stored.get("voies_gardees") != list(VARIANTS[variant]):
        problems.append(f"{variant} : autre variante")
    if stored.get("nuits_sha256") != nights_sha:
        problems.append(f"{variant} : autre liste de nuits")
    if stored.get("code_sha256") != code_sha256():
        problems.append(f"{variant} : calculé avec un autre code")
    if stored.get("refus"):
        problems.append(f"{variant} : {len(stored['refus'])} nuit(s) refusée(s)")
    nights = stored.get("nuits", {})
    absent = [s for s in subjects if s not in nights]
    if absent:
        problems.append(f"{variant} : {len(absent)} nuit(s) absente(s)")
    altered = [s for s in subjects if s in nights and nights[s].get("cache_sha256") != file_sha256(folder / f"{s}.npz")]
    if altered:
        problems.append(f"{variant} : {len(altered)} cache(s) modifié(s)")
    return problems


def load_night(dirs: dict[str, Path], subject: str) -> dict:
    """Représentations des trois variantes d'une nuit, sur les mêmes fenêtres ; aucun stade."""
    inputs, onsets = {}, None
    for method in METHODS:
        with np.load(dirs[method] / f"{subject}.npz") as stored:
            onset, epoch = stored["onset_s"], stored["epoch_idx"]
            inputs[method] = stored["X_osf"].astype(np.float32)
        if onsets is None:
            onsets, epochs = onset, epoch
        elif not (np.array_equal(onset, onsets) and np.array_equal(epoch, epochs)):
            raise ValueError(f"{method} : fenêtres différentes de nsrr_mesa")
    return {"onset": onsets, "epoch": epochs, "inputs": inputs}


def verdict(gap: dict) -> str:
    """Lecture fixée dans le plan (erreur de durée de sommeil, polygraphie − temps d'enregistrement)."""
    if gap["ci95"][1] < 0:
        if -gap["diff"] >= MARGIN_MIN:
            return (
                "la durée de sommeil estimée sans EEG est nettement plus juste que le temps d'enregistrement, sur MESA"
            )
        return "plus juste, mais gain trop faible pour compter en pratique"
    return "aucun gain démontré sur le temps d'enregistrement, sur MESA"


def evaluate(y: np.ndarray, subjects: np.ndarray, fitted: dict, ahi: dict, n_boot: int = N_BOOT) -> dict:
    """`fitted[méthode][taille]` : une prédiction par tirage. `ahi` : `ahi_a0h3` par nuit (descriptif)."""
    order = sorted(set(subjects.tolist()))
    true_sleep = per_night_minutes(y, subjects, order, lambda s: s > 0)
    recording = per_night_minutes(y, subjects, order, lambda s: s >= 0)
    by_size = {}
    for size in SIZES:
        by_size[str(size)] = {
            "methods": {m: describe(y, subjects, order, fitted[m][size]) for m in METHODS},
            "kappa_minus_complet": {
                m: paired_draws_diff(y, fitted[m][size], fitted["complet"][size], subjects, n_boot=n_boot, seed=SEED)
                for m in REDUCED
            },
        }
    primary_sleep = np.mean(
        [per_night_minutes(p, subjects, order, lambda s: s > 0) for p in fitted[CANDIDATE][PRIMARY_SIZE]], axis=0
    )
    gap = paired_mean_ci(np.abs(primary_sleep - true_sleep), np.abs(recording - true_sleep), n_boot=n_boot)
    primary = {
        "nights": len(order),
        "adaptation_nights": PRIMARY_SIZE,
        "polygraphy_abs_error_min": float(np.mean(np.abs(primary_sleep - true_sleep))),
        "recording_time_abs_error_min": float(np.mean(np.abs(recording - true_sleep))),
        "gap_min": gap,
        "margin_min": MARGIN_MIN,
        "reading": verdict(gap),
    }
    return {"primary": primary, "by_size": by_size, "ahi": ahi_part(order, ahi, true_sleep, recording, primary_sleep)}


def ahi_part(order, ahi: dict, true_sleep, recording, estimated_sleep) -> dict:
    """Événements = `ahi_a0h3` × heures de sommeil notées ; IAH par heure d'enregistrement ou de sommeil estimée."""
    reference = np.array([ahi.get(s, np.nan) for s in order])
    keep = np.isfinite(reference) & (estimated_sleep > 0) & (true_sleep > 0)
    events = reference[keep] * true_sleep[keep] / 60
    return {
        "column": AHI_COLUMN,
        "nights": int(keep.sum()),
        "excluded": int((~keep).sum()),
        "recording_time": ahi_summary(events / (recording[keep] / 60), reference[keep]),
        "estimated_sleep": ahi_summary(events / (estimated_sleep[keep] / 60), reference[keep]),
    }


def precheck(args) -> dict:
    """Tout ce qui se vérifie sans lire un stade."""
    dirs = folders(args.embeddings)
    split = read_nights(args.nights)
    nights_sha = file_sha256(args.nights)
    subjects = split["adaptation"] + split["test"]
    problems = []
    for variant in REDUCED:
        problems += manifest_problems(dirs[variant], variant, subjects, nights_sha)
    missing = [s for s in subjects if not (args.annotations / f"{s}-nsrr.xml").exists()]
    if missing:
        problems.append(f"{len(missing)} annotation(s) absente(s)")
    if not problems:
        for subject in subjects:
            try:
                load_night(dirs, subject)
            except (OSError, ValueError, KeyError) as error:
                problems.append(f"{type(error).__name__} {error}")
    if problems:
        raise SystemExit(f"{len(problems)} problème(s) :\n" + "\n".join(problems[:8]))
    manifests = {v: file_sha256(dirs[v] / "nuits.json") for v in REDUCED}
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    blockers = [b for b in [freeze_blocker(text, [nights_sha, *manifests.values()])] if b]
    if uncommitted([PLAN, args.nights]):
        blockers.append("plan ou liste des nuits non commités")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        blockers.append("code non commité")
    if MARKER.exists() or args.out.exists():
        blockers.append("passage déjà fait ou commencé")
    blocker = private_output_blocker(args.private, [args.out, MARKER])
    if blocker:
        blockers.append(blocker)
    return {
        "split": split,
        "nights_sha256": nights_sha,
        "manifests": manifests,
        "dirs": dirs,
        "environment": environment,
        "blockers": blockers,
    }


def cost(dirs: dict[str, Path], fit_seconds: dict) -> dict:
    def summary(values) -> dict:
        values = np.asarray(list(values), float)
        return {"median": round(float(np.median(values)), 1), "max": round(float(values.max()), 1)}

    per_night = {}
    for variant in REDUCED:
        stored = json.loads((dirs[variant] / "nuits.json").read_text(encoding="utf-8"))
        per_night[variant] = summary(n["secondes"] for n in stored["nuits"].values())
    return {
        "representations_per_night_s": per_night,
        "probe_per_fit_s": {m: {str(n): summary(v) for n, v in d.items()} for m, d in fit_seconds.items()},
    }


def run(args, checked: dict) -> dict:
    split, dirs = checked["split"], checked["dirs"]
    subjects = split["adaptation"] + split["test"]
    nights = {s: load_night(dirs, s) for s in subjects}
    labels = {s: night_labels(nights[s]["onset"], parse_nsrr_xml(args.annotations / f"{s}-nsrr.xml")) for s in subjects}
    excluded = {"no_scored_window": sum(not (labels[s] >= 0).any() for s in subjects)}
    tests = {m: assemble(nights, labels, split["test"], m) for m in METHODS}
    _, y, groups = tests[CANDIDATE]
    fitted = {m: {size: [] for size in SIZES} for m in METHODS}
    fit_seconds = {m: {size: [] for size in SIZES} for m in METHODS}
    began = time.perf_counter()
    for size, seeds in SIZES.items():
        for seed in seeds:
            drawn = draw_nights(split["adaptation"], size, seed)
            for method in METHODS:
                start = time.perf_counter()
                fitted[method][size].append(fit_predict(method, assemble(nights, labels, drawn, method), tests[method]))
                fit_seconds[method][size].append(time.perf_counter() - start)
        print(f"{size} nuits : terminé ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
    order = sorted(set(groups[0].tolist()))
    ahi = dict(zip(order, official_ahi(args.dataset, np.array(order)).tolist(), strict=True))
    results = evaluate(y, groups[0], fitted, ahi)
    args.private.parent.mkdir(parents=True, exist_ok=True)
    flat = {f"{m}_{size}_{i}": p for m, d in fitted.items() for size, ps in d.items() for i, p in enumerate(ps, 1)}
    np.savez_compressed(args.private, y=y, subject=groups[0], epoch=groups[1], **flat)
    report = {
        "kind": "staging_polygraphy_mesa",
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": checked["nights_sha256"],
        "manifests_sha256": checked["manifests"],
        "nights": {"adaptation": len(split["adaptation"]), "test": len(split["test"])},
        "excluded": excluded,
        "test_windows": int(len(y)),
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "variants": {m: list(VARIANTS[m]) for m in METHODS},
        **results,
        "cost": cost(dirs, fit_seconds),
        "private_sha256": file_sha256(args.private),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings")
    parser.add_argument("--nights", type=Path, default=NIGHTS)
    parser.add_argument("--annotations", type=Path, default=ROOT / "data/nsrr/mesa/annotations-events-nsrr")
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    print(f"Nuits : {len(checked['split']['adaptation'])} d'adaptation + {len(checked['split']['test'])} de test")
    print(f"Liste des nuits : {checked['nights_sha256']}")
    for variant, sha in checked["manifests"].items():
        print(f"Manifeste {variant} : {sha}")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun stade lu.")
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": checked["nights_sha256"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, args.out):
        report = run(args, checked)
    print(report["primary"]["reading"])


if __name__ == "__main__":
    main()
