"""ODI recalé dans un centre (Athènes) et ODI d'un oxymètre grand public (MESA) — plan du 24 décembre 2026.

Volet A, principal : à Athènes, l'échelle de l'ODI réapprise sur 50 nuits notées du centre, en plis croisés répétés,
contre l'échelle de SHHS-1 appliquée telle quelle. Volet B, principal : sur MESA, la SpO2 lissée sur 16 s et arrondie
au point, comme un oxymètre grand public, contre la SpO2 telle quelle, échelle apprise sur SHHS-1 dans les deux cas.
Volet C, descriptif : temps de calcul par nuit. Un seul passage : marqueur écrit avant tout calcul ; valeurs par nuit
dans `prive/`.

    python scripts/evaluate_odi_local_consumer.py --precheck-only
    python scripts/evaluate_odi_local_consumer.py                   # une seule fois, avec l'accord de Marc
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

from scripts.evaluate_mesa_watch_oximeter import DRAWS, SEED, describe, kappa  # noqa: E402
from scripts.evaluate_nsrr_ahi import subject_number  # noqa: E402
from scripts.evaluate_odi_calibration import apply, fit  # noqa: E402
from scripts.evaluate_wearable_odi import MIN_VALID_S, load_spo2, official_values  # noqa: E402
from scripts.extract_spo2_nsrr import NIGHTS  # noqa: E402
from src.data.ahi import severity  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import odi  # noqa: E402
from src.evaluation import fmt  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan ODI recalé par centre et oxymètre grand public 24-12.md"
NIGHTS_SHA256 = "20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74"
ATHENS = ROOT / "prive/resultats/odi_appris_athenes_dublin_nuits.npz"
ATHENS_SHA256 = "dd2a593f9d983cc0a5d879c50e262c86fc3afe56a8a96e24a64709c235dc4d6d"
SHHS1_COEFFICIENTS = (-0.11611589121481374, 1.1100024777343043)  # A0, passage du 24 décembre (SHHS-1 → MESA)
MARKER = MARKER_DIR / "odi_recale_grand_public_24-12.json"
OUT = ROOT / "results/odi_recale_grand_public.json"
PRIVATE = ROOT / "prive/resultats/odi_recale_grand_public_nuits.npz"
TRAIN, MESA = "shhs1_train", "mesa_test"
LOCAL_SIZES, PRIMARY_SIZE, SPLITS = (10, 25, 50, 100), 50, 20
CONSUMER_WINDOW_S, MARGIN = 16, 0.05
VARIANTS = ("arrondi", "lissage_8s", "lissage_16s", "echantillon_4s", "grand_public")
TIMED_NIGHTS = 20
CODE = (
    "scripts/evaluate_odi_local_consumer.py",
    "scripts/evaluate_odi_calibration.py",
    "scripts/evaluate_mesa_watch_oximeter.py",
    "scripts/evaluate_wearable_odi.py",
    "scripts/extract_spo2_nsrr.py",
    "src/data/ahi.py",
    "src/data/oximetry.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def trailing_mean(spo2: np.ndarray, window: int) -> np.ndarray:
    """Moyenne des `window` dernières secondes, comme un oxymètre ; NaN si moins de la moitié est valide."""
    valid = np.isfinite(spo2)
    kernel = np.ones(window)
    total = np.convolve(np.where(valid, spo2, 0.0), kernel)[: spo2.size]
    count = np.convolve(valid.astype(float), kernel)[: spo2.size]
    return np.where(count >= window / 2, total / np.maximum(count, 1), np.nan)


def sample_and_hold(spo2: np.ndarray, step: int) -> np.ndarray:
    return spo2[np.arange(spo2.size) // step * step]


def degrade(spo2: np.ndarray, variant: str) -> np.ndarray:
    if variant == "arrondi":
        return np.round(spo2)
    if variant == "lissage_8s":
        return trailing_mean(spo2, 8)
    if variant == "lissage_16s":
        return trailing_mean(spo2, CONSUMER_WINDOW_S)
    if variant == "echantillon_4s":
        return sample_and_hold(spo2, 4)
    if variant == "grand_public":
        return np.round(trailing_mean(spo2, CONSUMER_WINDOW_S))
    raise ValueError(variant)


def local_predictions(odi_values: np.ndarray, ahi: np.ndarray, size: int, split: int, intercept_only: bool = False):
    """Chaque nuit estimée une fois par une échelle réapprise sur `size` nuits de l'autre moitié (tirage `split`)."""
    rng = np.random.default_rng(SEED + split)
    order = rng.permutation(len(ahi))
    halves = order[: len(ahi) // 2], order[len(ahi) // 2 :]
    out = np.full(len(ahi), np.nan)
    for train, test in (halves, halves[::-1]):
        chosen = rng.choice(train, size=size, replace=False)
        if intercept_only:
            slope = SHHS1_COEFFICIENTS[1]
            intercept = float(np.mean(np.log1p(ahi[chosen]) - slope * np.log1p(odi_values[chosen])))
            coef = [intercept, slope]
        else:
            coef = fit(odi_values[chosen], ahi[chosen])
        out[test] = apply(coef, odi_values[test])
    return out


def mean_kappa_gap_ci(ahi: np.ndarray, draws: np.ndarray, reference: np.ndarray) -> dict:
    """Écart de κ moyen sur les tirages (draws − reference) et IC à 95 % par bootstrap apparié sur les nuits."""
    rng = np.random.default_rng(SEED)
    gaps = []
    for _ in range(DRAWS):
        pick = rng.integers(len(ahi), size=len(ahi))
        if len(np.unique(severity(ahi[pick]))) > 1:
            base = kappa(ahi[pick], reference[pick])
            gaps.append(np.mean([kappa(ahi[pick], d[pick]) for d in draws]) - base)
    low, high = np.percentile(gaps, [2.5, 97.5])
    gap = float(np.mean([kappa(ahi, d) for d in draws]) - kappa(ahi, reference))
    return {"gap": gap, "ci95": [float(low), float(high)], "valid_draws": len(gaps)}


def paired_gap_ci(ahi: np.ndarray, first: np.ndarray, second: np.ndarray) -> dict:
    return mean_kappa_gap_ci(ahi, first[None, :], second)


def reading_local(ci: list[float]) -> str:
    if ci[0] > 0:
        return "Recaler l'échelle sur 50 nuits notées du centre améliore nettement la classe de sévérité à Athènes"
    if ci[1] < 0:
        return "Le recalage sur 50 nuits du centre dégrade l'estimation à Athènes"
    return "Aucun gain démontré du recalage sur 50 nuits à Athènes"


def reading_consumer(ci: list[float]) -> str:
    if ci[0] > -MARGIN:
        return "L'ODI appris résiste à un oxymètre grand public : perte de κ inférieure à 0,05 sur MESA"
    if ci[1] < -MARGIN:
        return "Un oxymètre grand public fait perdre plus de 0,05 de κ à l'ODI appris sur MESA"
    return "Non concluant : une perte de plus de 0,05 de κ n'est pas exclue avec un oxymètre grand public"


def select(group: str, nights: dict, official: dict, data: Path) -> tuple[list[str], dict]:
    """Mêmes exclusions que le passage SHHS-1 → MESA du 24 décembre."""
    cohort = group.split("_")[0]
    folder, kept, reasons = data / cohort / "spo2", [], []
    for subject in nights[group]:
        path, skipped = folder / f"{subject}.npz", folder / f"{subject}.skipped"
        if path.exists() == skipped.exists():
            raise SystemExit(f"{group} : nuit sans SpO2 extraite, ou extraite et écartée")
        if skipped.exists():
            reasons.append("voie SpO2 illisible")
        elif not np.isfinite(official.get(subject_number(subject), (np.nan,))[0]):
            reasons.append("ahi_a0h3 officiel absent")
        elif np.isfinite(load_spo2(path)).sum() < MIN_VALID_S:
            reasons.append("moins de 4 h de SpO2 valide")
        else:
            kept.append(subject)
    return kept, {r: reasons.count(r) for r in sorted(set(reasons))}


def precheck(args) -> dict:
    """Fichiers, empreintes et exclusions ; aucun ODI."""
    if MARKER.exists() or OUT.exists() or PRIVATE.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if not ignored_by_git(PRIVATE):
        raise SystemExit(f"{PRIVATE} : sortie par nuit dans un chemin suivi par Git")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT)])
    environment = run_environment(ROOT)
    if dirty or environment["code_modified"] is not False:
        raise SystemExit(f"Code ou plan non commités : {dirty or environment['untracked_code']}")
    if file_sha256(NIGHTS) != NIGHTS_SHA256:
        raise SystemExit("Liste de nuits différente de la liste figée")
    if file_sha256(ATHENS) != ATHENS_SHA256:
        raise SystemExit("Nuits d'Athènes différentes de celles du passage du 24 décembre")
    nights = json.loads(NIGHTS.read_text(encoding="utf-8"))
    official = {c: official_values(getattr(args, f"{c}_csv"), c) for c in ("shhs1", "mesa")}
    kept, excluded = {}, {}
    for group in (TRAIN, MESA):
        kept[group], excluded[group] = select(group, nights, official[group.split("_")[0]], args.data)
    with np.load(ATHENS) as data:
        athens = {k: data[f"psgaudio/{k}"] for k in ("reference_ahi", "odi", "learned")}
    return {"kept": kept, "excluded": excluded, "official": official, "athens": athens, "environment": environment}


def local_part(athens: dict) -> tuple[dict, dict]:
    ahi, raw, shhs1 = athens["reference_ahi"], athens["odi"], athens["learned"]
    out, private = {"nights": int(len(ahi)), "shhs1_scale": describe(ahi, shhs1), "raw": describe(ahi, raw)}, {}
    out["sizes"] = {}
    for size in LOCAL_SIZES:
        draws = np.array([local_predictions(raw, ahi, size, s) for s in range(SPLITS)])
        fixed_slope = np.array([local_predictions(raw, ahi, size, s, intercept_only=True) for s in range(SPLITS)])
        private[f"athens/local_{size}"] = draws
        out["sizes"][str(size)] = {
            "kappa_mean": float(np.mean([kappa(ahi, d) for d in draws])),
            "kappa_range": [float(min(kappa(ahi, d) for d in draws)), float(max(kappa(ahi, d) for d in draws))],
            "gap_vs_shhs1_scale": mean_kappa_gap_ci(ahi, draws, shhs1),
            "intercept_only_kappa_mean": float(np.mean([kappa(ahi, d) for d in fixed_slope])),
            "sensitivity_15_mean": float(np.mean([(d[ahi >= 15] >= 15).mean() for d in draws])),
            "median_bias_mean": float(np.mean([np.median(d - ahi) for d in draws])),
        }
    primary = out["sizes"][str(PRIMARY_SIZE)]["gap_vs_shhs1_scale"]
    out["primary"] = {**primary, "reading": reading_local(primary["ci95"])}
    return out, private


def consumer_part(args, checked: dict) -> tuple[dict, dict]:
    train, mesa = checked["kept"][TRAIN], checked["kept"][MESA]
    data = args.data
    train_spo2 = [load_spo2(data / "shhs1/spo2" / f"{s}.npz") for s in train]
    mesa_spo2 = [load_spo2(data / "mesa/spo2" / f"{s}.npz") for s in mesa]
    train_ahi = np.array([checked["official"]["shhs1"][subject_number(s)][0] for s in train])
    mesa_ahi = np.array([checked["official"]["mesa"][subject_number(s)][0] for s in mesa])
    coef = {"telle_quelle": fit(np.array([odi(x) for x in train_spo2]), train_ahi)}
    if not np.allclose(coef["telle_quelle"], SHHS1_COEFFICIENTS, rtol=0, atol=1e-9):
        raise RuntimeError("Échelle SHHS-1 différente de celle du passage du 24 décembre")
    mesa_odi = {"telle_quelle": np.array([odi(x) for x in mesa_spo2])}
    for variant in VARIANTS:
        coef[variant] = fit(np.array([odi(degrade(x, variant)) for x in train_spo2]), train_ahi)
        mesa_odi[variant] = np.array([odi(degrade(x, variant)) for x in mesa_spo2])
    learned = {v: apply(coef[v], mesa_odi[v]) for v in coef}
    out = {
        "nights": int(len(mesa)),
        "coefficients": coef,
        "variants": {
            v: {
                "raw": describe(mesa_ahi, mesa_odi[v]),
                "learned": describe(mesa_ahi, learned[v]),
                "median_odi": float(np.median(mesa_odi[v])),
            }
            for v in coef
        },
        "gaps_vs_as_is": {v: paired_gap_ci(mesa_ahi, learned[v], learned["telle_quelle"]) for v in VARIANTS},
    }
    primary = out["gaps_vs_as_is"]["grand_public"]
    out["primary"] = {**primary, "margin": MARGIN, "reading": reading_consumer(primary["ci95"])}
    private = {"mesa/reference_ahi": mesa_ahi} | {f"mesa/odi_{v}": mesa_odi[v] for v in coef}
    private |= {f"mesa/learned_{v}": learned[v] for v in coef}
    return out, private


def cost_part(args, checked: dict) -> dict:
    """Lecture de la SpO2, ODI et échelle, par nuit ; premières nuits MESA de la liste."""
    seconds = []
    for subject in checked["kept"][MESA][:TIMED_NIGHTS]:
        start = time.perf_counter()
        apply(list(SHHS1_COEFFICIENTS), np.array([odi(load_spo2(args.data / "mesa/spo2" / f"{subject}.npz"))]))
        seconds.append(time.perf_counter() - start)
    return {"nights": len(seconds), "median_s": float(np.median(seconds)), "max_s": float(np.max(seconds))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    data = ROOT / "data/nsrr"
    parser.add_argument("--data", type=Path, default=data)
    parser.add_argument("--shhs1-csv", type=Path, default=data / "shhs1/datasets/shhs1-dataset-0.21.0.csv")
    parser.add_argument("--mesa-csv", type=Path, default=data / "mesa/datasets/mesa-sleep-dataset-0.8.0.csv")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    counts = {g: {"kept": len(checked["kept"][g]), "excluded": checked["excluded"][g]} for g in checked["kept"]}
    counts["athens"] = {"kept": int(len(checked["athens"]["reference_ahi"]))}
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": NIGHTS_SHA256,
        "athens_sha256": ATHENS_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, OUT):
        local, private_local = local_part(checked["athens"])
        consumer, private_consumer = consumer_part(args, checked)
        report = {
            "kind": "odi_local_and_consumer",
            **state,
            "nights": counts,
            "local_recalibration_athens": local,
            "consumer_oximeter_mesa": consumer,
            "cost_per_night": cost_part(args, checked),
            "environment": checked["environment"],
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(PRIVATE, **private_local, **private_consumer, mesa_subject=np.array(checked["kept"][MESA]))
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    for name, part in (("Athènes, recalage 50 nuits", local), ("MESA, grand public", consumer)):
        p = part["primary"]
        print(f"{name} : {fmt(p['gap'])} [{fmt(p['ci95'][0])} ; {fmt(p['ci95'][1])}] : {p['reading']}")


if __name__ == "__main__":
    main()
