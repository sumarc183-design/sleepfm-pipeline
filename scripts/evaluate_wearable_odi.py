"""ODI automatique et SpO2 dégradée contre l'IAH ≥ 15 (plan de faisabilité du 7 décembre 2026, phase A).

Seuil d'ODI appris sur 400 nuits SHHS-1 pour chaque scénario, puis appliqué tel quel à 679 nuits SHHS-1 et
500 nuits MESA. Verdicts : A2 (« montre ») sur SHHS-1, critère principal, puis A2 sur MESA. Le reste est
descriptif. Un seul passage : marqueur écrit avant tout ODI ; valeurs par nuit dans `prive/`.

    python scripts/evaluate_wearable_odi.py --precheck-only
    python scripts/evaluate_wearable_odi.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_nsrr_ahi import (  # noqa: E402
    MARKER_DIR,
    OFFICIAL_ID_COLUMN,
    ignored_by_git,
    official_reference,
    subject_number,
    uncommitted,
)
from scripts.evaluate_shhs1_recalibrated import auc_or_none, best_threshold, fmt, judge  # noqa: E402
from scripts.extract_spo2_nsrr import NIGHTS  # noqa: E402
from src.data.ahi import AHI_CUTOFF, severity  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import Scenario, degrade, odi, to_one_hertz  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

PLAN = ROOT / "docs/plans/Plan étude de faisabilité objet connecté apnée 07-12.md"
NIGHTS_SHA256 = "20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74"
MARKER = MARKER_DIR / "faisabilite_odi_07-12.json"
OUT = ROOT / "results/faisabilite_odi.json"
PRIVATE = ROOT / "prive/resultats/faisabilite_odi_nuits.npz"
SEED = 42
MIN_VALID_S = 4 * 3600
REFERENCE = "ahi_a0h3"
TECHNICIAN = {"shhs1": ("ndes3ph", "slpprdp"), "mesa": ("ndes3ph5", "slpprdp5")}
TRAIN, TESTS = "shhs1_train", ("shhs1_test", "mesa_test")
PRIMARY = "A2"
WATCH_RMS, WATCH_OFFSET, WATCH_LOST = 3.5, 2.0, 0.32


def split_error(rms: float) -> tuple[float, float]:
    """(décalage, erreur lente) : même partage que la montre pour toute erreur quadratique totale."""
    offset = rms * WATCH_OFFSET / WATCH_RMS
    return offset, float(np.sqrt(rms**2 - offset**2))


SCENARIOS = {
    "A0": None,
    "A1": Scenario(*split_error(2.0), lost_fraction=0.04),
    "A2": Scenario(*split_error(WATCH_RMS), lost_fraction=WATCH_LOST),
    # Sensibilité à l'erreur lente, descriptive.
    **{f"A2_lente_{sd:g}": Scenario(WATCH_OFFSET, sd, WATCH_LOST) for sd in (0.0, 0.5, 1.0, 2.0)},
}
CODE = (
    "scripts/evaluate_wearable_odi.py",
    "scripts/extract_spo2_nsrr.py",
    "scripts/evaluate_nsrr_ahi.py",
    "scripts/evaluate_shhs1_recalibrated.py",
    "scripts/evaluate_shhs1_rule.py",
    "src/data/ahi.py",
    "src/data/oximetry.py",
    "src/data/nsrr_signals.py",
    "src/data/nsrr_channels.py",
)


def night_rng(subject: str, scenario: str) -> np.random.Generator:
    """Tirage propre à la nuit et au scénario, indépendant de l'ordre de calcul."""
    digest = hashlib.sha256(f"{scenario}/{subject}".encode()).digest()
    return np.random.default_rng([SEED, int.from_bytes(digest[:8], "big")])


def night_odis(subject: str, spo2: np.ndarray) -> dict[str, float]:
    return {
        name: odi(spo2 if scenario is None else degrade(spo2, scenario, night_rng(subject, name)))
        for name, scenario in SCENARIOS.items()
    }


def load_spo2(path: Path) -> np.ndarray:
    """SpO2 à 1 Hz ; unité « % », ou absente avec des valeurs en % (en-têtes SHHS-1)."""
    with np.load(path) as data:
        signal, rate, unit = data["spo2"], float(data["rate"]), str(data["unit"]).strip()
    if unit not in ("%", "") or not signal.size or signal.max() <= 1.5:
        raise ValueError(f"SpO2 en % attendue (unité {unit!r})")
    return to_one_hertz(signal, rate)


def technician_odi(count: float, minutes: float) -> float:
    return count / (minutes / 60) if np.isfinite(count) and np.isfinite(minutes) and minutes > 0 else np.nan


def official_values(csv_path: Path, cohort: str) -> dict[int, tuple[float, float]]:
    """{identifiant: (IAH officiel, ODI du technicien)} ; NaN si la case est vide."""
    count, minutes = TECHNICIAN[cohort]
    table = official_reference(csv_path, OFFICIAL_ID_COLUMN[cohort], (REFERENCE, count, minutes))
    keys = set().union(*table.values())
    get = {c: {k: table[c].get(k, np.nan) for k in keys} for c in table}
    return {k: (get[REFERENCE][k], technician_odi(get[count][k], get[minutes][k])) for k in keys}


def precheck(args) -> dict:
    """Listes, fichiers, fréquences, durées valides et CSV ; aucun ODI ni aucune décision."""
    if MARKER.exists() or OUT.exists() or PRIVATE.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if not ignored_by_git(PRIVATE):
        raise SystemExit(f"{PRIVATE} : sortie par nuit dans un chemin suivi par Git")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT), NIGHTS.relative_to(ROOT)])
    environment = run_environment(ROOT)
    if dirty or environment["code_modified"] is not False:
        raise SystemExit(f"Code, plan ou liste non commités : {dirty or environment['untracked_code']}")
    if file_sha256(NIGHTS) != NIGHTS_SHA256:
        raise SystemExit("Liste de nuits différente de la liste figée")
    nights = json.loads(NIGHTS.read_text(encoding="utf-8"))
    official = {c: official_values(getattr(args, f"{c}_csv"), c) for c in TECHNICIAN}
    kept, excluded = {}, {}
    for group in (TRAIN, *TESTS):
        cohort = group.split("_")[0]
        folder = args.data / cohort / "spo2"
        kept[group], excluded[group], missing = [], {}, []
        for subject in nights[group]:
            path, skipped = folder / f"{subject}.npz", folder / f"{subject}.skipped"
            if path.exists() == skipped.exists():
                missing.append(subject)
            elif skipped.exists():
                excluded[group][subject] = "voie SpO2 illisible"
            elif not np.isfinite(official[cohort].get(subject_number(subject), (np.nan,))[0]):
                excluded[group][subject] = f"{REFERENCE} officiel absent"
            elif np.isfinite(load_spo2(path)).sum() < MIN_VALID_S:
                excluded[group][subject] = "moins de 4 h de SpO2 valide"
            else:
                kept[group].append(subject)
        if missing:
            raise SystemExit(f"{group} : {len(missing)} nuit(s) sans SpO2 extraite, ou extraites et écartées")
    return {"kept": kept, "excluded": excluded, "official": official, "environment": environment}


def group_table(subjects: list[str], cohort: str, folder: Path, official: dict) -> dict[str, np.ndarray]:
    rows = []
    for subject in subjects:
        ahi, technician = official[subject_number(subject)]
        odis = night_odis(subject, load_spo2(folder / cohort / "spo2" / f"{subject}.npz"))
        rows.append({REFERENCE: ahi, "technicien": technician, **odis})
    return {key: np.array([row[key] for row in rows], float) for key in rows[0]}


def describe(table: dict, name: str, threshold: float) -> dict:
    """Décision au seuil appris, AUC, et part de nuits positives par classe de sévérité officielle."""
    ok = np.isfinite(table[name])
    ahi, score = table[REFERENCE][ok], table[name][ok]
    truth, predicted = ahi >= AHI_CUTOFF, score >= threshold
    classes = severity(ahi)
    return {
        **judge(truth, predicted),
        "auc": auc_or_none(truth, score),
        "median_odi": float(np.median(score)),
        "positive_by_severity": {
            label: {"nights": int((classes == k).sum()), "positive": int(predicted[classes == k].sum())}
            for k, label in enumerate(("<5", "5-15", "15-30", ">=30"))
        },
    }


def summarize(tables: dict) -> dict:
    """Seuils appris sur l'apprentissage seul ; verdict gardé pour A2 seulement."""
    train = tables[TRAIN]
    out = {"thresholds": {}, **{group: {} for group in TESTS}}
    for name in ("technicien", *SCENARIOS):
        ok = np.isfinite(train[name])
        threshold = best_threshold(train[name][ok], train[REFERENCE][ok] >= AHI_CUTOFF)
        out["thresholds"][name] = threshold
        for group in TESTS:
            result = describe(tables[group], name, threshold)
            if name != PRIMARY:
                del result["success_criterion"]  # descriptif : pas de verdict
            out[group][name] = result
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
    counts = {
        group: {
            "kept": len(checked["kept"][group]),
            "excluded": {r: list(reasons.values()).count(r) for r in sorted(set(reasons.values()))},
        }
        for group, reasons in checked["excluded"].items()
    }
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {
        "state": "started",
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": NIGHTS_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    with MARKER.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle)
    try:
        tables = {
            group: group_table(subjects, group.split("_")[0], args.data, checked["official"][group.split("_")[0]])
            for group, subjects in checked["kept"].items()
        }
        report = {
            "kind": "wearable_odi_feasibility",
            **{k: v for k, v in state.items() if k != "state"},
            "scenarios": {k: None if s is None else vars(s) for k, s in SCENARIOS.items()},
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
    except BaseException as exc:
        write_json_atomic(MARKER, state | {"state": "failed", "error": type(exc).__name__})
        raise
    write_json_atomic(MARKER, state | {"state": "completed", "report_sha256": file_sha256(OUT)})
    for group in TESTS:
        r = report[group][PRIMARY]
        print(
            f"{group} {PRIMARY} : {fmt(r['sensitivity'])} / {fmt(r['specificity'])} ; "
            f"{r['success_criterion']['verdict']}"
        )


if __name__ == "__main__":
    main()
