"""Stades sans EEG à Athènes : OSF avec les voies d'une polygraphie, face au temps d'enregistrement, un seul passage.

Mesure principale : erreur absolue de la durée de sommeil par nuit, OSF « polygraphie » (ECG, sangles, débit) adapté
sur 100 nuits du centre, contre le temps d'enregistrement qu'utilise une polygraphie faute de stades.
Plan : docs/plans/Plan stades sans EEG polygraphie Athènes 26-12.md.

    python scripts/evaluate_staging_polygraphy_psgaudio.py --precheck-only   # aucun stade lu
    python scripts/evaluate_staging_polygraphy_psgaudio.py                   # passage unique, après le gel du plan
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_osf_sleepfm import SEED, STAGES, scores  # noqa: E402
from scripts.compare_staging_mesa import night_labels  # noqa: E402
from scripts.compare_tools_psgaudio import (  # noqa: E402
    assemble,
    fit_predict,
    private_output_blocker,
    read_stages,
    split_sha256,
    split_subjects,
)
from scripts.embed_osf_reduced_psgaudio import VARIANTS, code_sha256  # noqa: E402
from scripts.staging_learning_curve_mesa import draw_nights  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.paired_draws import paired_draws_diff  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan stades sans EEG polygraphie Athènes 26-12.md"
FREEZE_HEADING = "## Gel du plan"
MARKER = MARKER_DIR / "stades_polygraphie_athenes_26-12.json"
OUT = ROOT / "results/staging_polygraphy_psgaudio.json"
PRIVATE = ROOT / "prive/resultats/staging_polygraphy_psgaudio.npz"
PUBLISHED = ROOT / "results/tools_comparison_psgaudio.json"  # κ de la polysomnographie complète, 17 décembre
REFERENCE_AHI = ROOT / "prive/resultats/psgaudio_ahi.nights.npz"
REFERENCE_AHI_SHA256 = "143719f44d7d96d488b713a94f28c1aacfc3413261527433fc05968296dfa9fa"
SPLIT_SHA256 = "d21c093ce454bad0cfe3662fdd2f06f517baa842d2b1dc985fc82721b2e2b18a"
CANDIDATE = "polygraphie"
METHODS = ("polygraphie", "ecg", "complet")
REDUCED = ("polygraphie", "ecg")  # calculées par embed_osf_reduced_psgaudio.py ; « complet » = psgaudio_v2
SIZES = {25: (1, 2, 3, 4, 5), 100: (1, 2, 3, 4, 5), 184: (1,)}
PRIMARY_SIZE = 100
MARGIN_MIN = 15.0
N_BOOT = 1000
EPOCH_MIN = 0.5
REM = STAGES.index("rem")
AHI_CLASSES = (5.0, 15.0, 30.0)


def folders(embeddings: Path) -> dict[str, Path]:
    return {"complet": embeddings / "psgaudio_v2", **{v: embeddings / f"psgaudio_{v}" for v in REDUCED}}


def freeze_blocker(text: str, required: list[str]) -> str | None:
    """Une seule section « Gel du plan », qui contient chaque empreinte demandée."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == FREEZE_HEADING]
    if len(starts) != 1:
        return "plan non gelé (section « Gel du plan » absente ou en double)"
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = "\n".join(lines[starts[0] : end])
    missing = [sha for sha in required if sha not in section]
    return f"empreintes absentes de la section « Gel du plan » : {missing}" if missing else None


def manifest_problems(folder: Path, variant: str, subjects: list[str]) -> list[str]:
    """Manifeste du calcul à voies réduites : variante, code actuel, chaque nuit présente et intacte."""
    path = folder / "nuits.json"
    if not path.exists():
        return [f"{variant} : manifeste absent"]
    stored = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if stored.get("variante") != variant or stored.get("voies_gardees") != list(VARIANTS[variant]):
        problems.append(f"{variant} : autre variante")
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
            raise ValueError(f"{method} : fenêtres différentes de psgaudio_v2")
    return {"onset": onsets, "epoch": epochs, "inputs": inputs}


def per_night_minutes(stages: np.ndarray, subjects: np.ndarray, order: list[str], which) -> np.ndarray:
    """Minutes par nuit des fenêtres où `which(stades)` est vrai, dans l'ordre `order`."""
    return np.array([float(which(stages[subjects == s]).sum()) * EPOCH_MIN for s in order])


def paired_mean_ci(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Écart moyen a − b sur les mêmes nuits, IC à 95 % par rééchantillonnage apparié des nuits."""
    gap = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    means = np.array([gap[rng.integers(0, gap.size, gap.size)].mean() for _ in range(n_boot)])
    return {"diff": float(gap.mean()), "ci95": [float(q) for q in np.quantile(means, [0.025, 0.975])]}


def verdict(gap: dict) -> str:
    """Lecture fixée dans le plan (erreur de durée de sommeil, polygraphie − temps d'enregistrement)."""
    if gap["ci95"][1] < 0:
        if -gap["diff"] >= MARGIN_MIN:
            return "la durée de sommeil estimée sans EEG est nettement plus juste que le temps d'enregistrement"
        return "plus juste, mais gain trop faible pour compter en pratique"
    return "aucun gain démontré sur le temps d'enregistrement"


def ahi_class(values: np.ndarray) -> np.ndarray:
    return np.searchsorted(AHI_CLASSES, values, side="right")


def ahi_summary(estimate: np.ndarray, reference: np.ndarray) -> dict:
    error = estimate - reference
    return {
        "median_absolute_error": float(np.median(np.abs(error))),
        "median_bias": float(np.median(error)),
        "correct_class": float((ahi_class(estimate) == ahi_class(reference)).mean()),
        "kappa_quadratic": defined(
            cohen_kappa_score(ahi_class(reference), ahi_class(estimate), labels=range(4), weights="quadratic")
        ),
    }


def defined(value: float) -> float | None:
    """κ indéfini (une seule classe, fréquent à Athènes) : None dans le rapport, jamais NaN."""
    return float(value) if np.isfinite(value) else None


def describe(y: np.ndarray, subjects: np.ndarray, order: list[str], predictions: list[np.ndarray]) -> dict:
    """Stades et durées pour une méthode et une taille : moyenne des tirages."""
    measured = [scores(y, p) for p in predictions]
    true_sleep = per_night_minutes(y, subjects, order, lambda s: s > 0)
    true_rem = per_night_minutes(y, subjects, order, lambda s: s == REM)
    sleep = np.mean([per_night_minutes(p, subjects, order, lambda s: s > 0) for p in predictions], axis=0)
    rem = np.mean([per_night_minutes(p, subjects, order, lambda s: s == REM) for p in predictions], axis=0)
    return {
        "cohen_kappa": [m["cohen_kappa"] for m in measured],
        "macro_f1": [m["macro_f1"] for m in measured],
        "f1_by_stage": {s: float(np.mean([m["f1_by_stage"][s] for m in measured])) for s in STAGES},
        "kappa_sleep_wake": float(np.mean([cohen_kappa_score(y > 0, p > 0) for p in predictions])),
        "sleep_minutes_abs_error": float(np.mean(np.abs(sleep - true_sleep))),
        "sleep_minutes_median_bias": float(np.median(sleep - true_sleep)),
        "rem_minutes_abs_error": float(np.mean(np.abs(rem - true_rem))),
    }


def evaluate(y: np.ndarray, subjects: np.ndarray, fitted: dict, reference: dict, n_boot: int = N_BOOT) -> dict:
    """`fitted[méthode][taille]` : une prédiction par tirage. `reference` : IAH et heures de sommeil par nuit."""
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
    return {"primary": primary, "by_size": by_size, "ahi": ahi_part(order, reference, recording, primary_sleep)}


def ahi_part(order: list[str], reference: dict, recording: np.ndarray, estimated_sleep: np.ndarray) -> dict:
    """IAH par heure d'enregistrement et par heure de sommeil estimée, face à l'IAH de référence (descriptif)."""
    ahi = np.array([reference["reference_ahi"].get(s, np.nan) for s in order])
    sleep_h = np.array([reference["sleep_h"].get(s, np.nan) for s in order])
    keep = np.isfinite(ahi) & np.isfinite(sleep_h) & (estimated_sleep > 0)
    events = ahi[keep] * sleep_h[keep]
    return {
        "nights": int(keep.sum()),
        "excluded": int((~keep).sum()),
        "recording_time": ahi_summary(events / (recording[keep] / 60), ahi[keep]),
        "estimated_sleep": ahi_summary(events / (estimated_sleep[keep] / 60), ahi[keep]),
        "reference_sleep_h_minus_scored_median_min": None,  # rempli par `run`, qui connaît la durée notée
    }


def published_kappa_gap(fitted_kappas: list[float]) -> float | None:
    """Écart maximal avec le κ publié le 17 décembre pour la polysomnographie complète à 100 nuits."""
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))["by_size"]["100"]["methods"]["osf"]["cohen_kappa"]
    if len(published) != len(fitted_kappas):
        return None
    return float(np.abs(np.array(published) - np.array(fitted_kappas)).max())


def precheck(args) -> dict:
    """Tout ce qui se vérifie sans lire un stade."""
    dirs = folders(args.embeddings)
    subjects = sorted(p.stem for p in dirs["complet"].glob("*.npz"))
    split = split_subjects(subjects)
    sha = split_sha256(split)
    problems = [] if sha == SPLIT_SHA256 else [f"découpage différent du 17 décembre : {sha}"]
    for variant in REDUCED:
        problems += manifest_problems(dirs[variant], variant, subjects)
    if not problems:
        for subject in subjects:
            try:
                load_night(dirs, subject)
            except (OSError, ValueError, KeyError) as error:
                problems.append(f"{type(error).__name__} {error}")
    if not REFERENCE_AHI.exists() or file_sha256(REFERENCE_AHI) != REFERENCE_AHI_SHA256:
        problems.append("IAH de référence absent ou modifié")
    if problems:
        raise SystemExit(f"{len(problems)} problème(s) :\n" + "\n".join(problems[:8]))
    manifests = {v: file_sha256(dirs[v] / "nuits.json") for v in REDUCED}
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    blockers = [b for b in [freeze_blocker(text, [sha, *manifests.values()])] if b]
    if uncommitted([PLAN]):
        blockers.append("plan non commité")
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
        "split_sha256": sha,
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
    labels = {s: night_labels(nights[s]["onset"], read_stages(args.annotations / f"{s}.rml")) for s in subjects}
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
    with np.load(REFERENCE_AHI) as stored:
        reference = {
            key: dict(zip(stored["subject"].tolist(), stored[key].tolist(), strict=True))
            for key in ("reference_ahi", "sleep_h")
        }
    results = evaluate(y, groups[0], fitted, reference)
    order = sorted(split["test"])
    scored_sleep = per_night_minutes(y, groups[0], order, lambda s: s > 0)
    sleep_h = np.array([reference["sleep_h"].get(s, np.nan) for s in order])
    results["ahi"]["reference_sleep_h_minus_scored_median_min"] = float(np.nanmedian(sleep_h * 60 - scored_sleep))
    args.private.parent.mkdir(parents=True, exist_ok=True)
    flat = {f"{m}_{size}_{i}": p for m, d in fitted.items() for size, ps in d.items() for i, p in enumerate(ps, 1)}
    np.savez_compressed(args.private, y=y, subject=groups[0], epoch=groups[1], **flat)
    report = {
        "kind": "staging_polygraphy_psgaudio",
        "plan_sha256": file_sha256(PLAN),
        "split_sha256": checked["split_sha256"],
        "manifests_sha256": checked["manifests"],
        "nights": {"adaptation": len(split["adaptation"]), "test": len(split["test"])},
        "test_windows": int(len(y)),
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "variants": {m: list(VARIANTS[m]) for m in METHODS},
        **results,
        "complet_vs_published_kappa_max_gap": published_kappa_gap(
            results["by_size"][str(PRIMARY_SIZE)]["methods"]["complet"]["cohen_kappa"]
        ),
        "cost": cost(dirs, fit_seconds),
        "private_sha256": file_sha256(args.private),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings")
    parser.add_argument("--annotations", type=Path, default=ROOT / "data/raw/psg_audio")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    print(f"Découpage : {len(checked['split']['adaptation'])} + {len(checked['split']['test'])} patients")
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
        "split_sha256": checked["split_sha256"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, args.out):
        report = run(args, checked)
    print(report["primary"]["reading"])


if __name__ == "__main__":
    main()
