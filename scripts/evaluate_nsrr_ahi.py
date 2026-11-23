"""Confirmation de l'IAH ≥ 15 sur NSRR avec la règle figée sur PhysioNet (un seul passage).

Plan validé : docs/plans/Plan confirmation IAH NSRR SleepFM OSF 13-11.md. Entrées : embeddings de
`scripts/embed_nsrr.py` (les deux modèles, règle d'échelle `physionet_median_v2`) et annotations XML
NSRR. Modèles, seuils et droites de calibration viennent du résultat PhysioNet figé
(`results/respiratory_ahi_physionet2018.json`, empreinte contrôlée) : rien n'est réajusté.

Référence principale : 4 types d'événements par heure de sommeil expert (`reference_ahi_nsrr`).
Référence secondaire facultative : IAH officiel NSRR à 3 % et 4 % (`--official-csv`), mêmes métriques.
Critère de réussite : bornes basses des IC 95 % (bootstrap) de la sensibilité et de la spécificité
au-dessus de 60 %. Décisions du 18 novembre : OSF seul est jugé (SleepFM publié, non jugé) ; une classe
de moins de 80 nuits rend son verdict « non concluant (effectif insuffisant) » ; IC exact de
Clopper-Pearson publié en complément.

Précontrôle avant toute prédiction et tout calcul de performance (audit du 13 novembre) : code et
plan commités, règle figée, liste approuvée et couverture exacte, contrat d'extraction complet,
chaque cache relu et empreinté, annotations lues pour leur format seulement (concepts connus) et
empreintées, CSV officiel valide. Ensuite seulement, un marqueur de passage propre à la cohorte, à
la liste et à la règle est écrit : la confirmation ne peut pas être relancée, même sous
un autre préfixe ou après un échec (états commencé, terminé, échoué conservés).

    python scripts/evaluate_nsrr_ahi.py --cohort mesa --embeddings embeddings/nsrr_mesa \\
        --annotations-dir data/nsrr/mesa/annotations-events-nsrr --out results/nsrr_ahi_mesa
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import joblib
import numpy as np
from scipy.stats import beta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.embed_nsrr import PREPARATION_CODE, expected_contract, subject_list  # noqa: E402
from scripts.estimate_respiratory_ahi import MODELS, N_BOOT, SEED, bootstrap, evaluate_test  # noqa: E402
from scripts.reject_psg_audio_nights import exclusions as psg_audio_exclusions  # noqa: E402
from src.data.ahi import AHI_CUTOFF, MIN_SLEEP_H, bootstrap_draws, percentile_ci, positive_rate  # noqa: E402
from src.data.ahi_secondary import secondary_reading  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import parse_nsrr_xml, reference_ahi_nsrr  # noqa: E402
from src.data.nsrr_cache import EPOCH_S, check_cache  # noqa: E402
from src.data.psg_audio_annotations import parse_rml  # noqa: E402
from src.data.ucddb_annotations import parse_ucddb  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FROZEN_AHI_SHA256 = "eda69eb95c167a1df729b4c728e744ef0275a4ec725b7ace2727f40954bd2990"
RESPIRATORY_RULE = "physionet_median_v2"  # 16 novembre : recentrage ajouté (défaut trouvé sur UCDDB)
SUCCESS_LOWER_BOUND = 0.60
# Décisions du tuteur du 18 novembre (plan, dernière section), fixées avant tout passage NSRR ou PSG-Audio.
MIN_NIGHTS_PER_CLASS = 80  # en dessous : « non concluant (effectif insuffisant) » pour la classe concernée
JUDGED_MODELS = ("osf",)  # SleepFM inutilisable avec la respiration à basse fréquence : publié, non jugé
PLAN = ROOT / "docs/plans/Plan confirmation IAH NSRR SleepFM OSF 13-11.md"
CODE = tuple(
    sorted(
        {
            "scripts/evaluate_nsrr_ahi.py",
            "scripts/estimate_respiratory_ahi.py",
            "src/data/ahi.py",
            "src/data/ahi_secondary.py",  # seconde lecture hors plan (20-11)
            "src/data/nsrr_annotations.py",
            "src/data/ucddb_annotations.py",
            # Étape amont PSG-Audio (audit A1) : assemblage des EDF, contrôle des en-têtes, exclusions.
            "scripts/download_psg_audio.py",
            "scripts/check_psg_audio_headers.py",
            "scripts/reject_psg_audio_nights.py",
            *PREPARATION_CODE,
        }
    )
)
# Listes figées le 13 novembre depuis l'index public NSRR (commit 0136eab).
APPROVED_SUBJECTS = {
    "mesa": (
        ROOT / "configs/nsrr_mesa_subjects.json",
        "aef9d758bca2f478642031fbe0c9f2869facf88bedc873e00c00ddcc122a1fe7",
    ),
    "shhs1": (
        ROOT / "configs/nsrr_shhs1_subjects.json",
        "c06453bd4e3c5ba69b3751739b72ab211991b0d673f0bd3a0d5b262ac9144baf",
    ),
    # Contrôle externe UCDDB, liste figée le 13 novembre depuis l'index public PhysioNet.
    "ucddb": (ROOT / "configs/ucddb_subjects.json", "ee768b212108e647f9dbf6b8aedb398fd82385da67e005c93cf3dfaf376a5411"),
    # Contrôle externe PSG-Audio, liste figée le 16 novembre depuis l'index public ScienceDB (V3).
    "psgaudio": (
        ROOT / "configs/psgaudio_subjects.json",
        "c81c004c96a6cba78460a75ca1fe876b93e72d2ae384446e17b5b7b335f94e10",
    ),
}
OFFICIAL_ID_COLUMN = {"mesa": "mesaid", "shhs1": "nsrrid"}
# Contrôle externe UCDDB (plan validé le 13 novembre) : 25 nuits, descriptif seulement, sans verdict.
DESCRIPTIVE_COHORTS = frozenset({"ucddb"})
OFFICIAL_COLUMNS = ("ahi_a0h3", "ahi_a0h4")
# Politique fixée avant le passage : annotations dépassant la fin du signal de plus d'une époque = nuit exclue.
XML_OVERRUN_TOLERANCE_S = EPOCH_S
MARKER_DIR = ROOT / "results/nsrr_runs"


def load_frozen(ahi_json: Path, baseline: Path, comparison: Path, expected_sha: str = FROZEN_AHI_SHA256) -> dict:
    """Modèles, seuils, calibration et poids attendus, tous rattachés au résultat PhysioNet figé."""
    if file_sha256(ahi_json) != expected_sha:
        raise ValueError("Résultat IAH PhysioNet différent de la règle figée")
    frozen = json.loads(ahi_json.read_text(encoding="utf-8"))
    if file_sha256(baseline) != frozen["source_sha256"]["baseline"]:
        raise ValueError("Baseline SleepFM différente de celle de la règle figée")
    if file_sha256(comparison) != frozen["source_sha256"]["comparison"]:
        raise ValueError("Comparaison OSF différente de celle de la règle figée")
    base, comp = json.loads(baseline.read_text(encoding="utf-8")), json.loads(comparison.read_text(encoding="utf-8"))
    paths = {"sleepfm": baseline.with_suffix(".joblib"), "osf": comparison.parent / comp["artifacts"]["joblib"]["file"]}
    expected = {"sleepfm": base["model_sha256"], "osf": comp["artifacts"]["joblib"]["sha256"]}
    models = {}
    for model in MODELS:
        if file_sha256(paths[model]) != expected[model]:
            raise ValueError(f"Modèle {model} modifié")
        bundle = joblib.load(paths[model])
        if float(bundle["threshold"]) != float(frozen["thresholds"][model]):
            raise ValueError(f"Seuil {model} différent de la règle figée")
        models[model] = bundle["model"]
    return {
        "models": models,
        "thresholds": {m: float(frozen["thresholds"][m]) for m in MODELS},
        "calibration": frozen["calibration"],
        "checkpoints": {
            "sleepfm": base["embeddings_manifest"]["checkpoint_sha256"],
            "osf": comp["osf_manifest"]["osf_checkpoint_sha256"],
        },
    }


def check_embeddings(folder: Path, cohort: str, frozen: dict, subjects_path: Path, approved_sha: str) -> dict:
    """Liste approuvée, contrat complet et couverture exacte ; chaque cache relu. Aucune cible lue."""
    try:
        subjects, list_sha = subject_list(subjects_path, cohort)
    except SystemExit as exc:
        raise ValueError(str(exc)) from exc
    if list_sha != approved_sha:
        raise ValueError(f"{subjects_path} : liste différente de la liste approuvée")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    expected = expected_contract(
        cohort, list_sha, MODELS, frozen["checkpoints"]["sleepfm"], frozen["checkpoints"]["osf"], RESPIRATORY_RULE
    )
    wrong = sorted(k for k in expected.keys() | manifest.keys() if manifest.get(k) != expected.get(k))
    if wrong:
        raise ValueError(f"Embeddings NSRR non conformes au contrat : {wrong}")
    status = json.loads((folder / "run_status.json").read_text(encoding="utf-8"))
    done, rejected = status.get("done", []), status.get("rejected", {})
    if not status.get("complete") or status.get("missing"):
        raise ValueError("Extraction incomplète : terminer le run avant l'évaluation")
    if len(set(done)) != len(done):
        raise ValueError("Sujets en double dans l'extraction")
    if set(done) & set(rejected):
        raise ValueError("Sujets à la fois extraits et rejetés")
    covered, expected_set = set(done) | set(rejected), set(subjects)
    if covered != expected_set:
        raise ValueError(
            f"Couverture différente de la liste : absents {sorted(expected_set - covered)[:5]}, "
            f"étrangers {sorted(covered - expected_set)[:5]}"
        )
    for subject, reason in rejected.items():
        if not isinstance(reason, str) or not reason.strip() or not (folder / f"{subject}.skipped").exists():
            raise ValueError(f"{subject} : rejet sans motif")
    stray = sorted(p.stem for p in folder.glob("*.npz") if p.stem not in set(done))
    if stray:
        raise ValueError(f"NPZ hors extraction : {stray[:5]}")
    records = {}
    for subject in done:
        records[subject] = check_cache(folder, subject, MODELS)
    return {"subjects": subjects, "list_sha": list_sha, "done": done, "rejected": rejected, "records": records}


def uncommitted(paths) -> list[str]:
    """Fichiers modifiés ou non suivis par git parmi `paths` (tout si git est indisponible)."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--", *map(str, paths)], cwd=ROOT, capture_output=True, text=True
        )
    except OSError:
        return [str(p) for p in paths]
    if out.returncode != 0:
        return [str(p) for p in paths]
    return [entry[3:] for entry in out.stdout.split("\0") if entry.strip()]


def ignored_by_git(path: Path) -> bool:
    """Vrai si `path` est hors du dépôt ou ignoré par Git : les exports par sujet n'y sont jamais proposés."""
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        return True
    result = subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", str(resolved.relative_to(ROOT))], cwd=ROOT, capture_output=True
    )
    return result.returncode == 0


PSG_AUDIO_EVIDENCE = ("download_log.json", "source_header_check.json")


def exclusion_evidence(cohort: str, folder: Path, rejected: dict) -> dict | None:
    """PSG-Audio : empreintes des journaux qui motivent les exclusions, et exclusions bien appliquées.

    Audit indépendant du 20-11 (constat 7) : chaque nuit que ces journaux excluent doit être rejetée
    dans l'extraction ; les empreintes sont revérifiées à l'écriture du rapport.
    """
    if cohort != "psgaudio":
        return None
    missing = [name for name in PSG_AUDIO_EVIDENCE if not (folder / name).exists()]
    if missing:
        raise ValueError(f"Preuves d'exclusion PSG-Audio absentes : {missing}")
    expected = psg_audio_exclusions(folder)
    unapplied = sorted(set(expected) - set(rejected))
    if unapplied:
        raise ValueError(f"Exclusions PSG-Audio non appliquées : {unapplied[:5]} (reject_psg_audio_nights.py --apply)")
    return {name: file_sha256(folder / name) for name in PSG_AUDIO_EVIDENCE}


def constant_channels(records: dict) -> dict[str, list[str]]:
    """{nuit: voies source d'échelle robuste nulle, ni complétées par des zéros ni signalées plates}.

    Audit indépendant du 23-11 (constat 1) : `night_to_osf` teste l'écart-type après rééchantillonnage
    par époque ; le remplissage par des zéros aux bords donne alors à une voie constante non nulle un
    écart-type positif, et la voie devient un signal artificiel au lieu d'être neutralisée. La correction
    touche le contrat des caches (nouvelle version, plan distinct) ; d'ici là, le précontrôle refuse toute
    nuit exposée. Mesuré le 23-11 : aucune sur 1 600 nuits MESA, 122 PSG-Audio et 25 UCDDB.
    """
    found = {}
    for subject, record in records.items():
        filled = set(record.get("zero_filled") or [])
        exposed = [
            channel
            for channel, qc in (record.get("channel_qc") or {}).items()
            if not qc.get("robust_scale", 1) > 0 and channel not in filled
        ]
        if exposed:
            found[subject] = sorted(exposed)
    return found


def annotation_files(cohort: str, folder: Path, pattern: str, subject: str) -> tuple[Path, ...]:
    if cohort == "ucddb":
        return folder / f"{subject}_stage.txt", folder / f"{subject}_respevt.txt"
    if cohort == "psgaudio":
        return (folder / f"{subject}.rml",)
    return (folder / pattern.format(subject=subject),)


def read_annotations(cohort: str, files: tuple[Path, ...], record: dict) -> dict:
    if cohort == "ucddb":
        return parse_ucddb(*files, start_s=record["edf_start_s"])
    if cohort == "psgaudio":
        return parse_rml(files[0])
    return parse_nsrr_xml(files[0])


def read_stable(cohort: str, files: tuple[Path, ...], record: dict, sha: dict) -> dict:
    """Annotations relues seulement si elles n'ont pas changé depuis le précontrôle (audit du 15 nov., F6)."""
    if {p.name: file_sha256(p) for p in files} != sha:
        raise RuntimeError(f"{files[0].name} : annotations modifiées depuis le précontrôle")
    return read_annotations(cohort, files, record)


def model_status(night: dict, records: dict, subjects: list[str]) -> dict:
    """Interprétabilité par modèle, fixée avant le passage (audit du 15 novembre, F1 et F5).

    Indice constant sur toutes les nuits : non interprétable. SleepFM seulement : une voie signalée
    (ligne de base décalée ou plate) dans plus de la moitié des nuits rend la préparation suspecte.
    OSF centre et réduit chaque nuit, il n'est pas concerné par ce second contrôle.
    """
    flagged = {}
    for subject in subjects:
        for target, qc in records[subject].get("channel_qc", {}).items():
            if {"ligne_de_base_decalee", "plate"} & set(qc["flags"]):
                flagged[target] = flagged.get(target, 0) + 1
    suspect = sorted(t for t, n in flagged.items() if n > len(subjects) / 2)
    out = {}
    for model in MODELS:
        reasons = []
        if np.ptp(night[f"rate_{model}"]) == 0:
            reasons.append("indice constant sur toutes les nuits")
        if model == "sleepfm" and suspect:
            reasons.append(f"préparation signalée sur {suspect}")
        out[model] = {"interpretable": not reasons, "reasons": reasons}
    return {"models": out, "channels_flagged_nights": flagged}


def annotation_problems(cohort: str, files: tuple[Path, ...], record: dict) -> str | None:
    """Motif d'exclusion d'annotations illisibles ; erreur si un concept est inconnu (à décider avant)."""
    try:
        parsed = read_annotations(cohort, files, record)
    except (OSError, ValueError) as exc:
        return f"annotations : {exc}"
    if parsed["unknown_concepts"]:
        raise ValueError(f"{files[-1].name} : concepts inconnus {sorted(parsed['unknown_concepts'])}")
    return None


def subject_number(subject: str) -> int:
    """`mesa-sleep-0001` -> 1, `shhs1-200001` -> 200001 : identifiant des CSV NSRR (mesaid, nsrrid)."""
    match = re.fullmatch(r"(?:mesa-sleep|shhs1)-(\d+)", subject)
    if match is None:
        raise ValueError(f"Sujet NSRR inattendu : {subject}")
    return int(match.group(1))


def official_reference(path: Path, id_column: str, columns=OFFICIAL_COLUMNS) -> dict[str, dict[int, float]]:
    """IAH officiels par identifiant ; vide = manquant, négatif ou non numérique = erreur."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or any(c not in rows[0] for c in (id_column, *columns)):
        raise ValueError(f"{path} : colonnes {id_column} et {list(columns)} attendues")
    out = {column: {} for column in columns}
    seen = set()
    for line, row in enumerate(rows, start=2):
        if None in row or any(row[c] is None for c in (id_column, *columns)):
            raise ValueError(f"{path} : ligne {line} de longueur inattendue")
        raw_id = row[id_column].strip()
        if not re.fullmatch(r"\d+", raw_id):
            raise ValueError(f"{path} : identifiant non entier {raw_id!r}")
        key = int(raw_id)
        if key in seen:
            raise ValueError(f"{path} : identifiant {key} en double")
        seen.add(key)
        for column in columns:
            text = row[column].strip()
            if not text:
                continue
            value = float(text)
            if not np.isfinite(value) or value < 0:
                raise ValueError(f"{path} : {column} invalide pour {key} ({text})")
            out[column][key] = value
    return out


def night_row(npz_path: Path, parsed_or_error, frozen: dict, n_epochs: int) -> dict:
    """Valeurs d'une nuit, ou motif d'exclusion (`excluded`). Le cache a été contrôlé avant.

    `parsed_or_error` : fonction sans argument qui lit les annotations de la nuit.
    """
    try:
        parsed = parsed_or_error()
        reference = reference_ahi_nsrr(parsed)
    except (OSError, ValueError) as exc:
        return {"excluded": f"annotations : {exc}"}
    signal = n_epochs * EPOCH_S
    if parsed["recording_end_s"] > signal + XML_OVERRUN_TOLERANCE_S:
        return {"excluded": f"annotations jusqu'à {parsed['recording_end_s']:.0f} s pour {signal:.0f} s de signal"}
    events = parsed["events"]
    # Chaque événement doit tenir dans le signal, même tolérance (audit du 15 novembre, F3).
    if len(events) and (events[:, 0].min() < 0 or events[:, 1].max() > signal + XML_OVERRUN_TOLERANCE_S):
        return {"excluded": f"événement respiratoire hors du signal ({signal:.0f} s)"}
    if reference["sleep_h"] < MIN_SLEEP_H:
        return {"excluded": f"sommeil {reference['sleep_h']:.2f} h < {MIN_SLEEP_H:g} h"}
    with np.load(npz_path) as data:
        row = {"reference_ahi": reference["ahi"], "sleep_h": reference["sleep_h"], "windows": n_epochs}
        for model in MODELS:
            probability = frozen["models"][model].predict_proba(data[f"X_{model}"])[:, 1]
            rate, probability_sum, _ = positive_rate(probability, frozen["thresholds"][model])
            row[f"rate_{model}"], row[f"probability_sum_{model}"] = rate, probability_sum
    return row


def clopper_pearson(hits: int, total: int, level: float = 0.95) -> list[float] | None:
    """IC exact d'une proportion (complément du bootstrap, décision du 18 novembre)."""
    if total == 0:
        return None
    alpha = 1 - level
    low = 0.0 if hits == 0 else float(beta.ppf(alpha / 2, hits, total - hits + 1))
    high = 1.0 if hits == total else float(beta.ppf(1 - alpha / 2, hits + 1, total - hits))
    return [low, high]


def exact_intervals(results: dict) -> dict:
    out = {}
    for model in MODELS:
        c = results[model]["confusion_15"]
        out[model] = {
            "sensitivity": clopper_pearson(c["true_positive"], c["true_positive"] + c["false_negative"]),
            "specificity": clopper_pearson(c["true_negative"], c["true_negative"] + c["false_positive"]),
        }
    return out


def class_verdict(lower: float | None, nights: int) -> str:
    if nights < MIN_NIGHTS_PER_CLASS:
        return "non concluant (effectif insuffisant)"
    return "réussi" if lower is not None and lower > SUCCESS_LOWER_BOUND else "échoué"


def criterion(uncertainty: dict, positives: int, negatives: int) -> dict:
    """Verdict par modèle (bornes basses bootstrap), avec effectif minimal et modèles jugés du 18 novembre."""
    out = {}
    for model in MODELS:
        ci = uncertainty["ci95"][model]
        low_sens = ci["sensitivity"][0] if ci["sensitivity"] else None  # classe absente : non définie
        low_spec = ci["specificity"][0] if ci["specificity"] else None
        entry = {"sensitivity_lower": low_sens, "specificity_lower": low_spec}
        if model not in JUDGED_MODELS:
            out[model] = entry | {"judged": False, "verdict": "non jugé (respiration à basse fréquence)"}
            continue
        parts = {"sensitivity": class_verdict(low_sens, positives), "specificity": class_verdict(low_spec, negatives)}
        if "échoué" in parts.values():
            verdict = "échoué"
        elif all(v == "réussi" for v in parts.values()):
            verdict = "réussi"
        else:
            verdict = "non concluant (effectif insuffisant)"
        out[model] = entry | {"judged": True, "by_class": parts, "verdict": verdict, "success": verdict == "réussi"}
    return out


ONE_CLASS = "non calculable : moins de deux classes IAH parmi les nuits évaluées"


def one_class_metrics(night: dict, calibration: dict, truth: np.ndarray) -> tuple[dict, dict, dict]:
    """Moins de deux classes IAH ou de deux nuits (audit A2 du 19-11) : rapport écrit quand même.

    Seules les mesures de la classe présente sont définies : sensibilité si des nuits positives,
    spécificité si des nuits négatives, avec le même bootstrap (graine, tirages) que le cas général.
    AUC, corrélations et accords entre classes sont publiés comme non calculables, avec la raison.
    """
    n = len(truth)
    reference = night.get("reference_ahi", np.zeros(0))
    draws = bootstrap_draws(n, N_BOOT, SEED) if n else None
    results, estimates, ci = {}, {}, {}
    for model in MODELS:
        rate = calibration[model]["rate"]
        estimated = rate["a"] + rate["b"] * night[f"rate_{model}"] if n else np.zeros(0)
        estimates[model] = estimated
        predicted = estimated >= AHI_CUTOFF
        correct = predicted == truth  # dans une seule classe : sensibilité ou spécificité par nuit
        interval = percentile_ci(correct[draws].mean(axis=1)) if n else None
        results[model] = {
            "primary": {
                "sensitivity": float(correct[truth].mean()) if truth.any() else None,
                "specificity": float(correct[~truth].mean()) if (~truth).any() else None,
            },
            "mae": float(np.abs(estimated - reference).mean()) if n else None,
            "not_computable": {k: ONE_CLASS for k in ("auc_rate", "spearman", "bland_altman", "kappa")},
            "confusion_15": {
                "true_positive": int((predicted & truth).sum()),
                "false_negative": int((~predicted & truth).sum()),
                "false_positive": int((predicted & ~truth).sum()),
                "true_negative": int((~predicted & ~truth).sum()),
            },
        }
        ci[model] = {
            "sensitivity": interval if truth.any() else None,
            "specificity": interval if (~truth).any() else None,
            "auc_rate": None,
        }
    uncertainty = {
        "draws": N_BOOT,
        "seed": SEED,
        "skipped_draws": 0,
        "ci95": ci,
        "auc_difference_osf_minus_sleepfm_ci95": None,
        "not_computable": ONE_CLASS,
    }
    return results, estimates, uncertainty


def against_official(night: dict, official: np.ndarray, calibration: dict) -> dict:
    """Mêmes métriques que la référence principale, sur les nuits ayant un IAH officiel."""
    known = np.isfinite(official)
    out = {
        "nights": int(known.sum()),
        "missing": night["subject"][~known].tolist(),
        "positive_15": int((official[known] >= AHI_CUTOFF).sum()),
    }
    truth = official[known] >= AHI_CUTOFF
    if known.sum() < 2 or truth.all() or not truth.any():
        out["not_computable"] = "moins de 2 nuits ou une seule classe IAH"
        return out
    reference_night = {**night, "reference_ahi": official}
    results, estimates = evaluate_test(reference_night, calibration, known)
    out["results"] = results
    out["bootstrap"] = bootstrap(reference_night, estimates, known)
    out["agreement_with_primary_15"] = float(np.mean((night["reference_ahi"][known] >= AHI_CUTOFF) == truth))
    return out


def precheck(args) -> dict:
    """Tout ce qui peut être vérifié avant toute prédiction. Lève une erreur sinon.

    Les annotations sont lues dès ce stade (présence, empreintes, lisibilité, concepts inconnus), de même
    que le CSV officiel éventuel ; aucun IAH n'est calculé et aucun modèle n'est appliqué.
    """
    outputs = {ext: Path(f"{args.out}.{ext}") for ext in ("json", "nights.npz", "code.zip")}
    if any(p.exists() for p in outputs.values()):
        raise ValueError("Sortie existante : la confirmation ne se lance qu'une fois")
    trackable = [p for p in outputs.values() if not ignored_by_git(p)]
    if trackable:
        raise ValueError(
            f"Sorties par sujet dans un chemin suivi par Git : {[str(p) for p in trackable]} "
            "(utiliser prive/resultats/, ignoré)"
        )
    if not args.plan.exists():
        raise ValueError(f"Plan absent : {args.plan}")
    # Un plan hors du dépôt n'est pas suivi par git : son empreinte est enregistrée.
    plan = args.plan.resolve()
    dirty = uncommitted([*CODE, *([plan.relative_to(ROOT)] if plan.is_relative_to(ROOT) else [])])
    if dirty:
        raise ValueError(f"Code ou plan non commités : {dirty}")
    frozen = load_frozen(args.frozen_ahi, args.baseline, args.comparison, args.expected_sha)
    subjects_path, approved_sha = args.approved_subjects
    extraction = check_embeddings(args.embeddings, args.cohort, frozen, subjects_path, approved_sha)
    xml_paths = {
        s: annotation_files(args.cohort, args.annotations_dir, args.xml_pattern, s) for s in extraction["done"]
    }
    absent = sorted(s for s, paths in xml_paths.items() if not all(p.exists() for p in paths))
    if absent:
        raise ValueError(f"Annotations absentes : {absent[:5]}")
    annotation_sha = {s: {p.name: file_sha256(p) for p in paths} for s, paths in xml_paths.items()}
    unreadable = {}
    for subject, paths in xml_paths.items():
        problem = annotation_problems(args.cohort, paths, extraction["records"][subject])
        if problem:
            unreadable[subject] = problem
    constant = constant_channels(extraction["records"])
    if constant:
        raise ValueError(
            f"{len(constant)} nuit(s) avec une voie constante non signalée par OSF (audit du 23-11, constat 1) : "
            "décision à prendre avant le passage unique"
        )
    evidence = exclusion_evidence(args.cohort, args.annotations_dir, extraction["rejected"])
    official = None
    if args.official_csv is not None and args.cohort not in OFFICIAL_ID_COLUMN:
        raise ValueError(f"{args.cohort} : pas d'IAH officiel prévu")
    if args.official_csv is not None:
        official = official_reference(args.official_csv, OFFICIAL_ID_COLUMN[args.cohort])
        listed = {subject_number(s) for s in extraction["done"]}
        if not any(listed & set(values) for values in official.values()):
            raise ValueError(f"{args.official_csv} : aucun sujet de l'extraction n'a d'IAH officiel")
    # Le marqueur nomme aussi la règle d'échelle : un passage avec la règle corrigée est un second
    # passage déclaré, distinct du premier (UCDDB, 16 novembre).
    marker = args.marker_dir / f"{args.cohort}-{approved_sha[:12]}-{args.expected_sha[:12]}-{RESPIRATORY_RULE}.json"
    if marker.exists():
        raise ValueError(f"Confirmation déjà lancée ({marker.name}) : un seul passage")
    return {
        "outputs": outputs,
        "frozen": frozen,
        "extraction": extraction,
        "xml_paths": xml_paths,
        "annotation_sha": annotation_sha,
        "unreadable": unreadable,
        "official": official,
        "marker": marker,
        "exclusion_evidence": evidence,
    }


def precheck_summary(checked: dict) -> dict:
    """Résumé du précontrôle, sans aucun IAH ni score."""
    extraction = checked["extraction"]
    return {
        "precheck": "réussi",
        "nights_listed": len(extraction["subjects"]),
        "nights_done": len(extraction["done"]),
        "nights_rejected": len(extraction["rejected"]),
        "annotations_unreadable": len(checked["unreadable"]),
        "official_reference": checked["official"] is not None,
        "marker": checked["marker"].name,
        "outputs": [str(p) for p in checked["outputs"].values()],
    }


def run(args) -> dict:
    checked = precheck(args)
    marker = checked["marker"]
    state = {
        "state": "started",
        "cohort": args.cohort,
        "out": str(args.out),
        "subjects_sha256": checked["extraction"]["list_sha"],
        "frozen_ahi_sha256": args.expected_sha,
        "plan_sha256": file_sha256(args.plan),
    }
    marker.parent.mkdir(parents=True, exist_ok=True)
    with marker.open("x", encoding="utf-8", newline="\n") as handle:  # échoue si un autre passage l'a créé entre-temps
        json.dump(state, handle)
    try:
        report = evaluate(args, checked)
    except BaseException as exc:
        # Registre publiable (audit du 23-11, constat 7) : le type d'erreur seulement ; le message, qui
        # peut nommer une nuit ou un chemin, reste dans la sortie de la commande.
        write_json_atomic(marker, state | {"state": "failed", "error": type(exc).__name__})
        raise
    write_json_atomic(marker, state | {"state": "completed", "report_sha256": file_sha256(checked["outputs"]["json"])})
    return report


def evaluate(args, checked: dict) -> dict:
    frozen, extraction, outputs = checked["frozen"], checked["extraction"], checked["outputs"]
    rows = {}
    excluded = dict(extraction["rejected"]) | checked["unreadable"]
    for subject in extraction["done"]:
        if subject in checked["unreadable"]:
            continue
        record = extraction["records"][subject]
        files = checked["xml_paths"][subject]
        row = night_row(
            args.embeddings / f"{subject}.npz",
            lambda files=files, record=record, sha=checked["annotation_sha"][subject]: read_stable(
                args.cohort, files, record, sha
            ),
            frozen,
            record["n_epochs"],
        )
        if "excluded" in row:
            excluded[subject] = row["excluded"]
        else:
            rows[subject] = row
    subjects = sorted(rows)
    night = {"subject": np.array(subjects, dtype=str)}
    for key in rows[subjects[0]] if subjects else ():
        night[key] = np.array([rows[s][key] for s in subjects], dtype=float)
    truth = night["reference_ahi"] >= AHI_CUTOFF if subjects else np.zeros(0, dtype=bool)
    if truth.any() and not truth.all():
        eligible = np.ones(len(subjects), dtype=bool)
        results, estimates = evaluate_test(night, frozen["calibration"], eligible)
        uncertainty = bootstrap(night, estimates, eligible)
    else:  # verdict par classe prévu au plan : la classe vide est « non concluant (effectif insuffisant) »
        results, estimates, uncertainty = one_class_metrics(night, frozen["calibration"], truth)
    report = {
        "kind": "nsrr_ahi_confirmation",
        "cohort": args.cohort,
        "source_sha256": {
            "frozen_ahi": file_sha256(args.frozen_ahi),
            "plan": file_sha256(args.plan),
            "embeddings_manifest": file_sha256(args.embeddings / "manifest.json"),
            "subjects": extraction["list_sha"],
            "caches": {s: extraction["records"][s]["npz_sha256"] for s in extraction["done"]},
            "annotations": checked["annotation_sha"],
            "exclusion_evidence": checked["exclusion_evidence"],
        },
        "nights": {
            "listed": len(extraction["subjects"]),
            "evaluated": len(subjects),
            "positive_15": int(truth.sum()),
            "excluded": excluded,
        },
        "policy": {"xml_overrun_tolerance_s": XML_OVERRUN_TOLERANCE_S, "min_sleep_h": MIN_SLEEP_H},
        "model_status": model_status(night, extraction["records"], subjects) if subjects else None,
        "null_means": "valeur non calculable (série constante, dénominateur nul)",
        "thresholds": frozen["thresholds"],
        "calibration": frozen["calibration"],
        "results": results,
        "bootstrap": uncertainty,
        "clopper_pearson_ci95": exact_intervals(results),
        "success_criterion": {
            "lower_bound": SUCCESS_LOWER_BOUND,
            "min_nights_per_class": MIN_NIGHTS_PER_CLASS,
            "judged_models": list(JUDGED_MODELS),
            "applies": args.cohort not in DESCRIPTIVE_COHORTS,
            "models": criterion(uncertainty, int(truth.sum()), int((~truth).sum())),
        },
        "environment": run_environment(),
        "command": sys.argv,
    }
    for model in MODELS:
        night[f"estimated_ahi_{model}"] = estimates[model]
    # Seconde lecture (20-11) : VPP, VPN, F1, AUPRC, compromis à plusieurs seuils, calibration ; hors plan.
    # Isolée : une erreur ici est consignée sans empêcher l'écriture du résultat principal ; la seconde
    # lecture se recalcule depuis l'archive des nuits (`scripts/secondary_reading_ahi.py`).
    try:
        report["secondary_reading"] = (
            secondary_reading(night["reference_ahi"], estimates, {m: night[f"rate_{m}"] for m in MODELS})
            if subjects
            else None
        )
    except Exception as exc:  # noqa: BLE001
        report["secondary_reading"] = {"error": f"{type(exc).__name__}: {exc}"}
    if checked["official"] is not None:
        report["official_reference"] = {
            "csv_sha256": file_sha256(args.official_csv),
            "id_column": OFFICIAL_ID_COLUMN[args.cohort],
        }
        for column, values in checked["official"].items():
            official = np.array([values.get(subject_number(s), np.nan) for s in subjects], dtype=float)
            night[f"official_{column}"] = official
            report["official_reference"][column] = against_official(night, official, frozen["calibration"])
    if checked["exclusion_evidence"] is not None:
        now = {name: file_sha256(args.annotations_dir / name) for name in checked["exclusion_evidence"]}
        if now != checked["exclusion_evidence"]:
            raise ValueError("Preuves d'exclusion PSG-Audio modifiées depuis le précontrôle")
    outputs["json"].parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(outputs["nights.npz"], **night)
    report["code_files"] = {p: file_sha256(ROOT / p) for p in CODE}
    with zipfile.ZipFile(outputs["code.zip"], "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for p in CODE:
            archive.write(ROOT / p, p)
        archive.write(args.plan, args.plan.name)
    report["artifacts"] = {
        ext: {"file": p.name, "sha256": file_sha256(p)} for ext, p in outputs.items() if ext != "json"
    }
    write_json_atomic(outputs["json"], report)

    def shown(value):
        return "non définie" if value is None else f"{value:.3f}"

    for model, verdict in report["success_criterion"]["models"].items():
        primary = results[model]["primary"]
        print(
            f"{model} : sensibilité {shown(primary['sensitivity'])} "
            f"(borne basse {shown(verdict['sensitivity_lower'])}), "
            f"spécificité {shown(primary['specificity'])} (borne basse {shown(verdict['specificity_lower'])}) ; "
            + ("descriptif, pas de verdict" if args.cohort in DESCRIPTIVE_COHORTS else verdict["verdict"])
        )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cohort", choices=sorted(APPROVED_SUBJECTS), required=True)
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--annotations-dir", type=Path, required=True)
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument("--out", type=Path, required=True, help="préfixe des sorties (.json, .nights.npz, .code.zip)")
    parser.add_argument("--frozen-ahi", type=Path, default=ROOT / "results/respiratory_ahi_physionet2018.json")
    parser.add_argument("--baseline", type=Path, default=ROOT / "results/respiratory_baseline_physionet2018.json")
    parser.add_argument(
        "--comparison", type=Path, default=ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json"
    )
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--official-csv", type=Path, default=None, help="CSV NSRR (ahi_a0h3 et ahi_a0h4 lus ensemble)")
    parser.add_argument(
        "--precheck-only",
        action="store_true",
        help="précontrôle seul : aucun registre, aucune prédiction, aucune écriture",
    )
    args = parser.parse_args()
    args.expected_sha = FROZEN_AHI_SHA256
    args.approved_subjects = APPROVED_SUBJECTS[args.cohort]
    args.marker_dir = MARKER_DIR
    if args.precheck_only:
        print(json.dumps(precheck_summary(precheck(args)), ensure_ascii=False, indent=1))
        return
    run(args)


if __name__ == "__main__":
    main()
