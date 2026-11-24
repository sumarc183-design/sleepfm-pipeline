"""Confirmation sur SHHS-1 de la règle d'IAH réapprise sur MESA (plan du 24 novembre 2026), un seul passage.

La règle est figée dans `prive/regle_mesa/regle_mesa.json` et contrôlée par son empreinte : sonde OSF
réapprise, seuil de fenêtre, droite `IAH = a + b·x`, puis décision IAH estimé ≥ 15. Elle est appliquée
sans aucun réajustement aux 1 600 nuits tirées au sort (`configs/nsrr_shhs1_sample1600.json`).

- Référence principale : `ahi_a0h3` (IAH officiel NSRR, 3 %). Secondaires : `ahi_a0h4` et la référence
  du 13 novembre (événements XML par heure de sommeil).
- Critère : bornes basses des IC 95 % bootstrap (1 000 tirages par nuit, graine 42) de la sensibilité et
  de la spécificité au-dessus de 60 %, avec au moins 80 nuits par classe ; IC de Clopper-Pearson en
  complément.
- Comparaisons de référence (hors verdict) : démographie ajustée sur MESA, ODI 3 % de SHHS-1.

Mêmes garde-fous que `evaluate_nsrr_ahi.py` : précontrôle complet sans aucune prédiction, sorties par
nuit dans un chemin ignoré par Git, marqueur de passage unique dans `results/nsrr_runs/`.

    python scripts/evaluate_shhs1_rule.py --precheck-only
    python scripts/evaluate_shhs1_rule.py            # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import zipfile
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.embed_nsrr import expected_contract, subject_list  # noqa: E402
from scripts.evaluate_nsrr_ahi import (  # noqa: E402
    APPROVED_SUBJECTS,
    MARKER_DIR,
    MIN_NIGHTS_PER_CLASS,
    RESPIRATORY_RULE,
    SUCCESS_LOWER_BOUND,
    XML_OVERRUN_TOLERANCE_S,
    annotation_problems,
    class_verdict,
    clopper_pearson,
    constant_channels,
    ignored_by_git,
    load_frozen,
    official_reference,
    read_stable,
    subject_number,
    uncommitted,
)
from src.data.ahi import AHI_CUTOFF, MIN_SLEEP_H, bootstrap_draws, percentile_ci, positive_rate  # noqa: E402
from src.data.ahi_secondary import secondary_reading  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import reference_ahi_nsrr  # noqa: E402
from src.data.nsrr_cache import EPOCH_S, check_cache  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/plans/Plan recalibration IAH MESA confirmation SHHS-1 24-11.md"
RULE_SHA256 = "baf28370c8c01744a82ce8202e06e761625d724360c965ab112eec1f9dc7207c"  # règle figée le 24-11
SAMPLE = ROOT / "configs/nsrr_shhs1_sample1600.json"
# Échantillon préenregistré (plan du 24-11) : empreinte et taille imposées (audit du 24-11).
SAMPLE_SHA256 = "869822fd7566b04a67f910d9036eef5e78183c715e3fc6ec684c12dab2cc5aa4"
SAMPLE_SIZE = 1600
MODELS = ("sleepfm", "osf")  # contrat des caches NSRR : les deux modèles sont extraits, seul OSF est utilisé
N_BOOT = 1000
SEED = 42
PRIMARY = "ahi_a0h3"
OFFICIAL_COLUMNS = ("ahi_a0h3", "ahi_a0h4")
SHHS_COVARIATES = ("age_s1", "gender", "bmi_s1", "ndes3ph", "slpprdp")
MESA_DEMOGRAPHY = ("sleepage5c", "gender1", "bmi5c")
CODE = (
    "scripts/evaluate_shhs1_rule.py",
    "scripts/evaluate_nsrr_ahi.py",
    "scripts/fit_mesa_ahi_rule.py",
    "src/data/ahi.py",
    "src/data/ahi_secondary.py",
    "src/data/nsrr_annotations.py",
)


def load_rule(path: Path, expected_sha: str = RULE_SHA256) -> dict:
    """Règle MESA figée : empreinte du JSON, puis empreinte du modèle qu'il désigne."""
    if file_sha256(path) != expected_sha:
        raise ValueError("Règle MESA différente de la règle figée le 24 novembre")
    rule = json.loads(path.read_text(encoding="utf-8"))
    model_path = path.with_name("regle_mesa.joblib")
    if file_sha256(model_path) != rule["model_sha256"]:
        raise ValueError("Modèle de la règle MESA modifié")
    bundle = joblib.load(model_path)
    if float(bundle["threshold"]) != float(rule["window_threshold"]):
        raise ValueError("Seuil de fenêtre différent de la règle figée")
    return {"model": bundle["model"], "threshold": float(rule["window_threshold"]), **rule["calibration"]}


def sample_subjects(path: Path, expected_sha: str = SAMPLE_SHA256) -> tuple[list[str], str]:
    """Échantillon préenregistré seulement : empreinte du fichier, taille, tirage dans la liste figée."""
    if file_sha256(path) != expected_sha:
        raise ValueError("Échantillon différent de l'échantillon préenregistré du 24 novembre")
    data = json.loads(path.read_text(encoding="utf-8"))
    full, full_sha = APPROVED_SUBJECTS["shhs1"]
    if data["source_sha256"] != full_sha or file_sha256(full) != full_sha:
        raise ValueError("Échantillon non tiré dans la liste SHHS-1 figée")
    subjects = data["subjects"]
    if len(subjects) != SAMPLE_SIZE:
        raise ValueError(f"Échantillon de {len(subjects)} nuits au lieu de {SAMPLE_SIZE}")
    if len(set(subjects)) != len(subjects) or not set(subjects) <= set(subject_list(full, "shhs1")[0]):
        raise ValueError("Échantillon invalide (doublons ou sujets hors liste)")
    return subjects, file_sha256(path)


def check_sample_embeddings(folder: Path, subjects: list[str], checkpoints: dict) -> dict:
    """Contrat de la cohorte complète, couverture exacte de l'échantillon ; chaque cache relu."""
    full, full_sha = APPROVED_SUBJECTS["shhs1"]
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    expected = expected_contract(
        "shhs1", full_sha, MODELS, checkpoints["sleepfm"], checkpoints["osf"], RESPIRATORY_RULE
    )
    wrong = sorted(k for k in expected.keys() | manifest.keys() if manifest.get(k) != expected.get(k))
    if wrong:
        raise ValueError(f"Embeddings SHHS-1 non conformes au contrat : {wrong}")
    done, rejected = [], {}
    for subject in subjects:
        npz, skipped = folder / f"{subject}.npz", folder / f"{subject}.skipped"
        if npz.exists() and skipped.exists():
            raise ValueError(f"{subject} : à la fois extrait et rejeté")
        if npz.exists():
            done.append(subject)
        elif skipped.exists():
            reason = skipped.read_text(encoding="utf-8").strip()
            if not reason:
                raise ValueError(f"{subject} : rejet sans motif")
            rejected[subject] = reason
    missing = sorted(set(subjects) - set(done) - set(rejected))
    if missing:
        raise ValueError(
            f"Extraction incomplète pour l'échantillon : {len(missing)} nuit(s), par exemple {missing[:3]}"
        )
    records = {s: check_cache(folder, s, MODELS) for s in done}
    return {"done": done, "rejected": rejected, "records": records}


def csv_columns(path: Path) -> list[str]:
    """Noms de colonnes seulement (aucune valeur lue)."""
    with path.open(newline="", encoding="utf-8") as handle:
        return next(csv.reader(handle), [])


def check_comparator_inputs(official_csv: Path, mesa_csv: Path) -> None:
    """Avant le marqueur (audit du 24-11) : fichiers et colonnes des comparaisons de référence."""
    for path, columns in ((official_csv, ("nsrrid", *SHHS_COVARIATES)), (mesa_csv, (*MESA_DEMOGRAPHY, PRIMARY))):
        if not path.exists():
            raise ValueError(f"Fichier des comparaisons absent : {path.name}")
        absent = sorted(set(columns) - set(csv_columns(path)))
        if absent:
            raise ValueError(f"{path.name} : colonnes absentes {absent}")


def shhs_covariates(path: Path) -> dict[int, dict[str, float]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    out = {}
    for row in rows:
        values = {}
        for column in SHHS_COVARIATES:
            text = (row.get(column) or "").strip()
            values[column] = float(text) if text else np.nan
        out[int(row["nsrrid"])] = values
    return out


def mesa_demography_model(path: Path) -> dict:
    """Régression logistique sur MESA complète (plan du 24-11) : âge, homme, IMC réduits sur MESA."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    X, y = [], []
    for row in rows:
        values = [(row.get(c) or "").strip() for c in (*MESA_DEMOGRAPHY, PRIMARY)]
        if all(values):
            X.append([float(v) for v in values[:3]])
            y.append(float(values[3]) >= AHI_CUTOFF)
    X, y = np.asarray(X), np.asarray(y)
    mean, std = X.mean(axis=0), X.std(axis=0)
    model = LogisticRegression(max_iter=1000).fit((X - mean) / std, y)
    return {"model": model, "mean": mean, "std": std, "nights": len(y)}


def shhs_demography(values: dict) -> list[float]:
    """Mêmes variables que MESA : âge, homme (1 si `gender` = 1), IMC (correspondance du 24-11)."""
    gender = values["gender"]
    male = np.nan if np.isnan(gender) else float(gender == 1)
    return [values["age_s1"], male, values["bmi_s1"]]


def shhs_odi(values: dict) -> float:
    minutes = values["slpprdp"]
    if np.isnan(minutes) or minutes <= 0 or np.isnan(values["ndes3ph"]):
        return np.nan
    return values["ndes3ph"] / (minutes / 60)


def proportions(truth, predicted) -> dict:
    truth, predicted = np.asarray(truth, bool), np.asarray(predicted, bool)
    tp, fn = int((predicted & truth).sum()), int((~predicted & truth).sum())
    tn, fp = int((~predicted & ~truth).sum()), int((predicted & ~truth).sum())
    return {
        "true_positive": tp,
        "false_negative": fn,
        "true_negative": tn,
        "false_positive": fp,
        "sensitivity": tp / (tp + fn) if tp + fn else None,
        "specificity": tn / (tn + fp) if tn + fp else None,
    }


def bootstrap_primary(truth, estimate, draws) -> dict:
    """IC 95 % par nuit (mêmes tirages pour toutes les mesures) : sensibilité, spécificité, AUC."""
    sens, spec, auc = [], [], []
    for rows in draws:
        t, e = truth[rows], estimate[rows]
        if t.all() or not t.any():
            continue
        p = e >= AHI_CUTOFF
        sens.append(float(p[t].mean()))
        spec.append(float((~p[~t]).mean()))
        auc.append(float(roc_auc_score(t, e)))
    return {
        "sensitivity": percentile_ci(sens),
        "specificity": percentile_ci(spec),
        "auc": percentile_ci(auc),
        "valid_draws": len(sens),
    }


def verdict(ci: dict, positives: int, negatives: int) -> dict:
    parts = {
        "sensitivity": class_verdict(ci["sensitivity"][0], positives),
        "specificity": class_verdict(ci["specificity"][0], negatives),
    }
    if "échoué" in parts.values():
        overall = "échoué"
    elif all(v == "réussi" for v in parts.values()):
        overall = "réussi"
    else:
        overall = "non concluant (effectif insuffisant)"
    return {
        "sensitivity_lower": ci["sensitivity"][0],
        "specificity_lower": ci["specificity"][0],
        "by_class": parts,
        "verdict": overall,
        "success": overall == "réussi",
    }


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
    rule = load_rule(args.rule, args.expected_rule_sha)
    frozen = load_frozen(
        ROOT / "results/respiratory_ahi_physionet2018.json",
        ROOT / "results/respiratory_baseline_physionet2018.json",
        ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json",
    )
    subjects, sample_sha = sample_subjects(args.sample)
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
    check_comparator_inputs(args.official_csv, args.mesa_csv)
    demography = mesa_demography_model(args.mesa_csv)  # MESA seule, déjà utilisée pour la règle
    marker = args.marker_dir / f"shhs1-regle_mesa-{sample_sha[:12]}-{args.expected_rule_sha[:12]}.json"
    if marker.exists():
        raise ValueError(f"Confirmation déjà lancée ({marker.name}) : un seul passage")
    return {
        "outputs": outputs,
        "rule": rule,
        "subjects": subjects,
        "sample_sha": sample_sha,
        "extraction": extraction,
        "xml": xml,
        "annotation_sha": annotation_sha,
        "unreadable": unreadable,
        "official": official,
        "demography": demography,
        "marker": marker,
    }


def night_values(args, checked: dict, subject: str) -> dict:
    """Valeurs d'une nuit, ou motif d'exclusion (mêmes règles que le passage MESA, plus `ahi_a0h3` requis)."""
    record = checked["extraction"]["records"][subject]
    try:
        parsed = read_stable("shhs1", checked["xml"][subject], record, checked["annotation_sha"][subject])
        reference = reference_ahi_nsrr(parsed)
    except (OSError, ValueError) as exc:
        return {"excluded": f"annotations : {exc}"}
    signal = record["n_epochs"] * EPOCH_S
    if parsed["recording_end_s"] > signal + XML_OVERRUN_TOLERANCE_S:
        return {"excluded": "annotations au-delà du signal"}
    events = parsed["events"]
    if len(events) and (events[:, 0].min() < 0 or events[:, 1].max() > signal + XML_OVERRUN_TOLERANCE_S):
        return {"excluded": "événement respiratoire hors du signal"}
    if reference["sleep_h"] < MIN_SLEEP_H:
        return {"excluded": f"sommeil < {MIN_SLEEP_H:g} h"}
    number = subject_number(subject)
    primary = checked["official"][PRIMARY].get(number)
    if primary is None:
        return {"excluded": f"{PRIMARY} manquant"}
    rule = checked["rule"]
    with np.load(args.embeddings / f"{subject}.npz") as data:
        probability = rule["model"].predict_proba(data["X_osf"])[:, 1]
    rate = positive_rate(probability, rule["threshold"])[0]
    return {
        "rate": rate,
        "estimated_ahi": rule["a"] + rule["b"] * rate,
        PRIMARY: primary,
        "ahi_a0h4": checked["official"]["ahi_a0h4"].get(number, np.nan),
        "xml_reference_ahi": reference["ahi"],
        "sleep_h": reference["sleep_h"],
    }


def reference_comparisons(args, checked: dict, subjects: list[str], truth, estimate, night: dict) -> dict:
    """Démographie et ODI sur les nuits où la variable existe ; couverture consignée."""
    table = shhs_covariates(args.official_csv)
    blank = dict.fromkeys(SHHS_COVARIATES, np.nan)
    covariates = {s: table.get(subject_number(s), blank) for s in subjects}
    demography = checked["demography"]
    features = np.array([shhs_demography(covariates[s]) for s in subjects], dtype=float).reshape(len(subjects), 3)
    complete = np.isfinite(features).all(axis=1)
    scores = {"demography": np.full(len(subjects), np.nan)}
    if complete.any():
        scores["demography"][complete] = demography["model"].predict_proba(
            (features[complete] - demography["mean"]) / demography["std"]
        )[:, 1]
    scores["odi"] = np.array([shhs_odi(covariates[s]) for s in subjects], dtype=float)
    references = {"demography_fit_nights_mesa": demography["nights"]}
    for name in ("demography", "odi"):
        ok = np.isfinite(scores[name])
        references[name] = {"nights": int(ok.sum())}
        if 0 < truth[ok].sum() < ok.sum():
            differences = [
                roc_auc_score(truth[ok][r], estimate[ok][r]) - roc_auc_score(truth[ok][r], scores[name][ok][r])
                for r in bootstrap_draws(int(ok.sum()), N_BOOT, SEED)
                if 0 < truth[ok][r].sum() < len(r)
            ]
            references[name] |= {
                "auc": float(roc_auc_score(truth[ok], scores[name][ok])),
                "auc_rule_same_nights": float(roc_auc_score(truth[ok], estimate[ok])),
                "auc_difference_rule_minus_reference_ci95": percentile_ci(differences),
            }
        else:
            references[name]["auc"] = None  # couverture insuffisante : non calculée
        night[f"score_{name}"] = scores[name]
    return references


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
    night = {"subject": np.array(subjects, dtype=str)}
    for key in rows[subjects[0]]:
        night[key] = np.array([rows[s][key] for s in subjects], dtype=float)
    truth = night[PRIMARY] >= AHI_CUTOFF
    estimate = night["estimated_ahi"]
    positives, negatives = int(truth.sum()), int((~truth).sum())
    draws = bootstrap_draws(len(subjects), N_BOOT, SEED)
    primary = proportions(truth, estimate >= AHI_CUTOFF)
    primary["auc"] = float(roc_auc_score(truth, estimate)) if 0 < positives < len(truth) else None
    ci = bootstrap_primary(truth, estimate, draws)
    secondary = {}
    for column, key in (("ahi_a0h4", "ahi_a0h4"), ("reference_13_novembre", "xml_reference_ahi")):
        ok = np.isfinite(night[key])
        target = night[key][ok] >= AHI_CUTOFF
        secondary[column] = {"nights": int(ok.sum()), **proportions(target, estimate[ok] >= AHI_CUTOFF)}
    # Comparaisons de référence (hors verdict) : ajustées sur MESA, appliquées telles quelles. Une
    # erreur ici est consignée sans empêcher le verdict principal (audit du 24-11).
    try:
        references = reference_comparisons(args, checked, subjects, truth, estimate, night)
    except Exception as exc:  # noqa: BLE001
        references = {"error": f"{type(exc).__name__}: {exc}"}
    report = {
        "kind": "shhs1_mesa_rule_confirmation",
        "cohort": "shhs1",
        "plan_sha256": file_sha256(PLAN),
        "rule_sha256": args.expected_rule_sha,
        "sample_sha256": checked["sample_sha"],
        "official_csv_sha256": file_sha256(args.official_csv),
        "nights": {
            "sample": len(checked["subjects"]),
            "evaluated": len(subjects),
            "positive_15": positives,
            "excluded": len(excluded),
            "exclusion_reasons": sorted({reason.split(" :")[0] for reason in excluded.values()}),
        },
        "rule": {k: checked["rule"][k] for k in ("threshold", "a", "b")},
        "primary": {"reference": PRIMARY, **primary, "bootstrap_ci95": ci},
        "clopper_pearson_ci95": {
            "sensitivity": clopper_pearson(primary["true_positive"], positives),
            "specificity": clopper_pearson(primary["true_negative"], negatives),
        },
        "success_criterion": {
            "lower_bound": SUCCESS_LOWER_BOUND,
            "min_nights_per_class": MIN_NIGHTS_PER_CLASS,
            **verdict(ci, positives, negatives),
        },
        "secondary_references": secondary,
        "reference_comparisons": references,
        "environment": run_environment(),
    }
    try:  # seconde lecture, hors plan, comme pour MESA
        report["secondary_reading"] = secondary_reading(night[PRIMARY], {"osf": estimate}, {"osf": night["rate"]})
    except Exception as exc:  # noqa: BLE001
        report["secondary_reading"] = {"error": type(exc).__name__}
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
    criterion = report["success_criterion"]
    print(
        f"osf (règle MESA) : sensibilité {primary['sensitivity']:.3f} "
        f"(borne basse {criterion['sensitivity_lower']:.3f}), "
        f"spécificité {primary['specificity']:.3f} (borne basse {criterion['specificity_lower']:.3f}) ; "
        f"{criterion['verdict']}"
    )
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
    parser.add_argument("--mesa-csv", type=Path, default=ROOT / "data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv")
    parser.add_argument("--rule", type=Path, default=ROOT / "prive/regle_mesa/regle_mesa.json")
    parser.add_argument("--out", type=Path, default=ROOT / "prive/resultats/shhs1_regle_mesa")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    # Échantillon, règle et registre des marqueurs imposés : non modifiables en ligne de commande.
    args.sample, args.expected_rule_sha, args.marker_dir = SAMPLE, RULE_SHA256, MARKER_DIR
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
