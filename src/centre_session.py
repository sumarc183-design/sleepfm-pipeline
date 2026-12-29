"""Travail local de l'interface, indépendant de Tk."""

import csv
import math
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from scripts import predict_centre_osf as pc
from scripts.check_centre_edf import read_mapping
from scripts.predict_centre_osf import REQUIRED, ROOT, STAGES, example, export, file_sha256
from src.data.centre_edf import InvalidEDF, inspect_edf, profile

OXIMETRY_SCALE = ROOT / "prive" / "echelle_oxymetre.json"  # écrite par scripts/recalibrate_oximeter.py


class UserError(Exception):
    """Message sans chemin ni champ libre du fichier."""


@dataclass(frozen=True)
class Review:
    source: Path | None
    mapping: dict
    digest: str
    qc: dict
    problems: list[str]
    warnings: list[str]


def check(source=None, config=None):
    """Voir `_check` ; consigne l'étape dans le journal technique."""
    from src.app_log import step

    with step("contrôle", demo=source is None, profil=config is not None):
        return _check(source, config)


def _check(source=None, config=None):
    if source is None and config is not None:
        raise UserError("Le profil du centre ne s’applique pas à la démo.")
    try:
        mapping = read_mapping(config)
        profile(mapping)
    except (OSError, ValueError) as exc:
        raise UserError("Profil JSON illisible ou ambigu. Vérifiez les correspondances.") from exc
    with tempfile.TemporaryDirectory() as d:
        path = source or Path(d) / "demo.edf"
        if source is None:
            example(path)
        if path.stat().st_size > 1_500_000_000:
            raise UserError("Le fichier dépasse la limite de 1,5 Go.")
        try:
            digest = file_sha256(path)
            qc = inspect_edf(path, mapping, REQUIRED)
        except InvalidEDF as exc:
            raise UserError("EDF refusé • " + str(exc).replace("_", " ")) from exc
    problems = []
    missing = [k for k in REQUIRED if k in qc["missing"]]
    if missing:
        problems.append("Voies absentes • " + ", ".join(missing))
    if not 30 <= qc["duration_s"] <= 86400:
        problems.append("Durée attendue entre 30 secondes et 24 heures.")
    for row in qc["channels"]:
        hz = row["hz"]
        if row["channel"] in REQUIRED and (not 1 <= hz <= 1024 or not hz.is_integer()):
            problems.append(f"Fréquence incompatible sur la voie {row['index']}.")
    if qc["blocking"] and not problems:
        problems.append("Voies refusées • " + ", ".join(qc["blocking"]).replace("_", " "))
    return Review(source, mapping, digest, qc, problems, [w.replace("_", " ") for w in qc["warnings"]])


QC_REASONS = {
    "signal_constant": "signal constant",
    "trop_de_valeurs_aux_bornes": "valeurs aux bornes",
    "libelle_absent_ou_ambigu": "libellé ambigu",
    "unite_incompatible": "unité autre que %",
}


def refusal(status, reason):
    """Résultat d'oxymétrie sans chiffre ni classe : `status` stable pour le JSON, `reason` pour le rapport."""
    return {"status": status, "reason": reason, "interpretable": False, "severity": None}


def spo2_channel(path, review):
    """Indice EDF (à partir de 0) de la voie SpO2 : celle du profil si elle y est, sinon les noms usuels."""
    from scripts.estimate_ahi_oximeter import DEFAULT_NAMES, header_names

    names = [name.strip() for name in header_names(path)]
    source = review.mapping.get("SpO2")
    if isinstance(source, int):
        found = [source - 1] if 1 <= source <= len(names) else []
    else:
        wanted = (source.strip(),) if isinstance(source, str) else DEFAULT_NAMES
        found = [i for i, name in enumerate(names) if name in wanted]
    if not found:
        return None, refusal("absente", "aucune voie SpO2 reconnue (préciser la voie dans le profil si elle existe)")
    if len(found) > 1:
        return None, refusal("ambigue", "plusieurs voies SpO2 possibles : préciser le numéro de voie dans le profil")
    return found[0], None


def oximetry(path, review, scale_path=None):
    """IAH estimé par l'oxymètre seul, avec l'échelle du centre si elle existe.

    Toujours un dictionnaire avec `status` : `ok`, `non_interpretable`, ou un refus (`absente`, `ambigue`, `refusee`,
    `unite`, `illisible`) sans aucun chiffre ni classe. La voie est celle du profil et son contrôle est celui de
    `review.qc` ; une voie refusée n'est jamais calculée. Les stades ne dépendent pas de ce résultat."""
    from dataclasses import asdict

    from scripts.estimate_ahi_oximeter import UnitError, read_spo2_at
    from src.oximeter_calibration import fingerprint, load_scale
    from src.oximeter_estimate import COEFFICIENTS, estimate

    coefficients, nights, odi_range, centre, digest = COEFFICIENTS, None, None, None, None
    scale_path = OXIMETRY_SCALE if scale_path is None else scale_path
    if scale_path.is_file():
        try:
            scale = load_scale(scale_path)
            digest = fingerprint(scale_path)
        except (OSError, ValueError) as exc:
            raise UserError(f"Échelle d’oxymétrie du centre refusée ({exc}) : refaire le recalage.") from exc
        coefficients, nights = tuple(scale["coefficients"]), scale["nights"]
        odi_range, centre = scale["odi_range"], scale["centre"]
    try:
        index, refused = spo2_channel(path, review)
    except (OSError, ValueError):
        return refusal("illisible", "en-tête EDF illisible pour la SpO2")
    if refused:
        return refused
    row = next((r for r in review.qc.get("channels", []) if r["index"] == index + 1), None)
    flags = [QC_REASONS[f] for f in (row or {}).get("flags", []) if f in QC_REASONS]
    if flags:
        status = "unite" if flags == [QC_REASONS["unite_incompatible"]] else "refusee"
        return refusal(status, "voie SpO2 refusée : " + ", ".join(flags))
    try:
        spo2, rate = read_spo2_at(path, index)
    except UnitError as exc:
        return refusal("unite", str(exc))
    except (OSError, KeyError, ValueError):
        return refusal("illisible", "voie SpO2 illisible")
    try:
        result = asdict(estimate(spo2, rate, coefficients, nights, odi_range))
    except ValueError as exc:
        return refusal("refusee", str(exc))
    result["status"] = "ok" if result["interpretable"] else "non_interpretable"
    result["centre_nights"] = nights
    result["scale_centre"], result["scale_sha256"] = centre, digest
    if not result["interpretable"]:
        result["severity"] = None
    return {k: None if isinstance(v, float) and math.isnan(v) else v for k, v in result.items()}


def analyze(review, accept_warnings=False, local=None, out=None):
    """Voir `_analyze` ; consigne l'étape dans le journal technique (durée, type d'erreur, sans donnée de patient)."""
    from src.app_log import step

    with step(
        "analyse", demo=review.source is None, adaptation=local is not None, avertissements=bool(review.warnings)
    ):
        return _analyze(review, accept_warnings, local, out)


def _analyze(review, accept_warnings=False, local=None, out=None):
    """Seule chaîne d'analyse, pour l'interface et la commande : lecture OSF, oxymétrie, publication en une fois.

    `out` : dossier de sortie, nouveau et sous `prive/` ; par défaut une nouvelle session datée."""
    if review.problems:
        raise UserError("Corrigez les alertes avant de lancer l’analyse.")
    if review.warnings and not accept_warnings:
        raise UserError("Confirmez les avertissements avant de lancer l’analyse.")
    if not all(p.is_file() for p in (pc.PROBE, pc.PROBE.with_suffix(".sha256"), pc.CHECKPOINT)):
        raise UserError("Modèle absent. Consultez la section Installation du guide.")
    pc.torch.set_num_threads(3)
    weights_for = None
    if local is not None:
        from src.centre_adaptation import local_weights

        def weights_for(series):
            return local_weights(local, review, series)

    demo = review.source is None
    with tempfile.TemporaryDirectory() as d:
        path = review.source or Path(d) / "demo.edf"
        if demo:
            example(path)
        try:
            stages, tail, warnings, _, probe_hash = pc.run(
                path, review.mapping, accept_warnings, local, review.digest, weights_for
            )
        except pc.ControlError as exc:
            raise UserError(str(exc)) from exc
        except ValueError as exc:
            raise UserError("Préparation impossible. Vérifiez notamment les fenêtres constantes de 30 s.") from exc
        oxygen = None if demo else oximetry(path, review)
    if out is None:  # construit ici, donc toujours sous prive/ ; un nom unique même pour des analyses simultanées
        name = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
        out = ROOT / "prive" / "sessions" / name
    elif not out.resolve().is_relative_to((ROOT / "prive").resolve()):
        raise UserError("Dossier de sortie incompatible.")
    if out.exists():
        raise UserError("Dossier de sortie incompatible.")
    verify = None if demo else pc.unchanged(review.source, review.digest)
    try:
        export(
            out,
            stages,
            tail,
            demo,
            probe_hash,
            review.digest,
            warnings,
            local is not None,
            review.mapping,
            oxygen,
            qc=review.qc,
            verify=verify,
        )
    except pc.ControlError as exc:
        raise UserError(str(exc)) from exc
    except OSError as exc:
        raise UserError(
            "Écriture du rapport impossible : aucun dossier publié. Vérifiez la place et les droits."
        ) from exc
    return out, [STAGES[i] for i in stages]


def session_summary(folder):
    """Lignes affichées après l'analyse : version et modèle utilisés, puis oxymétrie (chiffres ou motif d'abstention).

    Lues dans les fichiers publiés de la session, pour montrer exactement ce que contient le rapport."""
    import json as _json

    from src.centre_report import oximetry_lines

    meta = _json.loads((folder / "provenance.json").read_text(encoding="utf-8"))
    model = "sonde réapprise au centre" if meta.get("training") == "centre" else "sonde de référence (PhysioNet 2018)"
    lines = [f"{meta.get('software', 'version inconnue')}    •    {model} {meta['probe'][:8]}"]
    oxygen = folder / "oxymetrie.json"
    if oxygen.is_file():
        lines.extend(line for line in oximetry_lines(_json.loads(oxygen.read_text(encoding="utf-8"))) if line)
    return lines


def sessions_folder():
    """Dossier des sessions précédentes, créé au besoin pour pouvoir l'ouvrir."""
    folder = ROOT / "prive" / "sessions"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_review(folder, original, edited, demo):
    if len(original) != len(edited) or not set(edited) <= set(STAGES):
        raise UserError("Relecture incohérente.")
    target = folder / f"relecture-{uuid4().hex[:8]}.csv"
    with target.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["debut_s", "fin_s", "prediction", "relecture", "modifie", "synthetique"])
        for i, (before, after) in enumerate(zip(original, edited, strict=True)):
            writer.writerow([i * 30, i * 30 + 30, before, after, int(before != after), int(demo)])
    return target
