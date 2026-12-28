"""Travail local de l'interface, indépendant de Tk."""

import csv
import json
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


def oximetry(path, scale_path=OXIMETRY_SCALE):
    """IAH estimé par l'oxymètre seul si l'EDF a une voie SpO2, avec l'échelle du centre si elle existe.

    Sans voie SpO2 reconnue, rien ; une voie trouvée mais inutilisable est signalée sans arrêter l'analyse."""
    from dataclasses import asdict

    from scripts.estimate_ahi_oximeter import read_spo2
    from src.oximeter_calibration import load_scale
    from src.oximeter_estimate import COEFFICIENTS, estimate

    coefficients, nights = COEFFICIENTS, None
    if scale_path.is_file():
        try:
            scale = load_scale(scale_path)
        except ValueError as exc:
            raise UserError("Échelle d’oxymétrie du centre illisible : refaire le recalage.") from exc
        coefficients, nights = tuple(scale["coefficients"]), scale["nights"]
    try:
        spo2, rate = read_spo2(path, None)
    except (SystemExit, OSError, ValueError, KeyError):
        return None
    try:
        result = asdict(estimate(spo2, rate, coefficients, nights))
    except ValueError as exc:
        return {"error": str(exc)}
    result["centre_nights"] = nights
    return {k: None if isinstance(v, float) and math.isnan(v) else v for k, v in result.items()}


def analyze(review, accept_warnings=False, local=None):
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
        oxygen = None if demo else oximetry(path)
    name = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
    out = ROOT / "prive" / "sessions" / name
    if not out.resolve().is_relative_to((ROOT / "prive").resolve()):
        raise UserError("Dossier de sortie incompatible.")
    export(out, stages, tail, demo, probe_hash, review.digest, warnings, local is not None, review.mapping, oxygen)
    (out / "controle.json").write_bytes((json.dumps(review.qc, indent=2) + "\n").encode())
    return out, [STAGES[i] for i in stages]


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
