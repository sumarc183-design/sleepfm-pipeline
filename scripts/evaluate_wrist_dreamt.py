"""Scénario C sur DREAMT : chutes d'amplitude respiratoire à l'accéléromètre du poignet contre l'IAH ≥ 15.

Plan de faisabilité objet connecté, section « Scénario C : paramètres figés » du 10 décembre 2026.
Descriptif, sans verdict : DREAMT a moins de 80 nuits par classe. Deux plis croisés stratifiés
(graine 42) : le seuil appris sur une moitié s'applique à l'autre, et chaque nuit est lue une fois.
Lecture principale sur les nuits d'au moins 4 h de sommeil PSG (et 4 h d'amplitude valide pendant le
sommeil), lecture secondaire à 2 h. Un seul passage : marqueur écrit avant tout indice ; valeurs par
nuit dans `prive/`. Les colonnes d'événements de la PSG ne sont jamais lues : la référence est l'IAH
de `participant_info.csv`.

    python scripts/evaluate_wrist_dreamt.py --precheck-only
    python scripts/evaluate_wrist_dreamt.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.ahi import AHI_CUTOFF  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.wrist_respiration import (  # noqa: E402
    RATE,
    asleep_per_second,
    drop_index,
    from_dreamt_64hz,
    respiratory_amplitude,
)
from src.evaluation import auc_or_none, best_threshold, fmt, judge, two_classes  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan étude de faisabilité objet connecté apnée 07-12.md"
MARKER = MARKER_DIR / "faisabilite_dreamt_10-12.json"
OUT = ROOT / "results/faisabilite_dreamt.json"
PRIVATE = ROOT / "prive/resultats/faisabilite_dreamt_nuits.npz"
SEED = 42
SLEEP_STAGES = ("N1", "N2", "N3", "R")
READINGS = {"principale": 4 * 3600, "secondaire_2h": 2 * 3600}
SCORES = ("indice_sommeil", "indice_signal")
COLUMNS = ("ACC_X", "ACC_Y", "ACC_Z", "Sleep_Stage")
CODE = (
    "scripts/evaluate_wrist_dreamt.py",
    "src/data/ahi.py",
    "src/data/ahi_secondary.py",
    "src/data/wrist_respiration.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def read_night(path: Path, with_acc: bool) -> tuple[np.ndarray | None, np.ndarray]:
    """(accéléromètre à 32 Hz ou None, stade par seconde) ; seules les colonnes utiles sont lues."""
    acc, stages = [], []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        ix, iy, iz, ist = (header.index(c) for c in COLUMNS)
        for row in reader:
            if with_acc:
                acc.append((float(row[ix] or "nan"), float(row[iy] or "nan"), float(row[iz] or "nan")))
            stages.append(row[ist])
    per_second = np.asarray(stages[:: 2 * RATE])  # 64 Hz : un stade au début de chaque seconde
    return (from_dreamt_64hz(acc) if with_acc else None), per_second


def participant_ahi(path: Path) -> dict[str, float]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["SID"]: float(row["AHI"]) if row["AHI"].strip() else np.nan for row in csv.DictReader(handle)}


def precheck(args) -> dict:
    """Fichiers, IAH et heures de sommeil PSG ; aucune amplitude, aucun indice, aucun événement."""
    if MARKER.exists() or OUT.exists() or PRIVATE.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if not ignored_by_git(PRIVATE):
        raise SystemExit(f"{PRIVATE} : sortie par nuit dans un chemin suivi par Git")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT)])
    environment = run_environment(ROOT)
    if dirty or environment["code_modified"] is not False:
        raise SystemExit(f"Code ou plan non commités : {dirty or environment['untracked_code']}")
    ahi = participant_ahi(args.data / "participant_info.csv")
    files = {p.name.split("_")[0]: p for p in sorted((args.data / "data_64Hz").glob("*_whole_df.csv"))}
    if set(files) != set(ahi):
        raise SystemExit("Participants et fichiers ne correspondent pas")
    sleep_s, excluded = {}, {}
    for sid, path in files.items():
        if not np.isfinite(ahi[sid]):
            excluded[sid] = "IAH absent"
            continue
        _, stages = read_night(path, with_acc=False)
        sleep_s[sid] = int(np.isin(stages, SLEEP_STAGES).sum())
    candidates = {name: sorted(s for s, v in sleep_s.items() if v >= minimum) for name, minimum in READINGS.items()}
    if not any(candidates.values()):
        raise SystemExit("Aucune nuit retenue")
    return {"ahi": ahi, "files": files, "candidates": candidates, "excluded": excluded, "environment": environment}


def night_scores(path: Path) -> dict[str, float]:
    acc, stages = read_night(path, with_acc=True)
    amplitude, valid = respiratory_amplitude(acc)
    asleep = asleep_per_second(stages, len(amplitude), epoch_s=1)
    return {
        "secondes_sommeil_valides": float((valid & asleep).sum()),
        "indice_sommeil": drop_index(amplitude, asleep),
        "indice_signal": drop_index(amplitude),
    }


def count_reasons(excluded: dict[str, str]) -> dict[str, int]:
    """Exclusions par motif : aucun identifiant ne sort dans le rapport public ni dans l'affichage."""
    return dict(sorted(Counter(excluded.values()).items()))


def two_folds(truth: np.ndarray, seed: int = SEED) -> np.ndarray:
    """Pli 0 ou 1 par nuit, tiré au hasard dans chaque classe (moitié inférieure au pli 0)."""
    rng = np.random.default_rng(seed)
    fold = np.zeros(len(truth), int)
    for label in (False, True):
        members = rng.permutation(np.flatnonzero(truth == label))
        fold[members[len(members) // 2 :]] = 1
    return fold


def cross_fitted(score: np.ndarray, truth: np.ndarray, fold: np.ndarray) -> tuple[np.ndarray, list[float]]:
    """Décision de chaque nuit avec le seuil appris sur l'autre pli."""
    predicted, thresholds = np.zeros(len(score), bool), []
    for k in (0, 1):
        threshold = best_threshold(score[fold != k], truth[fold != k])
        predicted[fold == k] = score[fold == k] >= threshold
        thresholds.append(threshold)
    return predicted, thresholds


def describe(table: dict, subjects: list[str]) -> dict:
    """Plis croisés, sensibilité et spécificité avec IC, AUC ; jamais de verdict."""
    rows = np.isin(table["sid"], subjects)
    ahi = table["ahi"][rows]
    truth = ahi >= AHI_CUTOFF
    fold = two_folds(truth)
    out = {"nights": int(rows.sum()), "positive_15": int(truth.sum())}
    calibrated = all(two_classes(truth[fold == k]) for k in (0, 1))
    for name in SCORES:
        if not calibrated:
            out[name] = None  # non calculable : un pli n'a pas les deux classes, aucun seuil à apprendre
            continue
        score = table[name][rows]
        if not np.isfinite(score).all():
            raise ValueError(f"{name} : indice non fini sur une nuit retenue")
        predicted, thresholds = cross_fitted(score, truth, fold)
        result = judge(truth, predicted)
        result.pop("success_criterion", None)  # descriptif : pas de verdict
        out[name] = {
            **result,
            "thresholds_by_fold": thresholds,
            "auc": auc_or_none(truth, score),
            "median_by_class": {
                "<15": float(np.median(score[~truth])),
                ">=15": float(np.median(score[truth])),
            },
            "spearman_ahi": float(spearmanr(score, ahi).statistic),
        }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/dreamt")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    ahi = checked["ahi"]
    counts = {
        name: {
            "candidates": len(subjects),
            "positive_15": sum(ahi[s] >= AHI_CUTOFF for s in subjects),
        }
        for name, subjects in checked["candidates"].items()
    }
    print(
        "Précontrôle réussi :",
        json.dumps({"lectures": counts, "exclus": count_reasons(checked["excluded"])}, ensure_ascii=False),
    )
    if args.precheck_only:
        return
    state = {"plan_sha256": file_sha256(PLAN), "code_commit": checked["environment"]["code_commit"]}
    with single_pass(MARKER, state, OUT):
        subjects = checked["candidates"]["secondaire_2h"]  # contient la lecture principale
        rows = [{"sid": s, "ahi": ahi[s], **night_scores(checked["files"][s])} for s in subjects]
        table = {key: np.array([row[key] for row in rows]) for key in rows[0]}
        readings, nights = {}, {}
        for name, minimum in READINGS.items():
            enough = table["secondes_sommeil_valides"] >= minimum
            kept = [s for s, ok in zip(table["sid"], enough, strict=True) if ok and s in checked["candidates"][name]]
            nights[name] = {
                "sleep_ok": len(checked["candidates"][name]),
                "kept": len(kept),
                "excluded_valid_signal": len(checked["candidates"][name]) - len(kept),
            }
            readings[name] = describe(table, kept)
        report = {
            "kind": "wrist_accelerometer_feasibility_dreamt",
            **state,
            "dataset": "DREAMT 2.2.0 (PhysioNet, DOI 10.13026/3f7y-2d80)",
            "nights": nights,
            "excluded_before": count_reasons(checked["excluded"]),
            "readings": readings,
            "verdict": "descriptif, moins de 80 nuits par classe",
            "environment": checked["environment"],
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(PRIVATE, **table)
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    for name, reading in readings.items():
        r = reading["indice_sommeil"]
        if r is None:
            print(f"{name} ({reading['nights']} nuits) : non calculable")
            continue
        print(
            f"{name} ({reading['nights']} nuits) : sensibilité {fmt(r['sensitivity'])}, "
            f"spécificité {fmt(r['specificity'])}, AUC {fmt(r['auc'])}"
        )


if __name__ == "__main__":
    main()
