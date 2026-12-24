"""ODI appris sur SHHS-1 contre ODI brut, sur MESA et SHHS-1 (plan du 24 décembre 2026).

Régression de log(1 + IAH) sur log(1 + ODI), apprise sur les nuits SHHS-1 d'apprentissage seulement, appliquée telle
quelle aux nuits de test. Principal : écart de κ pondéré quadratique des classes de sévérité, appris − brut, sur MESA,
SpO2 telle quelle. Un seul passage : marqueur écrit avant tout ODI ; valeurs par nuit dans `prive/`.

    python scripts/evaluate_odi_calibration.py --precheck-only
    python scripts/evaluate_odi_calibration.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_mesa_watch_oximeter import describe, kappa_gap_ci  # noqa: E402
from scripts.evaluate_nsrr_ahi import subject_number  # noqa: E402
from scripts.evaluate_wearable_odi import MIN_VALID_S, SCENARIOS, load_spo2, night_rng, official_values  # noqa: E402
from scripts.extract_spo2_nsrr import NIGHTS  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import degrade, odi  # noqa: E402
from src.evaluation import fmt  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan ODI appris contre ODI brut SHHS-1 MESA 24-12.md"
NIGHTS_SHA256 = "20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74"
MARKER = MARKER_DIR / "odi_appris_shhs1_mesa_24-12.json"
OUT = ROOT / "results/odi_appris_shhs1_mesa.json"
PRIVATE = ROOT / "prive/resultats/odi_appris_shhs1_mesa_nuits.npz"
REFERENCE = "ahi_a0h3"
TRAIN, TESTS, PRIMARY_GROUP = "shhs1_train", ("mesa_test", "shhs1_test"), "mesa_test"
USED = ("A0", "A2")
CODE = (
    "scripts/evaluate_odi_calibration.py",
    "scripts/evaluate_mesa_watch_oximeter.py",
    "scripts/evaluate_wearable_odi.py",
    "scripts/extract_spo2_nsrr.py",
    "scripts/evaluate_nsrr_ahi.py",
    "src/data/ahi.py",
    "src/data/oximetry.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def fit(odi_values: np.ndarray, ahi: np.ndarray) -> list[float]:
    """(ordonnée, pente) de log(1 + IAH) sur log(1 + ODI), moindres carrés."""
    x = np.column_stack([np.ones(len(odi_values)), np.log1p(odi_values)])
    return [float(c) for c in np.linalg.lstsq(x, np.log1p(ahi), rcond=None)[0]]


def apply(coef: list[float], odi_values: np.ndarray) -> np.ndarray:
    return np.maximum(np.expm1(coef[0] + coef[1] * np.log1p(odi_values)), 0.0)


def reading(ci: list[float]) -> str:
    if ci[0] > 0:
        return "L'ODI appris sur SHHS-1 classe nettement mieux la sévérité que l'ODI brut, sur MESA"
    if ci[1] < 0:
        return "L'échelle apprise sur SHHS-1 ne se transporte pas"
    return "Aucun gain démontré sur l'ODI brut"


def precheck(args) -> dict:
    """Listes, fichiers et exclusions du 7 décembre ; aucun ODI."""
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
    nights = json.loads(NIGHTS.read_text(encoding="utf-8"))
    official = {c: official_values(getattr(args, f"{c}_csv"), c) for c in ("shhs1", "mesa")}
    kept, excluded = {}, {}
    for group in (TRAIN, *TESTS):
        cohort = group.split("_")[0]
        folder = args.data / cohort / "spo2"
        kept[group], reasons = [], []
        for subject in nights[group]:
            path, skipped = folder / f"{subject}.npz", folder / f"{subject}.skipped"
            if path.exists() == skipped.exists():
                raise SystemExit(f"{group} : nuit sans SpO2 extraite, ou extraite et écartée")
            if skipped.exists():
                reasons.append("voie SpO2 illisible")
            elif not np.isfinite(official[cohort].get(subject_number(subject), (np.nan,))[0]):
                reasons.append(f"{REFERENCE} officiel absent")
            elif np.isfinite(load_spo2(path)).sum() < MIN_VALID_S:
                reasons.append("moins de 4 h de SpO2 valide")
            else:
                kept[group].append(subject)
        excluded[group] = {r: reasons.count(r) for r in sorted(set(reasons))}
    return {"kept": kept, "excluded": excluded, "official": official, "environment": environment}


def group_table(group: str, subjects: list[str], args, official: dict) -> dict[str, np.ndarray]:
    cohort = group.split("_")[0]
    rows = []
    for subject in subjects:
        spo2 = load_spo2(args.data / cohort / "spo2" / f"{subject}.npz")
        ahi, technician = official[cohort][subject_number(subject)]
        row = {REFERENCE: ahi, "technicien": technician, "A0": odi(spo2)}
        row["A2"] = odi(degrade(spo2, SCENARIOS["A2"], night_rng(subject, "A2")))
        rows.append(row)
    return {key: np.array([row[key] for row in rows], float) for key in rows[0]}


def summarize(tables: dict) -> dict:
    train = tables[TRAIN]
    coefs = {s: fit(train[s], train[REFERENCE]) for s in USED}
    out = {"coefficients": coefs, "tests": {}}
    for group in TESTS:
        table, ahi = tables[group], tables[group][REFERENCE]
        out["tests"][group] = {}
        for s in USED:
            learned = apply(coefs[s], table[s])
            out["tests"][group][s] = {
                "gap_learned_minus_raw": kappa_gap_ci(ahi, learned, table[s]),
                "raw": describe(ahi, table[s]),
                "learned": describe(ahi, learned),
            }
        ok = np.isfinite(table["technicien"])
        out["tests"][group]["technicien"] = {"nights": int(ok.sum()), **describe(ahi[ok], table["technicien"][ok])}
    primary = out["tests"][PRIMARY_GROUP]["A0"]["gap_learned_minus_raw"]
    out["primary"] = {**primary, "reading": reading(primary["ci95"])}
    return out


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
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": NIGHTS_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, OUT):
        tables = {g: group_table(g, subjects, args, checked["official"]) for g, subjects in checked["kept"].items()}
        report = {
            "kind": "odi_calibration_cross_cohort",
            **state,
            "nights": counts,
            **summarize(tables),
            "environment": checked["environment"],
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            PRIVATE,
            **{f"{g}/{k}": v for g, t in tables.items() for k, v in t.items()},
            **{f"{g}/subject": np.array(s) for g, s in checked["kept"].items()},
        )
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    p = report["primary"]
    print(f"κ appris − brut, MESA A0 : {fmt(p['gap'])} [{fmt(p['ci95'][0])} ; {fmt(p['ci95'][1])}] : {p['reading']}")


if __name__ == "__main__":
    main()
