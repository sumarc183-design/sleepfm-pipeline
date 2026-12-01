"""Seuil recalé et ODI pour l'IAH, confirmés sur 800 nuits SHHS-1 jamais vues (plan du 1er décembre 2026).

Deux temps, chacun une seule fois :

1. `--fit` : sur les 1 349 nuits du passage du 1er décembre (sorties privées de
   `evaluate_shhs1_rule.py`, vérifiées par empreinte), ajuste puis fige trois candidats :
   - **C** : IAH estimé par la règle MESA (`a`, `b` inchangés), seuil recalé ;
   - **A** : ODI 3 % seul, avec un seuil ;
   - **B** : régression logistique sur `log1p(max(IAH estimé, 0))` et `log1p(ODI)`, variables réduites
     sur la calibration, seuil choisi sur les prédictions hors pli (5 plis, graine 42).
   Chaque seuil maximise la moyenne de la sensibilité et de la spécificité (à égalité, le plus bas).
2. Passage unique sur `configs/nsrr_shhs1_eval800.json`, avec l'empreinte de la règle figée inscrite
   ci-dessous (`RECALIBRATED_RULE_SHA256`). Il rend trois verdicts : C, B (bornes basses ≥ 60 %), puis
   l'apport des embeddings, B contre A (moyenne sensibilité-spécificité, bootstrap apparié).

Garde-fous repris de `evaluate_shhs1_rule.py` : plan, code et échantillon commités, précontrôle complet
sans prédiction, sorties par nuit dans `prive/`, marqueur de passage unique dans `results/nsrr_runs/`.

    python scripts/evaluate_shhs1_recalibrated.py --fit             # après validation du plan
    python scripts/evaluate_shhs1_recalibrated.py --precheck-only
    python scripts/evaluate_shhs1_recalibrated.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.embed_nsrr import subject_list  # noqa: E402
from scripts.evaluate_nsrr_ahi import (  # noqa: E402
    APPROVED_SUBJECTS,
    MARKER_DIR,
    MIN_NIGHTS_PER_CLASS,
    SUCCESS_LOWER_BOUND,
    annotation_problems,
    clopper_pearson,
    constant_channels,
    ignored_by_git,
    load_frozen,
    official_reference,
    subject_number,
    uncommitted,
)
from scripts.evaluate_shhs1_rule import (  # noqa: E402
    OFFICIAL_COLUMNS,
    PRIMARY,
    SHHS_COVARIATES,
    check_sample_embeddings,
    csv_columns,
    load_rule,
    night_values,
    proportions,
    shhs_covariates,
    shhs_odi,
    verdict,
)
from src.data.ahi import AHI_CUTOFF, bootstrap_draws, percentile_ci  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/plans/Plan seuil recalibré et ODI IAH SHHS-1 01-12.md"
SAMPLE = ROOT / "configs/nsrr_shhs1_eval800.json"
SAMPLE_SHA256 = "b2338711ff609c14df0aeb00698dd3c1b3f8732fb085e51fd63d8d39b94abcbf"
SAMPLE_SIZE = 800
CALIBRATION_SAMPLE = ROOT / "configs/nsrr_shhs1_sample1600.json"
# Passage du 1er décembre : marqueur commité et rapport privé qu'il désigne.
CALIBRATION_MARKER = ROOT / "results/nsrr_runs/shhs1-regle_mesa-869822fd7566-baf28370c8c0.json"
CALIBRATION_REPORT = ROOT / "prive/resultats/shhs1_regle_mesa.json"
RULE_PATH = ROOT / "prive/regle_shhs1_recalibree/regle.json"
# Règle figée par `--fit` le 1er décembre 2026, avant toute lecture des 800 nuits.
RECALIBRATED_RULE_SHA256: str | None = "92c7851abec8d4d001d14c12ea30776d7b90047f791d7d1bdd11f615fe01133e"
N_BOOT = 1000
SEED = 42
N_FOLDS = 5
CODE = (
    "scripts/evaluate_shhs1_recalibrated.py",
    "scripts/evaluate_shhs1_rule.py",
    "scripts/evaluate_nsrr_ahi.py",
    "src/data/ahi.py",
    "src/data/nsrr_annotations.py",
)


# --- Ajustement (calibration) -------------------------------------------------------------------


def best_threshold(score, truth) -> float:
    """Seuil (décision `score >= seuil`) qui maximise la moyenne sensibilité-spécificité ; à égalité, le plus bas."""
    score, truth = np.asarray(score, float), np.asarray(truth, bool)
    if not (truth.any() and (~truth).any()):
        raise ValueError("Calibration sans les deux classes")
    best, chosen = -1.0, None
    for threshold in np.unique(score):
        predicted = score >= threshold
        balanced = (predicted[truth].mean() + (~predicted[~truth]).mean()) / 2
        if balanced > best + 1e-12:
            best, chosen = balanced, float(threshold)
    return chosen


def features_b(estimated_ahi, odi) -> np.ndarray:
    return np.column_stack([np.log1p(np.clip(estimated_ahi, 0, None)), np.log1p(odi)])


def fit_rules(estimated_ahi, odi, truth) -> dict:
    """Candidats C, A et B ajustés sur la calibration seule (plan du 1er décembre)."""
    estimated_ahi, odi, truth = np.asarray(estimated_ahi, float), np.asarray(odi, float), np.asarray(truth, bool)
    ok = np.isfinite(odi)
    X = features_b(estimated_ahi[ok], odi[ok])
    y = truth[ok]
    mean, std = X.mean(axis=0), X.std(axis=0)
    Z = (X - mean) / std
    out_of_fold = np.empty(len(y))
    for train, test in StratifiedKFold(N_FOLDS, shuffle=True, random_state=SEED).split(Z, y):
        model = LogisticRegression(max_iter=1000).fit(Z[train], y[train])
        out_of_fold[test] = model.predict_proba(Z[test])[:, 1]
    final = LogisticRegression(max_iter=1000).fit(Z, y)
    return {
        "C": {"variable": "estimated_ahi", "threshold": best_threshold(estimated_ahi, truth)},
        "A": {"variable": "odi", "threshold": best_threshold(odi[ok], y)},
        "B": {
            "variables": ["log1p(max(estimated_ahi, 0))", "log1p(odi)"],
            "mean": mean.tolist(),
            "std": std.tolist(),
            "coef": final.coef_[0].tolist(),
            "intercept": float(final.intercept_[0]),
            "threshold": best_threshold(out_of_fold, y),
        },
        "calibration_nights": {"all": len(truth), "with_odi": int(ok.sum()), "positive_15": int(truth.sum())},
    }


def predict(rules: dict, estimated_ahi, odi) -> dict:
    """Décisions booléennes ; A et B valent `None` là où l'ODI manque (masque `with_odi`)."""
    estimated_ahi, odi = np.asarray(estimated_ahi, float), np.asarray(odi, float)
    ok = np.isfinite(odi)
    b = rules["B"]
    Z = (features_b(estimated_ahi[ok], odi[ok]) - np.asarray(b["mean"])) / np.asarray(b["std"])
    probability = 1 / (1 + np.exp(-(Z @ np.asarray(b["coef"]) + b["intercept"])))
    return {
        "with_odi": ok,
        "C": estimated_ahi >= rules["C"]["threshold"],
        "A": odi[ok] >= rules["A"]["threshold"],
        "B": probability >= b["threshold"],
        "probability_B": probability,  # score continu, pour la seconde lecture hors verdict
    }


def calibration_nights(report_path: Path = CALIBRATION_REPORT, marker_path: Path = CALIBRATION_MARKER) -> dict:
    """Nuits du passage du 1er décembre, vérifiées par empreinte (marqueur -> rapport -> nuits)."""
    marker = json.loads(marker_path.read_text(encoding="utf-8"))
    if marker.get("state") != "completed" or file_sha256(report_path) != marker["report_sha256"]:
        raise ValueError("Rapport du 1er décembre différent de celui du marqueur")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    nights_path = report_path.with_name(report["artifacts"]["nights.npz"]["file"])
    if file_sha256(nights_path) != report["artifacts"]["nights.npz"]["sha256"]:
        raise ValueError("Nuits du 1er décembre différentes de celles du rapport")
    with np.load(nights_path) as data:
        nights = {k: data[k] for k in ("subject", "estimated_ahi", PRIMARY, "score_odi")}
    if len(nights["subject"]) != report["nights"]["evaluated"]:
        raise ValueError("Nombre de nuits de calibration inattendu")
    return nights | {"report_sha256": marker["report_sha256"]}


def fit(rule_path: Path = RULE_PATH) -> str:
    if rule_path.exists():
        raise ValueError(f"Règle déjà figée ({rule_path.name}) : un seul ajustement")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT)])
    if dirty:
        raise ValueError(f"Plan ou code non commités (plan validé requis) : {dirty}")
    nights = calibration_nights()
    rules = fit_rules(nights["estimated_ahi"], nights["score_odi"], nights[PRIMARY] >= AHI_CUTOFF)
    rules |= {
        "plan_sha256": file_sha256(PLAN),
        "calibration_report_sha256": nights["report_sha256"],
        "mesa_rule_sha256": json.loads(CALIBRATION_MARKER.read_text(encoding="utf-8"))["rule_sha256"],
    }
    rule_path.parent.mkdir(parents=True, exist_ok=True)
    with rule_path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(rules, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    return file_sha256(rule_path)


# --- Passage unique (évaluation) ----------------------------------------------------------------


def eval_subjects(path: Path, expected_sha: str = SAMPLE_SHA256) -> tuple[list[str], str]:
    """Liste des 800 nuits : empreinte, taille, tirage dans la liste figée, disjointe de la calibration."""
    if file_sha256(path) != expected_sha:
        raise ValueError("Liste d'évaluation différente de celle du 1er décembre")
    data = json.loads(path.read_text(encoding="utf-8"))
    full, full_sha = APPROVED_SUBJECTS["shhs1"]
    if data["source_sha256"] != full_sha or file_sha256(full) != full_sha:
        raise ValueError("Liste d'évaluation non tirée dans la liste SHHS-1 figée")
    subjects = data["subjects"]
    if len(subjects) != SAMPLE_SIZE or len(set(subjects)) != len(subjects):
        raise ValueError(f"Liste d'évaluation invalide ({len(subjects)} nuits)")
    if not set(subjects) <= set(subject_list(full, "shhs1")[0]):
        raise ValueError("Nuits d'évaluation hors de la liste figée")
    calibration = json.loads(CALIBRATION_SAMPLE.read_text(encoding="utf-8"))["subjects"]
    if set(subjects) & set(calibration):
        raise ValueError("Nuits d'évaluation déjà vues à la calibration")
    return subjects, file_sha256(path)


def load_recalibrated(path: Path, expected_sha: str | None) -> dict:
    if expected_sha is None:
        raise ValueError("Règle recalée non figée : lancer --fit, puis inscrire son empreinte")
    if file_sha256(path) != expected_sha:
        raise ValueError("Règle recalée différente de la règle figée")
    return json.loads(path.read_text(encoding="utf-8"))


def safe_ci(values) -> list[float] | None:
    """IC percentile, ou `None` si aucun tirage n'est valide (sous-ensemble vide ou à une seule classe)."""
    return percentile_ci(values) if len(values) else None


def bootstrap_decision(truth, predicted, draws) -> dict:
    sens, spec = [], []
    for rows in draws:
        t, p = truth[rows], predicted[rows]
        if t.all() or not t.any():
            continue
        sens.append(float(p[t].mean()))
        spec.append(float((~p[~t]).mean()))
    none = [None, None]  # `verdict` lit la borne basse ; `class_verdict` traite `None`
    return {
        "sensitivity": safe_ci(sens) or none,
        "specificity": safe_ci(spec) or none,
        "valid_draws": len(sens),
    }


def two_classes(truth) -> bool:
    return bool(truth.any() and (~truth).any())


def balanced(truth, predicted) -> float:
    return float((predicted[truth].mean() + (~predicted[~truth]).mean()) / 2)


def judge(truth, predicted) -> dict:
    """Verdict d'un candidat aux seuils figés : mêmes critères que les passages précédents.

    Un sous-ensemble vide ou à une seule classe donne « non concluant », sans erreur (audit du 1er décembre).
    """
    truth, predicted = np.asarray(truth, bool), np.asarray(predicted, bool)
    positives, negatives = int(truth.sum()), int((~truth).sum())
    draws = bootstrap_draws(len(truth), N_BOOT, SEED) if len(truth) else []
    ci = bootstrap_decision(truth, predicted, draws)
    counts = proportions(truth, predicted)
    return {
        "nights": len(truth),
        "positive_15": positives,
        **counts,
        "bootstrap_ci95": ci,
        "clopper_pearson_ci95": {
            "sensitivity": clopper_pearson(counts["true_positive"], positives),
            "specificity": clopper_pearson(counts["true_negative"], negatives),
        },
        "success_criterion": {
            "lower_bound": SUCCESS_LOWER_BOUND,
            "min_nights_per_class": MIN_NIGHTS_PER_CLASS,
            **verdict(ci, positives, negatives),
        },
    }


def added_value(truth, predicted_b, predicted_a) -> dict:
    """B contre A sur les mêmes nuits : différence de moyenne sensibilité-spécificité, bootstrap apparié.

    Sans gain démontré (borne basse ≤ 0), la conclusion est « aucun gain démontré », pas une équivalence.
    """
    truth = np.asarray(truth, bool)
    if not two_classes(truth):
        return {"computable": False, "nights": len(truth), "embeddings_add_value": False}
    differences = []
    for rows in bootstrap_draws(len(truth), N_BOOT, SEED):
        t = truth[rows]
        if t.all() or not t.any():
            continue
        differences.append(balanced(t, predicted_b[rows]) - balanced(t, predicted_a[rows]))
    ci = safe_ci(differences)
    return {
        "computable": True,
        "nights": len(truth),
        "balanced_b": balanced(truth, predicted_b),
        "balanced_a": balanced(truth, predicted_a),
        "difference_b_minus_a": balanced(truth, predicted_b) - balanced(truth, predicted_a),
        "difference_ci95": ci,
        "valid_draws": len(differences),
        "embeddings_add_value": ci is not None and ci[0] > 0,
    }


def auc_or_none(truth, score) -> float | None:
    return float(roc_auc_score(truth, score)) if two_classes(np.asarray(truth, bool)) else None


def fmt(value) -> str:
    return "n.c." if value is None else f"{value:.3f}"


def precheck(args) -> dict:
    """Tout ce qui se vérifie sans prédiction ni IAH. Lève une erreur sinon."""
    outputs = {ext: Path(f"{args.out}.{ext}") for ext in ("json", "nights.npz", "code.zip")}
    if any(p.exists() for p in outputs.values()):
        raise ValueError("Sortie existante : la confirmation ne se lance qu'une fois")
    trackable = [str(p) for p in outputs.values() if not ignored_by_git(p)]
    if trackable:
        raise ValueError(f"Sorties par nuit dans un chemin suivi par Git : {trackable} (utiliser prive/)")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT), SAMPLE.relative_to(ROOT)])
    if dirty:
        raise ValueError(f"Code, plan ou échantillon non commités : {dirty}")
    rules = load_recalibrated(args.rule, args.expected_rule_sha)
    if rules["plan_sha256"] != file_sha256(PLAN):  # audit du 1er décembre : règle et plan liés
        raise ValueError("Plan modifié depuis le gel de la règle")
    mesa_rule = load_rule(args.mesa_rule, rules["mesa_rule_sha256"])
    frozen = load_frozen(
        ROOT / "results/respiratory_ahi_physionet2018.json",
        ROOT / "results/respiratory_baseline_physionet2018.json",
        ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json",
    )
    subjects, sample_sha = eval_subjects(args.sample)
    extraction = check_sample_embeddings(args.embeddings, subjects, frozen["checkpoints"])
    xml = {s: (args.annotations_dir / args.xml_pattern.format(subject=s),) for s in extraction["done"]}
    absent = sorted(s for s, paths in xml.items() if not paths[0].exists())
    if absent:
        raise ValueError(f"Annotations absentes : {absent[:5]}")
    annotation_sha = {s: {p.name: file_sha256(p) for p in paths} for s, paths in xml.items()}
    unreadable = {}
    for subject, paths in xml.items():
        problem = annotation_problems("shhs1", paths, extraction["records"][subject])
        if problem:
            unreadable[subject] = problem
    constant = constant_channels(extraction["records"])
    if constant:
        raise ValueError(f"{len(constant)} nuit(s) avec une voie constante non signalée par OSF : décision à prendre")
    official = official_reference(args.official_csv, "nsrrid", OFFICIAL_COLUMNS)
    absent_columns = sorted({"nsrrid", *SHHS_COVARIATES} - set(csv_columns(args.official_csv)))
    if absent_columns:
        raise ValueError(f"{args.official_csv.name} : colonnes absentes {absent_columns}")
    # Conversion numérique avant le marqueur (audit du 1er décembre) : une entrée malformée arrête le
    # précontrôle, pas le passage unique. Une case vide reste une valeur manquante (NaN).
    try:
        covariates = shhs_covariates(args.official_csv)
    except ValueError as exc:
        raise ValueError(f"{args.official_csv.name} : valeur non numérique ({exc})") from exc
    marker = args.marker_dir / f"shhs1-recalibree-{sample_sha[:12]}-{args.expected_rule_sha[:12]}.json"
    if marker.exists():
        raise ValueError(f"Confirmation déjà lancée ({marker.name}) : un seul passage")
    return {
        "outputs": outputs,
        "rules": rules,
        "rule": mesa_rule,  # nom attendu par `night_values`
        "subjects": subjects,
        "sample_sha": sample_sha,
        "extraction": extraction,
        "xml": xml,
        "annotation_sha": annotation_sha,
        "unreadable": unreadable,
        "official": official,
        "covariates": covariates,
        "marker": marker,
    }


def evaluate(args, checked: dict) -> dict:
    rows, excluded = {}, dict(checked["extraction"]["rejected"]) | checked["unreadable"]
    for subject in checked["extraction"]["done"]:
        if subject in checked["unreadable"]:
            continue
        row = night_values(args, checked, subject)
        if "excluded" in row:
            excluded[subject] = row["excluded"]
        else:
            rows[subject] = row
    subjects = sorted(rows)
    table = checked["covariates"]
    blank = dict.fromkeys(SHHS_COVARIATES, np.nan)
    night = {"subject": np.array(subjects, dtype=str)}
    for key in ("estimated_ahi", PRIMARY):
        night[key] = np.array([rows[s][key] for s in subjects], dtype=float)
    night["odi"] = np.array([shhs_odi(table.get(subject_number(s), blank)) for s in subjects], dtype=float)
    truth = night[PRIMARY] >= AHI_CUTOFF
    decisions = predict(checked["rules"], night["estimated_ahi"], night["odi"])
    ok = decisions["with_odi"]
    for name in ("C", "A", "B"):
        full = np.full(len(subjects), np.nan)
        full[ok if name != "C" else slice(None)] = decisions[name]
        night[f"decision_{name}"] = full
    night["probability_B"] = np.full(len(subjects), np.nan)
    night["probability_B"][ok] = decisions["probability_B"]
    report = {
        "kind": "shhs1_recalibrated_confirmation",
        "cohort": "shhs1",
        "plan_sha256": file_sha256(PLAN),
        "rule_sha256": args.expected_rule_sha,
        "sample_sha256": checked["sample_sha"],
        "official_csv_sha256": file_sha256(args.official_csv),
        "nights": {
            "sample": len(checked["subjects"]),
            "evaluated": len(subjects),
            "with_odi": int(ok.sum()),
            "positive_15": int(truth.sum()),
            "excluded": len(excluded),
            "exclusion_reasons": sorted({reason.split(" :")[0] for reason in excluded.values()}),
        },
        "thresholds": {k: checked["rules"][k]["threshold"] for k in ("C", "A", "B")},
        "C_recalibrated_threshold": judge(truth, decisions["C"]),
        "B_embeddings_and_odi": judge(truth[ok], decisions["B"]),
        "A_odi_alone": judge(truth[ok], decisions["A"]),  # référence de la comparaison, sans verdict propre
        "B_versus_A": added_value(truth[ok], decisions["B"], decisions["A"]),
        "secondary_reading": {  # hors verdict : scores continus, même nuits que chaque candidat
            "status": "seconde lecture, hors plan de décision",
            "auc_C_estimated_ahi": auc_or_none(truth, night["estimated_ahi"]),
            "auc_A_odi": auc_or_none(truth[ok], night["odi"][ok]),
            "auc_B_probability": auc_or_none(truth[ok], decisions["probability_B"]),
        },
        "environment": run_environment(),
    }
    outputs = checked["outputs"]
    outputs["json"].parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(outputs["nights.npz"], **night)
    with zipfile.ZipFile(outputs["code.zip"], "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in CODE:
            archive.write(ROOT / path, path)
        archive.write(PLAN, PLAN.name)
    report["code_files"] = {p: file_sha256(ROOT / p) for p in CODE}
    report["artifacts"] = {
        ext: {"file": p.name, "sha256": file_sha256(p)} for ext, p in outputs.items() if ext != "json"
    }
    write_json_atomic(outputs["json"], report)
    for key in ("C_recalibrated_threshold", "B_embeddings_and_odi"):
        r, crit = report[key], report[key]["success_criterion"]
        print(
            f"{key} : sensibilité {fmt(r['sensitivity'])} (borne basse {fmt(crit['sensitivity_lower'])}), "
            f"spécificité {fmt(r['specificity'])} (borne basse {fmt(crit['specificity_lower'])}) ; {crit['verdict']}"
        )
    gain = report["B_versus_A"]
    if gain["computable"]:
        diff, ci, added = gain["difference_b_minus_a"], gain["difference_ci95"], gain["embeddings_add_value"]
        print(f"B - A : {diff:+.3f} {ci} ; gain démontré : {added}")
    else:
        print("B - A : non calculable (sous-ensemble à une seule classe)")
    return report


def run(args) -> dict:
    checked = precheck(args)
    marker = checked["marker"]
    state = {
        "state": "started",
        "cohort": "shhs1",
        "sample_sha256": checked["sample_sha"],
        "rule_sha256": args.expected_rule_sha,
        "plan_sha256": file_sha256(PLAN),
    }
    marker.parent.mkdir(parents=True, exist_ok=True)
    with marker.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle)
    try:
        report = evaluate(args, checked)
    except BaseException as exc:
        write_json_atomic(marker, state | {"state": "failed", "error": type(exc).__name__})
        raise
    write_json_atomic(marker, state | {"state": "completed", "report_sha256": file_sha256(checked["outputs"]["json"])})
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/nsrr_shhs1")
    parser.add_argument("--annotations-dir", type=Path, default=ROOT / "data/nsrr/shhs1/annotations-events-nsrr")
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument("--official-csv", type=Path, default=ROOT / "data/nsrr/shhs1/datasets/shhs1-dataset-0.21.0.csv")
    parser.add_argument("--mesa-rule", type=Path, default=ROOT / "prive/regle_mesa/regle_mesa.json")
    parser.add_argument("--out", type=Path, default=ROOT / "prive/resultats/shhs1_recalibree")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fit", action="store_true")
    mode.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    if args.fit:
        print(f"Règle figée : {RULE_PATH.relative_to(ROOT)} sha256={fit()}")
        return
    # Échantillon, règle et registre des marqueurs imposés : non modifiables en ligne de commande.
    args.sample, args.rule, args.expected_rule_sha, args.marker_dir = (
        SAMPLE,
        RULE_PATH,
        RECALIBRATED_RULE_SHA256,
        MARKER_DIR,
    )
    if args.precheck_only:
        checked = precheck(args)
        summary = {
            "precheck": "réussi",
            "sample": len(checked["subjects"]),
            "done": len(checked["extraction"]["done"]),
            "rejected": len(checked["extraction"]["rejected"]),
            "annotations_unreadable": len(checked["unreadable"]),
            "marker": checked["marker"].name,
        }
        print(json.dumps(summary, indent=1, ensure_ascii=False))
        return
    run(args)


if __name__ == "__main__":
    main()
