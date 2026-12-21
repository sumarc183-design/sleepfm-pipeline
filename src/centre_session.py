"""Travail local de l'interface, indépendant de Tk."""

import csv
import json
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from scripts.check_centre_edf import unique_pairs
from scripts.predict_centre_osf import (
    BACKBONE,
    CHECKPOINT,
    PROBE,
    REQUIRED,
    ROOT,
    STAGES,
    classify,
    example,
    export,
    file_sha256,
    load_osf_backbone,
    load_weights,
    prepare,
    torch,
)
from src.data.centre_edf import InvalidEDF, inspect_edf, profile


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
        mapping = json.loads(config.read_bytes(), object_pairs_hook=unique_pairs) if config else {}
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


def analyze(review, accept_warnings=False, local=None):
    if review.problems:
        raise UserError("Corrigez les alertes avant de lancer l’analyse.")
    if review.warnings and not accept_warnings:
        raise UserError("Confirmez les avertissements avant de lancer l’analyse.")
    if not all(p.is_file() for p in (PROBE, PROBE.with_suffix(".sha256"), CHECKPOINT)):
        raise UserError("Modèle absent. Consultez la section Installation du guide.")
    torch.set_num_threads(3)
    probe_hash = file_sha256(local or PROBE)
    if file_sha256(CHECKPOINT) != BACKBONE:
        raise UserError("Le modèle OSF ne correspond pas au modèle attendu.")
    demo = review.source is None
    with tempfile.TemporaryDirectory() as d:
        path = review.source or Path(d) / "demo.edf"
        if demo:
            example(path)
        if file_sha256(path) != review.digest:
            raise UserError("Le fichier a changé. Relancez le contrôle.")
        try:
            series, tail, warnings = prepare(path, review.mapping, accept_warnings)
        except ValueError as exc:
            raise UserError("Préparation impossible. Vérifiez notamment les fenêtres constantes de 30 s.") from exc
        if file_sha256(path) != review.digest:
            raise UserError("Le fichier a changé pendant la lecture.")
    if local is None:
        weights = load_weights(PROBE)
    else:
        from src.centre_adaptation import local_weights

        weights = local_weights(local, review, series)
    if file_sha256(local or PROBE) != probe_hash:
        raise UserError("La sonde a changé pendant la lecture.")
    stages = classify(series, load_osf_backbone(CHECKPOINT), weights)
    name = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
    out = ROOT / "prive" / "sessions" / name
    if not out.resolve().is_relative_to((ROOT / "prive").resolve()):
        raise UserError("Dossier de sortie incompatible.")
    export(out, stages, tail, demo, probe_hash, review.digest, warnings, local is not None, review.mapping)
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
