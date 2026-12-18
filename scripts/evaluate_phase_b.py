"""Phase B : erreur et dépistage d'un vrai capteur de SpO2 porté, un seul passage par source.

Plan : docs/plans/Plan phase B capteur réel apnée 11-12.md, figé le 17 décembre 2026 avant toute donnée reçue.
Entrée au format de `src/data/phase_b_source.py`. Question 1 : erreur du capteur. Question 2 : ODI contre
IAH ≥ 15, seuil adapté en deux plis croisés par patient. Valeurs par patient dans `prive/` seulement.

    python scripts/evaluate_phase_b.py --data DOSSIER --precheck-only   # structure seule, aucun résultat
    python scripts/evaluate_phase_b.py --data DOSSIER                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_wrist_dreamt import cross_fitted, two_folds  # noqa: E402
from src.data.ahi import AHI_CUTOFF, bootstrap_draws, percentile_ci, severity  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.oximetry import Scenario, degrade, odi  # noqa: E402
from src.data.phase_b_source import (  # noqa: E402
    data_sha256,
    in_range,
    load_signals,
    load_source,
    prepare_sensor,
    sparse_placements,
)
from src.data.sensor_error import AUTOCORRELATION_LAGS_S, best_lag, median_with_ci, night_error, shift  # noqa: E402
from src.evaluation import (  # noqa: E402
    MIN_NIGHTS_PER_CLASS,
    N_BOOT,
    SEED,
    auc_or_none,
    judge,
    proportions,
    two_classes,
)
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan phase B capteur réel apnée 11-12.md"
READINGS = {"principale": 4 * 3600, "secondaire_2h": 2 * 3600}
MIN_DESCRIPTION = 20  # en dessous, dans la plus petite classe : question 1 seulement
SIMULATED_SLOW_SD = 2.87  # A2, montre simulée
# Seuils de la phase A (results/faisabilite_odi.json), repris tels quels.
PHASE_A_THRESHOLDS = {"bras": 29.334216628022524, "doigt": 29.334216628022524, "poignet": 33.58631024314787}
PSG_THRESHOLD = 8.98892668451907  # A0
CODE = (
    "scripts/evaluate_phase_b.py",
    "scripts/evaluate_wrist_dreamt.py",
    "src/data/ahi.py",
    "src/data/ahi_secondary.py",
    "src/data/oximetry.py",
    "src/data/phase_b_source.py",
    "src/data/sensor_error.py",
    "src/evaluation.py",
    "src/single_pass.py",
)


def outputs(name: str) -> dict[str, Path]:
    return {
        "marker": MARKER_DIR / f"phase_b_{name}.json",
        "out": ROOT / f"results/phase_b_{name}.json",
        "private": ROOT / f"prive/resultats/phase_b_{name}.npz",
    }


def publication_level(positives: int, negatives: int) -> str:
    """Ce que l'effectif permet de dire, d'après la plus petite classe."""
    smallest = min(positives, negatives)
    if smallest < MIN_DESCRIPTION:
        return "question 1 seulement"
    return "description" if smallest < MIN_NIGHTS_PER_CLASS else "verdict"


KEPT = "retenue"  # statut interne ; les motifs d'exclusion sont des codes de CAUSES ou les deux ci-dessous
MISSING, SHORT = "sans cause", "signal insuffisant"


def signal_status(signals: dict, patient: dict, placement: str, sparse: bool, minimum: float) -> str:
    """Présence et durée du signal seules, indépendamment de l'IAH."""
    if placement not in signals:
        return patient["cause"][placement] or MISSING
    _, seconds = prepare_sensor(signals[placement], sparse)
    return KEPT if seconds >= minimum else patient["cause"][placement] or SHORT


def night_status(signals: dict, patient: dict, placement: str, sparse: bool, minimum: float) -> str:
    """« retenue », ou la raison de l'exclusion. N'utilise que la présence et la durée du signal."""
    state = signal_status(signals, patient, placement, sparse, minimum)
    return "IAH absent" if not np.isfinite(patient["ahi"]) else state


def structure(folder: Path) -> dict:
    """Contrôle de structure : présence, durées, effectifs par classe. Ni erreur, ni ODI, ni lien avec l'IAH."""
    source = load_source(folder)
    sparse = sparse_placements(folder, source)
    status = {p: {reading: {} for reading in READINGS} for p in source["placements"]}
    problems = []
    for name, patient in source["patients"].items():
        signals = load_signals(folder, name, source["placements"])
        for placement in source["placements"]:
            for reading, minimum in READINGS.items():
                state = night_status(signals, patient, placement, placement in sparse, minimum)
                status[placement][reading][name] = state
                present = signal_status(signals, patient, placement, placement in sparse, minimum)
                if present == MISSING and reading == "principale":
                    problems.append(f"{name} : {placement} absent sans cause")
    return {"source": source, "sparse": sparse, "status": status, "problems": problems}


def counts(source: dict, status: dict[str, str]) -> dict:
    """Nuits retenues et exclues par motif, pour chaque classe d'IAH."""
    by_class = {"<15": Counter(), ">=15": Counter(), "IAH absent": Counter()}
    for name, state in status.items():
        ahi = source["patients"][name]["ahi"]
        by_class["IAH absent" if not np.isfinite(ahi) else ">=15" if ahi >= AHI_CUTOFF else "<15"][state] += 1
    usable = sum(by_class["<15"].values()) + sum(by_class[">=15"].values())
    kept = by_class["<15"][KEPT] + by_class[">=15"][KEPT]
    return {
        "by_class": {label: dict(sorted(c.items())) for label, c in by_class.items() if sum(c.values())},
        "measurable_share": kept / usable if usable else None,
    }


def patient_folds(source: dict) -> dict[str, int]:
    """Moitié de chaque patient, stratifiée par classe, tirée une seule fois pour tous les emplacements."""
    names = sorted(n for n, p in source["patients"].items() if np.isfinite(p["ahi"]))
    truth = np.array([source["patients"][n]["ahi"] >= AHI_CUTOFF for n in names], bool)
    return dict(zip(names, two_folds(truth, SEED).tolist(), strict=True))


# --- Question 1 ---------------------------------------------------------------------------------------------


def summarize(values) -> dict | None:
    """Médiane et IC des nuits où la mesure est calculable ; leur nombre est publié."""
    finite = [v for v in values if v is not None and np.isfinite(v)]
    return median_with_ci(finite, N_BOOT, SEED) if finite else None


def offset_sd(offsets) -> dict | None:
    """Décalage de nuit : écart-type entre nuits, IC par bootstrap des nuits."""
    offsets = np.asarray(offsets, float)
    if len(offsets) < 2:
        return None
    draws = np.std(offsets[bootstrap_draws(len(offsets), N_BOOT, SEED)], axis=1, ddof=1)
    return {"nights": len(offsets), "sd": float(np.std(offsets, ddof=1)), "ci95": percentile_ci(draws)}


def slow_error_reading(slow: dict | None) -> str:
    """Conséquence fixée dans le plan, au poignet, sur l'erreur lente hors des désaturations."""
    if slow is None:
        return "non calculable"
    low, high = slow["ci95"]
    if high < SIMULATED_SLOW_SD:
        return "simulation trop sévère sur ce point"
    if low > SIMULATED_SLOW_SD:
        return "simulation trop optimiste : la note de faisabilité est à corriger"
    return "compatible avec la simulation"


def error_summary(errors: list[dict]) -> dict | None:
    if not errors:
        return None
    simple = ("total_rms", "slow_sd_out_of_desaturation", "slow_sd", "lost_fraction", "lost_median_s")
    return {
        **{key: summarize([e[key] for e in errors]) for key in simple},
        "offset_between_nights": offset_sd([e["offset"] for e in errors]),
        "autocorrelation": {
            str(lag): summarize([e["autocorrelation"][lag] for e in errors]) for lag in AUTOCORRELATION_LAGS_S
        },
        **{
            part: {key: summarize([e[part][key] for e in errors]) for key in ("bias", "rms")}
            for part in ("in_desaturation", "out_of_desaturation")
        },
    }


def sensor_question(nights: list[dict], placement: str) -> dict:
    """Erreur du capteur avec un décalage par nuit, et sans alignement à côté."""
    aligned, raw, names = [], [], []
    for night in nights:
        unaligned = night_error(night["sensor"], night["psg"])
        if unaligned is not None:
            raw.append(unaligned)
        lag = best_lag(night["sensor"], night["psg"])
        error = None if lag is None else night_error(shift(night["sensor"], lag), night["psg"])
        if error is not None:
            aligned.append(error)
            names.append(night["patient"])
    result = {
        "nights": len(aligned),
        "nights_without_alignment": len(nights) - len(aligned),
        "aligned": error_summary(aligned),
        "unaligned": error_summary(raw),
    }
    if placement == "poignet":
        result["reading"] = slow_error_reading(result["aligned"] and result["aligned"]["slow_sd_out_of_desaturation"])
    return result | {"names": names}


def night_rng(patient: str) -> np.random.Generator:
    """Tirage propre à la nuit, indépendant de l'ordre de calcul (même construction qu'en phase A)."""
    digest = hashlib.sha256(f"contre_epreuve/{patient}".encode()).digest()
    return np.random.default_rng([SEED, int.from_bytes(digest[:8], "big")])


def counter_test(nights: list[dict], question1: dict) -> dict | None:
    """Simulation relancée avec l'erreur mesurée sur les mêmes nuits : écart d'AUC au vrai capteur. Descriptif."""
    measured = question1["aligned"]
    if not measured or measured["slow_sd_out_of_desaturation"] is None or measured["offset_between_nights"] is None:
        return None
    scenario = Scenario(
        offset_sd=measured["offset_between_nights"]["sd"],
        slow_sd=measured["slow_sd_out_of_desaturation"]["median"],
        lost_fraction=measured["lost_fraction"]["median"],
    )
    used = [n for n in nights if n["patient"] in set(question1["names"])]
    simulated = np.array([odi(degrade(n["psg"], scenario, night_rng(n["patient"]))) for n in used])
    real = np.array([n["odi"] for n in used])
    truth = np.array([n["ahi"] >= AHI_CUTOFF for n in used], bool)
    ok = np.isfinite(simulated) & np.isfinite(real)
    if not ok.any() or not two_classes(truth[ok]):
        return None
    gap = paired_gaps(truth[ok], {"auc": (simulated[ok], real[ok])})["auc"]
    excludes_zero = gap["ci95"][0] > 0 or gap["ci95"][1] < 0
    return {
        "scenario": vars(scenario),
        "nights": int(ok.sum()),
        "auc_real_minus_simulated": gap,
        "reading": "écart à signaler dans la note de faisabilité" if excludes_zero else "aucun écart démontré",
    }


# --- Question 2 ---------------------------------------------------------------------------------------------


def stratified_draws(truth: np.ndarray) -> list[np.ndarray]:
    """Patients retirés avec remise dans chaque classe : l'effectif par classe ne change pas."""
    rng = np.random.default_rng(SEED)
    classes = [np.flatnonzero(truth == label) for label in (True, False)]
    return [np.concatenate([rng.choice(rows, len(rows)) for rows in classes]) for _ in range(N_BOOT)]


MEASURES = {
    "auc": lambda truth, score: float(roc_auc_score(truth, score)),
    "sensitivity": lambda truth, predicted: float(predicted[truth].mean()),
    "specificity": lambda truth, predicted: float((~predicted[~truth]).mean()),
}


def paired_gaps(truth: np.ndarray, pairs: dict[str, tuple[np.ndarray, np.ndarray]]) -> dict:
    """Écart (second − premier) de chaque mesure, IC 95 % par bootstrap apparié, stratifié par classe."""
    draws, result = stratified_draws(truth), {}
    for name, (first, second) in pairs.items():
        measure = MEASURES[name]
        gaps = [measure(truth[r], second[r]) - measure(truth[r], first[r]) for r in draws]
        result[name] = {"diff": measure(truth, second) - measure(truth, first), "ci95": percentile_ci(gaps)}
    return result


def decision(truth: np.ndarray, predicted: np.ndarray, with_verdict: bool) -> dict:
    result = judge(truth, predicted)
    if not with_verdict:
        result.pop("success_criterion")
    return result


def subgroup_table(truth, predicted, labels) -> dict:
    """Comptes par sous-groupe (sévérité, peau), sans intervalle."""
    labels = np.asarray(labels)
    return {str(k): proportions(truth[labels == k], predicted[labels == k]) for k in sorted(set(labels.tolist()))}


def screening_question(nights: list[dict], folds: dict[str, int], placement: str, verdict_allowed: bool) -> dict:
    """ODI du capteur : seuil adapté en plis croisés, seuil de la phase A sans réglage, ODI de la polysomnographie."""
    nights = [n for n in nights if np.isfinite(n["odi"])]
    ahi = np.array([n["ahi"] for n in nights], float)
    truth = ahi >= AHI_CUTOFF
    positives, negatives = int(truth.sum()), int((~truth).sum())
    level = publication_level(positives, negatives)
    allowed = bool(verdict_allowed and level == "verdict")
    # Effectif suffisant n'est pas verdict autorisé (lecture secondaire, autre emplacement, identifiants instables).
    result = {
        "nights": len(nights),
        "positive_15": positives,
        "level": "description" if level == "verdict" and not allowed else level,
        "sample_allows_verdict": level == "verdict",
        "verdict_allowed": allowed,
    }
    if level == "question 1 seulement":
        return {k: v for k, v in result.items() if k in ("nights", "positive_15", "level")}
    score = np.array([n["odi"] for n in nights], float)
    psg = np.array([n["psg_odi"] for n in nights], float)
    fold = np.array([folds[n["patient"]] for n in nights])
    ok = np.isfinite(psg)
    result["auc"] = auc_or_none(truth, score)
    result["transfert_sans_reglage"] = {
        "threshold": PHASE_A_THRESHOLDS[placement],
        **decision(truth, score >= PHASE_A_THRESHOLDS[placement], False),
    }
    result["psg_au_seuil_A0"] = {
        "threshold": PSG_THRESHOLD,
        "auc": auc_or_none(truth[ok], psg[ok]),
        **decision(truth[ok], psg[ok] >= PSG_THRESHOLD, False),
    }
    if not all(two_classes(truth[fold == k]) for k in (0, 1)):
        result["adaptation_du_seuil"] = "non calculable"
        return result
    predicted, thresholds = cross_fitted(score, truth, fold)
    classes = np.array(["<5", "5-15", "15-30", ">=30"])[severity(ahi)]
    adapted = {
        "thresholds_by_fold": thresholds,
        **decision(truth, predicted, allowed),
        "by_severity": subgroup_table(truth, predicted, classes),
    }
    if any(n["skin"] for n in nights):
        adapted["by_skin"] = subgroup_table(truth, predicted, [n["skin"] or "non renseignée" for n in nights])
    patients = np.array([n["group"] != "temoin" for n in nights], bool)
    if not patients.all():  # des témoins sans symptôme facilitent la séparation des classes
        adapted["sans_les_temoins"] = {
            "auc": auc_or_none(truth[patients], score[patients]),
            **decision(truth[patients], predicted[patients], False),
        }
    result["adaptation_du_seuil"] = adapted
    result["decisions"] = {n["patient"]: bool(p) for n, p in zip(nights, predicted, strict=True)}
    return result


def compare_placements(nights: dict[str, list[dict]], screening: dict[str, dict]) -> dict:
    """Écarts entre emplacements sur les patients dont la nuit est valide aux deux. Descriptif."""
    ready = {}
    for p, rows in nights.items():
        decisions = screening[p].get("decisions", {})
        ready[p] = {n["patient"]: {**n, "decision": decisions[n["patient"]]} for n in rows if n["patient"] in decisions}
    result = {}
    for a, b in combinations([p for p in ready if ready[p]], 2):
        both = sorted(set(ready[a]) & set(ready[b]))
        truth = np.array([ready[a][s]["ahi"] >= AHI_CUTOFF for s in both], bool)
        entry = {"patients": len(both), "positive_15": int(truth.sum())}
        if both and two_classes(truth):
            scores = tuple(np.array([ready[p][s]["odi"] for s in both], float) for p in (a, b))
            decisions = tuple(np.array([ready[p][s]["decision"] for s in both], bool) for p in (a, b))
            entry |= paired_gaps(truth, {"auc": scores, "sensitivity": decisions, "specificity": decisions})
        result[f"{b}_moins_{a}"] = entry
    return result


def final_reading(screening: dict, placement: str, placements: list[str]) -> str:
    """Conséquence fixée dans le plan pour la lecture principale."""
    adapted = screening.get("adaptation_du_seuil")
    if not isinstance(adapted, dict) or "success_criterion" not in adapted:
        return "sans verdict : description seulement"
    criterion = adapted["success_criterion"]
    if criterion["success"]:
        transfer = screening["transfert_sans_reglage"]["bootstrap_ci95"]
        lows = (transfer["sensitivity"][0], transfer["specificity"][0])
        alone = all(low is not None and low > criterion["lower_bound"] for low in lows)
        suffix = ", et aussi sans réglage" if alone else ""
        return f"critère atteint après adaptation du seuil, au {placement}{suffix}"
    if placements == ["poignet"]:
        return "critère non atteint au poignet : la piste passe au bras ou au doigt"
    return f"critère non atteint au {placement} : l'oxymètre de laboratoire reste la référence"


# --- Passage ------------------------------------------------------------------------------------------------


def load_nights(folder: Path, checked: dict, placement: str, reading: str) -> list[dict]:
    source, sparse = checked["source"], placement in checked["sparse"]
    nights = []
    for name, state in checked["status"][placement][reading].items():
        if state != KEPT:
            continue
        signals = load_signals(folder, name, source["placements"])
        sensor, _ = prepare_sensor(signals[placement], sparse)
        psg = in_range(signals["psg"])
        patient = source["patients"][name]
        nights.append(
            {
                "patient": name,
                **{key: patient[key] for key in ("ahi", "group", "skin")},
                "sensor": sensor,
                "psg": psg,
                "odi": float("nan") if sparse else odi(sensor),
                "psg_odi": odi(psg),
            }
        )
    return nights


def analyse(folder: Path, checked: dict) -> tuple[dict, dict]:
    """(rapport publiable, valeurs par patient)."""
    source = checked["source"]
    folds, principal = patient_folds(source), source["placements"][0]
    report, private = {"emplacement_principal": principal}, {}
    for reading in READINGS:
        nights = {p: load_nights(folder, checked, p, reading) for p in source["placements"]}
        sensor = {p: sensor_question(nights[p], p) for p in nights}
        screening = {
            p: screening_question(
                nights[p],
                folds,
                p,
                verdict_allowed=reading == "principale" and p == principal and source["stable_ids"],
            )
            for p in nights
        }
        placements = {}
        for p in nights:
            enough = screening[p]["level"] != "question 1 seulement"
            placements[p] = {
                **counts(source, checked["status"][p][reading]),
                "question_1": {k: v for k, v in sensor[p].items() if k != "names"},
                "question_2": {k: v for k, v in screening[p].items() if k != "decisions"},
                "contre_epreuve": counter_test(nights[p], sensor[p]) if enough else None,
            }
        report[reading] = {"placements": placements, "comparaisons": compare_placements(nights, screening)}
        if reading == "principale":
            report["lecture"] = final_reading(screening[principal], principal, source["placements"])
            for p in nights:
                private[f"{p}/patient"] = np.array([n["patient"] for n in nights[p]], dtype=str)
                for key in ("ahi", "odi", "psg_odi"):
                    private[f"{p}/{key}"] = np.array([n[key] for n in nights[p]], float)
    return report, private


def reception_blocker(text: str, name: str, sha: str) -> str | None:
    """Section « ## Réception : <nom> » exacte et unique, avec l'empreinte une seule fois, dans cette section seule."""
    lines = text.splitlines()
    heading = f"## Réception : {name}"
    starts = [i for i, line in enumerate(lines) if line.strip() == heading]
    if len(starts) != 1:
        return f"section « Réception : {name} » absente ou en double dans le plan"
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = "\n".join(lines[starts[0] : end])
    if section.count(sha) != 1 or text.count(sha) != 1:
        return f"empreinte {sha} absente de la section « Réception : {name} », ou présente ailleurs"
    return None


def precheck(folder: Path) -> dict:
    """Structure, plan et code : aucune erreur de capteur ni aucun ODI."""
    try:
        checked = structure(folder)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Source illisible : {type(error).__name__} {error}") from error
    if checked["problems"]:
        raise SystemExit(f"{len(checked['problems'])} problème(s) :\n" + "\n".join(checked["problems"][:5]))
    source, paths = checked["source"], outputs(checked["source"]["name"])
    sha = data_sha256(folder, source["patients"])
    environment, blockers = run_environment(ROOT), []
    text = PLAN.read_text(encoding="utf-8")
    if blocker := reception_blocker(text, source["name"], sha):
        blockers.append(blocker)
    if uncommitted([*CODE, PLAN.relative_to(ROOT)]) or environment["code_modified"] is not False:
        blockers.append("code ou plan non commité")
    if any(p.exists() for p in paths.values()):
        blockers.append("passage déjà fait ou commencé pour cette source")
    if not ignored_by_git(paths["private"]) or not ignored_by_git(folder):
        blockers.append("données ou sortie par patient dans un chemin suivi par Git")
    return {**checked, "data_sha256": sha, "environment": environment, "blockers": blockers, "paths": paths}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="Dossier au format de src/data/phase_b_source.py")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args.data)
    source, paths = checked["source"], checked["paths"]
    for p in source["placements"]:
        print(p, json.dumps(counts(source, checked["status"][p]["principale"]), ensure_ascii=False))
    print(f"Cotation : {source['reference']} ; empreinte {checked['data_sha256']}")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun résultat calculé.")
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "data_sha256": checked["data_sha256"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(paths["marker"], state, paths["out"]):
        report, private = analyse(args.data, checked)
        for path in (paths["private"], paths["out"]):
            path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(paths["private"], **private)
        report = {
            "kind": "phase_b_capteur_reel",
            **state,
            "source": source["name"],
            "reference": source["reference"],
            "identifiant_stable": source["stable_ids"],
            "odi_non_calculable": checked["sparse"],
            **report,
            "private_sha256": file_sha256(paths["private"]),
            "environment": checked["environment"],
        }
        write_json_atomic(paths["out"], report)
    print(report["lecture"])


if __name__ == "__main__":
    main()
