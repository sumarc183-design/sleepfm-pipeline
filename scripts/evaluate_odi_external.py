"""ODI appris sur SHHS-1, appliqué tel quel à Athènes (PSG-Audio) et à Dublin (UCDDB) (plan du 24 décembre 2026).

Même régression que `evaluate_odi_calibration.py`, apprise sur les nuits SHHS-1 d'apprentissage seulement.
Principal : écart de κ pondéré quadratique des classes de sévérité, appris − brut, à Athènes ; Dublin descriptif.
Un seul passage : marqueur écrit avant tout ODI ; valeurs par nuit dans `prive/`.

    python scripts/extract_spo2_external.py                       # SpO2, sans ODI ni annotation
    python scripts/evaluate_odi_external.py --precheck-only
    python scripts/evaluate_odi_external.py                       # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_mesa_watch_oximeter import describe, kappa, kappa_gap_ci  # noqa: E402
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

PLAN = ROOT / "docs/plans/Plan ODI appris Athènes Dublin 24-12.md"
NIGHTS_SHA256 = "20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74"
REFERENCES = {
    "psgaudio": ROOT / "prive/resultats/psgaudio_ahi.nights.npz",
    "ucddb": ROOT / "results/ucddb_ahi_v2.nights.npz",
}
REFERENCES_SHA256 = {
    "psgaudio": "143719f44d7d96d488b713a94f28c1aacfc3413261527433fc05968296dfa9fa",
    "ucddb": "00eaac84ae61189826d55a0d23b3d1b0f3d3270c42c6bc0fdb9867a1aae49848",
}
MARKER = MARKER_DIR / "odi_appris_athenes_dublin_24-12.json"
OUT = ROOT / "results/odi_appris_athenes_dublin.json"
PRIVATE = ROOT / "prive/resultats/odi_appris_athenes_dublin_nuits.npz"
TRAIN, PRIMARY = "shhs1_train", "psgaudio"
CLASSES = ("<5", "5-15", "15-30", ">=30")
CODE = (
    "scripts/evaluate_odi_external.py",
    "scripts/extract_spo2_external.py",
    "scripts/evaluate_odi_calibration.py",
    "scripts/evaluate_mesa_watch_oximeter.py",
    "scripts/evaluate_wearable_odi.py",
    "scripts/extract_spo2_nsrr.py",
    "src/data/ahi.py",
    "src/data/oximetry.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def reading(ci: list[float]) -> str:
    if ci[0] > 0:
        return "L'échelle apprise sur SHHS-1 améliore l'ODI brut aussi à Athènes"
    if ci[1] < 0:
        return "L'échelle apprise sur SHHS-1 dégrade l'ODI à Athènes"
    return "Aucun gain démontré à Athènes"


def usable(path: Path, skipped: Path) -> str | None:
    """Motif d'exclusion, ou None ; erreur si la nuit n'a pas été extraite."""
    if path.exists() == skipped.exists():
        raise SystemExit(f"{path.stem} : SpO2 non extraite, ou extraite et écartée")
    if skipped.exists():
        return "voie SpO2 illisible"
    if np.isfinite(load_spo2(path)).sum() < MIN_VALID_S:
        return "moins de 4 h de SpO2 valide"
    return None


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
    for cohort, path in REFERENCES.items():
        if file_sha256(path) != REFERENCES_SHA256[cohort]:
            raise SystemExit(f"Références {cohort} différentes des références figées")
    official = official_values(args.shhs1_csv, "shhs1")
    train, reasons = [], {}
    for subject in json.loads(NIGHTS.read_text(encoding="utf-8"))[TRAIN]:
        folder = args.nsrr / "shhs1/spo2"
        reason = usable(folder / f"{subject}.npz", folder / f"{subject}.skipped")
        if reason is None and not np.isfinite(official.get(subject_number(subject), (np.nan,))[0]):
            reason = "ahi_a0h3 officiel absent"
        if reason:
            reasons.setdefault(TRAIN, []).append(reason)
        else:
            train.append(subject)
    kept = {TRAIN: train}
    references = {}
    for cohort, path in REFERENCES.items():
        with np.load(path, allow_pickle=True) as data:
            references[cohort] = dict(zip(data["subject"].tolist(), data["reference_ahi"].astype(float), strict=True))
            if cohort == PRIMARY:
                references["osf"] = dict(
                    zip(data["subject"].tolist(), data["estimated_ahi_osf"].astype(float), strict=True)
                )
        kept[cohort] = []
        for subject, ahi in references[cohort].items():
            folder = args.external / cohort
            reason = usable(folder / f"{subject}.npz", folder / f"{subject}.skipped")
            if reason is None and not np.isfinite(ahi):
                reason = "IAH de référence absent"
            if reason:
                reasons.setdefault(cohort, []).append(reason)
            else:
                kept[cohort].append(subject)
    excluded = {g: {r: v.count(r) for r in sorted(set(v))} for g, v in reasons.items()}
    return {
        "kept": kept,
        "excluded": excluded,
        "official": official,
        "references": references,
        "environment": environment,
    }


def summarize(args, checked: dict) -> tuple[dict, dict]:
    train = checked["kept"][TRAIN]
    train_odi = np.array([odi(load_spo2(args.nsrr / "shhs1/spo2" / f"{s}.npz")) for s in train])
    train_ahi = np.array([checked["official"][subject_number(s)][0] for s in train])
    coef = fit(train_odi, train_ahi)
    out, tables = {"coefficients_A0": coef, "centres": {}}, {}
    for cohort in REFERENCES:
        subjects = checked["kept"][cohort]
        raw = np.array([odi(load_spo2(args.external / cohort / f"{s}.npz")) for s in subjects])
        ahi = np.array([checked["references"][cohort][s] for s in subjects])
        learned = apply(coef, raw)
        tables[cohort] = {"reference_ahi": ahi, "odi": raw, "learned": learned}
        centre = {
            "nights_by_severity": {lab: int((severity(ahi) == k).sum()) for k, lab in enumerate(CLASSES)},
            "raw": describe(ahi, raw) | {"median_bias": float(np.median(raw - ahi))},
            "learned": describe(ahi, learned) | {"median_bias": float(np.median(learned - ahi))},
            "gap_learned_minus_raw": kappa_gap_ci(ahi, learned, raw),
        }
        if cohort == PRIMARY:
            osf = np.array([checked["references"]["osf"][s] for s in subjects])
            centre["osf_full_psg_kappa"] = kappa(ahi, osf)
        out["centres"][cohort] = centre
    primary = out["centres"][PRIMARY]["gap_learned_minus_raw"]
    out["primary"] = {**primary, "reading": reading(primary["ci95"])}
    return out, tables


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--nsrr", type=Path, default=ROOT / "data/nsrr")
    parser.add_argument("--external", type=Path, default=ROOT / "data/external_spo2")
    parser.add_argument("--shhs1-csv", type=Path, default=ROOT / "data/nsrr/shhs1/datasets/shhs1-dataset-0.21.0.csv")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    counts = {g: {"kept": len(v), "excluded": checked["excluded"].get(g, {})} for g, v in checked["kept"].items()}
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "nights_sha256": NIGHTS_SHA256,
        "references_sha256": REFERENCES_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, OUT):
        summary, tables = summarize(args, checked)
        report = {"kind": "odi_calibration_external", **state, "nights": counts, **summary}
        report["environment"] = checked["environment"]
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            PRIVATE,
            **{f"{c}/{k}": v for c, t in tables.items() for k, v in t.items()},
            **{f"{c}/subject": np.array(checked["kept"][c]) for c in tables},
        )
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    p = report["primary"]
    print(f"κ appris − brut, Athènes : {fmt(p['gap'])} [{fmt(p['ci95'][0])} ; {fmt(p['ci95'][1])}] : {p['reading']}")


if __name__ == "__main__":
    main()
