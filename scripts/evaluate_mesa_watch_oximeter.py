"""Montre actimètre et oxymètre de doigt sur MESA (plan du 24 décembre 2026).

Les 499 nuits de test MESA du 7 décembre : ODI rapporté au temps d'enregistrement (oxymètre seul) ou au sommeil
selon la montre (algorithme du fabricant, colonne `wake`). Principal : écart de κ pondéré quadratique des classes
de sévérité entre M (oxymètre + montre) et C (oxymètre seul), appris en validation croisée à 5 blocs. Un seul
passage : marqueur écrit avant tout ODI ; valeurs par nuit dans `prive/`, aucun identifiant dans `results/`.

    python scripts/evaluate_mesa_watch_oximeter.py --precheck-only
    python scripts/evaluate_mesa_watch_oximeter.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_nsrr_ahi import official_reference, subject_number  # noqa: E402
from scripts.evaluate_wearable_odi import SCENARIOS, load_spo2, night_rng  # noqa: E402
from scripts.extract_spo2_nsrr import NIGHTS  # noqa: E402
from src.data.ahi import AHI_CUTOFF, severity  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import degrade, desaturations  # noqa: E402
from src.evaluation import auc_or_none, fmt  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan montre et oxymètre MESA 24-12.md"
NIGHTS_SHA256 = "20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74"
MARKER = MARKER_DIR / "montre_oxymetre_mesa_24-12.json"
OUT = ROOT / "results/montre_oxymetre_mesa.json"
PRIVATE = ROOT / "prive/resultats/montre_oxymetre_mesa_nuits.npz"
GROUP = "mesa_test"
REFERENCE = "ahi_a0h3"
PSG_SLEEP = "slpprdp5"
EPOCH_S = 30
MIN_USED_S = 4 * 3600
MIN_SLEEP_S = 3600
SEED, FOLDS, DRAWS = 42, 5, 2000
DEGRADED = "A2"
METHODS = ("E1", "E2", "C", "M")
CODE = (
    "scripts/evaluate_mesa_watch_oximeter.py",
    "scripts/evaluate_wearable_odi.py",
    "scripts/extract_spo2_nsrr.py",
    "scripts/evaluate_nsrr_ahi.py",
    "src/data/ahi.py",
    "src/data/oximetry.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def read_overlap(path: Path) -> dict[int, int]:
    """{mesaid: ligne de l'actimètre au début de la polysomnographie}."""
    with path.open(newline="", encoding="utf-8") as handle:
        return {int(row["mesaid"]): int(row["line"]) for row in csv.DictReader(handle) if row["line"].strip()}


def watch_seconds(path: Path, start_line: int, seconds: int) -> tuple[np.ndarray, np.ndarray]:
    """(portée avec un état renseigné, sommeil) seconde par seconde, sur la durée de la SpO2.

    Seconde t -> époque `start_line + t // 30` ; époque absente du fichier = montre non lue.
    """
    worn_by_line, sleep_by_line = {}, {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            wake = row["wake"].strip()
            ok = row["offwrist"].strip() == "0" and wake in ("0", "1", "0.0", "1.0")
            worn_by_line[int(row["line"])] = ok
            sleep_by_line[int(row["line"])] = ok and float(wake) == 0
    lines = start_line + np.arange(seconds) // EPOCH_S
    worn = np.array([worn_by_line.get(int(x), False) for x in lines], bool)
    sleep = np.array([sleep_by_line.get(int(x), False) for x in lines], bool)
    return worn, sleep


def night_values(spo2: np.ndarray, worn: np.ndarray, sleep: np.ndarray) -> dict[str, float]:
    """ODI sur les secondes où la SpO2 est valide et la montre portée ; NaN sans sommeil."""
    used = np.isfinite(spo2) & worn
    signal = np.where(used, spo2, np.nan)
    events = desaturations(signal)
    starts = events[:, 0].astype(int) if len(events) else np.array([], int)
    hours, sleep_hours = used.sum() / 3600, (used & sleep).sum() / 3600
    in_sleep = int(sleep[starts].sum()) if len(starts) else 0
    return {
        "odi_enreg": len(starts) / hours if hours else np.nan,
        "odi_sommeil": in_sleep / sleep_hours if sleep_hours else np.nan,
        "part_sommeil": sleep_hours / hours if hours else np.nan,
        "sommeil_montre_min": sleep_hours * 60,
    }


def folds(n: int) -> np.ndarray:
    order = np.random.default_rng(SEED).permutation(n)
    out = np.empty(n, int)
    out[order] = np.arange(n) % FOLDS
    return out


def features(table: dict, method: str) -> np.ndarray:
    columns = [np.log1p(table["odi_enreg"])]
    if method == "M":
        columns += [np.log1p(table["odi_sommeil"]), table["part_sommeil"]]
    return np.column_stack([np.ones(len(columns[0])), *columns])


def cross_fitted(table: dict, method: str, fold: np.ndarray) -> np.ndarray:
    """IAH estimé par une régression linéaire de log(1 + IAH) apprise sans la nuit (validation croisée)."""
    x, y = features(table, method), np.log1p(table[REFERENCE])
    out = np.empty(len(y))
    for k in range(FOLDS):
        train = fold != k
        coef = np.linalg.lstsq(x[train], y[train], rcond=None)[0]
        out[~train] = x[~train] @ coef
    return np.maximum(np.expm1(out), 0.0)


def estimates(table: dict, fold: np.ndarray) -> dict[str, np.ndarray]:
    return {
        "E1": table["odi_enreg"],
        "E2": table["odi_sommeil"],
        "C": cross_fitted(table, "C", fold),
        "M": cross_fitted(table, "M", fold),
    }


def kappa(ahi: np.ndarray, estimate: np.ndarray) -> float:
    return float(cohen_kappa_score(severity(ahi), severity(estimate), labels=[0, 1, 2, 3], weights="quadratic"))


def kappa_gap_ci(ahi: np.ndarray, first: np.ndarray, second: np.ndarray) -> dict:
    """Écart de κ (first − second) et IC à 95 % par bootstrap apparié sur les nuits."""
    rng = np.random.default_rng(SEED)
    gaps = []
    for _ in range(DRAWS):
        pick = rng.integers(len(ahi), size=len(ahi))
        if len(np.unique(severity(ahi[pick]))) > 1:
            gaps.append(kappa(ahi[pick], first[pick]) - kappa(ahi[pick], second[pick]))
    low, high = np.percentile(gaps, [2.5, 97.5])
    return {"gap": kappa(ahi, first) - kappa(ahi, second), "ci95": [float(low), float(high)], "valid_draws": len(gaps)}


def reading(ci: list[float]) -> str:
    if ci[0] > 0:
        return "La montre améliore nettement la classe de sévérité estimée par l'oxymètre seul"
    if ci[1] < 0:
        return "La montre dégrade l'estimation"
    return "Aucun gain démontré de la montre"


def describe(ahi: np.ndarray, estimate: np.ndarray) -> dict:
    truth, predicted, classes = ahi >= AHI_CUTOFF, estimate >= AHI_CUTOFF, severity(ahi)
    found = severity(estimate) == classes
    return {
        "kappa_quadratic": kappa(ahi, estimate),
        "auc_15": auc_or_none(truth, estimate),
        "sensitivity_15": float(predicted[truth].mean()),
        "specificity_15": float((~predicted[~truth]).mean()),
        "median_absolute_error": float(np.median(np.abs(estimate - ahi))),
        "correct_class": {
            label: float(found[classes == k].mean()) if (classes == k).any() else None
            for k, label in enumerate(("<5", "5-15", "15-30", ">=30"))
        },
    }


def precheck(args) -> dict:
    """Listes, fichiers, alignement et durées ; aucun ODI ni aucune lecture de l'IAH au-delà de sa présence."""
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
    official = official_reference(args.mesa_csv, "mesaid", (REFERENCE, PSG_SLEEP))
    overlap = read_overlap(args.data / "mesa-actigraphy-psg-overlap.csv")
    kept, excluded, missing = [], {}, []
    for subject in json.loads(NIGHTS.read_text(encoding="utf-8"))[GROUP]:
        number, path = subject_number(subject), args.data / "spo2" / f"{subject}.npz"
        watch = args.data / "actigraphy" / f"{subject}.csv"
        if not path.exists() and not (args.data / "spo2" / f"{subject}.skipped").exists():
            missing.append(subject)
            continue
        if not path.exists():
            excluded[subject] = "voie SpO2 illisible"
        elif not np.isfinite(official[REFERENCE].get(number, np.nan)):
            excluded[subject] = f"{REFERENCE} officiel absent"
        elif number not in overlap or not watch.exists():
            excluded[subject] = "montre absente ou non alignée"
        else:
            spo2 = load_spo2(path)
            worn, sleep = watch_seconds(watch, overlap[number], len(spo2))
            used = np.isfinite(spo2) & worn
            if used.sum() < MIN_USED_S:
                excluded[subject] = "moins de 4 h de SpO2 valide avec la montre portée"
            elif (used & sleep).sum() < MIN_SLEEP_S:
                excluded[subject] = "moins de 1 h de sommeil selon la montre"
            else:
                kept.append(subject)
    if missing:
        raise SystemExit(f"{len(missing)} nuit(s) sans SpO2 extraite")
    return {"kept": kept, "excluded": excluded, "official": official, "overlap": overlap, "environment": environment}


def night_table(subjects: list[str], args, checked: dict) -> dict[str, np.ndarray]:
    rows = []
    for subject in subjects:
        number = subject_number(subject)
        spo2 = load_spo2(args.data / "spo2" / f"{subject}.npz")
        worn, sleep = watch_seconds(args.data / "actigraphy" / f"{subject}.csv", checked["overlap"][number], len(spo2))
        degraded = degrade(spo2, SCENARIOS[DEGRADED], night_rng(subject, DEGRADED))
        rows.append(
            {
                REFERENCE: checked["official"][REFERENCE][number],
                "sommeil_psg_min": checked["official"][PSG_SLEEP].get(number, np.nan),
                **night_values(spo2, worn, sleep),
                **{f"{k}_{DEGRADED}": v for k, v in night_values(degraded, worn, sleep).items()},
            }
        )
    return {key: np.array([row[key] for row in rows], float) for key in rows[0]}


def summarize(table: dict) -> dict:
    fold, ahi = folds(len(table[REFERENCE])), table[REFERENCE]
    clean = estimates(table, fold)
    degraded_table = {
        REFERENCE: ahi,
        **{k: table[f"{k}_{DEGRADED}"] for k in ("odi_enreg", "odi_sommeil", "part_sommeil")},
    }
    degraded = estimates(degraded_table, fold)
    primary = kappa_gap_ci(ahi, clean["M"], clean["C"])
    return {
        "primary": {**primary, "reading": reading(primary["ci95"])},
        "methods": {m: describe(ahi, clean[m]) for m in METHODS},
        f"degraded_{DEGRADED}": {
            "gap_M_minus_C": kappa_gap_ci(ahi, degraded["M"], degraded["C"]),
            "methods": {m: describe(ahi, degraded[m]) for m in METHODS},
        },
        "watch": {
            "median_sleep_watch_min": float(np.median(table["sommeil_montre_min"])),
            "median_sleep_psg_min": float(np.nanmedian(table["sommeil_psg_min"])),
            "median_sleep_fraction": float(np.median(table["part_sommeil"])),
        },
        "positives_15": int((ahi >= AHI_CUTOFF).sum()),
        "nights_by_severity": {
            lab: int((severity(ahi) == k).sum()) for k, lab in enumerate(("<5", "5-15", "15-30", ">=30"))
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    data = ROOT / "data/nsrr/mesa"
    parser.add_argument("--data", type=Path, default=data)
    parser.add_argument("--mesa-csv", type=Path, default=data / "datasets/mesa-sleep-dataset-0.8.0.csv")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    reasons = list(checked["excluded"].values())
    counts = {"kept": len(checked["kept"]), "excluded": {r: reasons.count(r) for r in sorted(set(reasons))}}
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": NIGHTS_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, OUT):
        table = night_table(checked["kept"], args, checked)
        report = {
            "kind": "mesa_watch_oximeter",
            **state,
            "nights": counts,
            **summarize(table),
            "environment": checked["environment"],
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(PRIVATE, **table, subject=np.array(checked["kept"]))
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    p = report["primary"]
    print(f"κ M − C : {fmt(p['gap'])} [{fmt(p['ci95'][0])} ; {fmt(p['ci95'][1])}] : {p['reading']}")


if __name__ == "__main__":
    main()
