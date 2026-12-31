"""Adaptation rétrospective, séparation par patient et comparaison descriptive."""

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import numpy as np
import torch
from threadpoolctl import threadpool_limits

from scripts.fit_centre_osf import BACKBONE, PROBE, ROOT, fit
from scripts.predict_centre_osf import CHECKPOINT, encode, load_weights, mapping_sha256, predict, prepare
from src.centre_report import STAGES
from src.centre_session import UserError, check
from src.data.cache_contract import file_sha256
from src.models.osf_vit1d import load_osf_backbone
from src.user_data import data_dir

PLAN = ROOT / "docs/plans/Plan adaptation locale EDF 16-12.md"
STORE = data_dir(ROOT) / "adaptations"


@dataclass(frozen=True)
class Night:
    path: Path
    digest: str
    patient: str
    split: str
    labels: np.ndarray
    line: int = 0
    warnings: tuple[str, ...] = ()


def local_file(folder, name, suffix):
    path = (folder / name).resolve()
    if not path.is_relative_to(folder) or path.suffix.lower() != suffix or not path.is_file():
        raise UserError("Fichier absent ou hors du dossier du lot.")
    return path


def labels(path, count):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != ["debut_s", "fin_s", "stade"]:
            raise UserError("Référence indépendante attendue. Les prédictions et relectures sont exclues.")
        y = []
        for i, row in enumerate(reader):
            if len(row) != 3 or row[:2] != [str(30 * i), str(30 * i + 30)] or row[2] not in STAGES or i >= count:
                raise UserError(f"Annotation incompatible à la fenêtre {i + 1}.")
            y.append(STAGES.index(row[2]))
        if len(y) != count:
            raise UserError("Annotation incomplète.")
    return np.array(y)


def preflight(manifest, config=None):
    folder = manifest.resolve().parent
    nights = []
    patients = {}
    seen = set()
    refs = set()
    mapping = None
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != ["patient", "lot", "edf", "annotations"]:
            raise UserError("En-tête attendu • patient,lot,edf,annotations")
        for i, row in enumerate(reader, 2):
            if len(row) != 4 or not row[0].strip() or row[1] not in {"train", "test"}:
                raise UserError(f"Ligne {i} du manifeste invalide.")
            patient, split = row[0].strip().casefold(), row[1]
            if patients.setdefault(patient, split) != split:
                raise UserError("Même patient dans les deux lots.")
            path = local_file(folder, row[2], ".edf")
            ref = local_file(folder, row[3], ".csv")
            review = check(path, config)
            if review.problems:
                raise UserError(f"Ligne {i} du manifeste • {review.problems[0]}")
            if mapping is not None and review.mapping != mapping:
                raise UserError("Profil modifié pendant le contrôle.")
            mapping = review.mapping
            if review.digest in seen or ref in refs:
                raise UserError("EDF ou fichier d’annotations dupliqué.")
            seen.add(review.digest)
            refs.add(ref)
            y = labels(ref, int(review.qc["duration_s"] // 30))
            nights.append(Night(path, review.digest, patient, split, y, i, tuple(review.warnings)))
    if set(patients.values()) != {"train", "test"}:
        raise UserError("Deux lots de patients distincts sont nécessaires.")
    if len(set(np.concatenate([n.labels for n in nights if n.split == "train"]))) != 5:
        raise UserError("Les cinq stades doivent figurer dans l’apprentissage.")
    return nights, mapping


def features(night, mapping, model, seen):
    if file_sha256(night.path) != night.digest:
        raise UserError("EDF modifié depuis le contrôle.")
    try:
        series, _, _ = prepare(night.path, mapping, accept_warnings=bool(night.warnings))
    except ValueError as exc:
        raise UserError("Préparation refusée. Vérifiez la qualité des fenêtres de 30 secondes.") from exc
    if len(series) != len(night.labels) or file_sha256(night.path) != night.digest:
        raise UserError("EDF incohérent après lecture.")
    fingerprint = hashlib.sha256(series).digest()
    if fingerprint in seen:
        raise UserError("Signaux préparés identiques dans plusieurs nuits.")
    seen.add(fingerprint)
    return encode(series, model), night.labels


def describe(matrix):
    n = int(matrix.sum())
    observed = int(matrix.trace())
    expected = int(matrix.sum(0) @ matrix.sum(1))
    kappa = (observed * n - expected) / (n * n - expected) if expected != n * n else None
    return dict(kappa=kappa, agreement=observed / n, confusion=matrix.tolist())


def warned(nights):
    """Avertissements à confirmer, par ligne du manifeste : « Ligne 3 • bornes atteintes »."""
    return [f"Ligne {n.line} • " + ", ".join(n.warnings) for n in nights if n.warnings]


def adapt(batch, accept_warnings=False):
    nights, mapping = batch
    if warned(nights) and not accept_warnings:
        raise UserError("Confirmez les avertissements des nuits signalées avant le calcul.")
    if file_sha256(CHECKPOINT) != BACKBONE:
        raise UserError("Empreinte OSF incompatible.")
    torch.set_num_threads(3)
    baseline = load_weights(PROBE)
    model = load_osf_backbone(CHECKPOINT)
    seen = set()
    train = [n for n in nights if n.split == "train"]
    test = [n for n in nights if n.split == "test"]
    with threadpool_limits(3):
        weights = fit(features(n, mapping, model, seen) for n in train)
    matrices = np.zeros((2, 5, 5), dtype=np.int64)
    for night in test:
        x, y = features(night, mapping, model, seen)
        for cm, w in zip(matrices, (baseline, weights), strict=True):
            np.add.at(cm, (y, predict(x, w)), 1)
    if not STORE.resolve().is_relative_to(data_dir(ROOT).resolve()):
        raise UserError("Dossier privé incompatible.")
    out = STORE / uuid4().hex
    out.mkdir(parents=True)
    path = out / "centre.npz"
    np.savez(
        path,
        weights=weights,
        version=1,
        backbone=BACKBONE,
        profile=mapping_sha256(mapping),
        sources=np.array([n.digest for n in nights]),
        signals=np.array(sorted(d.hex() for d in seen)),
    )
    report = dict(
        schema=1,
        classes=STAGES,
        plan=file_sha256(PLAN),
        baseline_sha256=file_sha256(PROBE),
        probe_sha256=file_sha256(path),
        backbone=BACKBONE,
        train=counts(train),
        test=counts(test),
        accepted_warnings=sorted({w for n in nights for w in n.warnings}),
        nights_with_warnings=sum(bool(n.warnings) for n in nights),
        reference=describe(matrices[0]),
        centre=describe(matrices[1]),
    )
    (out / "comparaison.json").write_bytes((json.dumps(report, indent=2, allow_nan=False) + "\n").encode())
    return out, report


def counts(nights):
    return dict(
        nights=len(nights), patients=len({n.patient for n in nights}), epochs=sum(len(n.labels) for n in nights)
    )


def local_weights(path, review, series):
    if review.source is None:
        raise UserError("La démo utilise uniquement la sonde de référence.")
    report = json.loads(path.with_name("comparaison.json").read_bytes())
    if file_sha256(path) != report["probe_sha256"]:
        raise UserError("Empreinte de sonde locale incorrecte.")
    with np.load(path, allow_pickle=False) as data:
        if data["version"] != 1 or data["backbone"] != BACKBONE or data["profile"] != mapping_sha256(review.mapping):
            raise UserError("Modèle ou profil de voies incompatible.")
        if review.digest in data["sources"] or hashlib.sha256(series).hexdigest() in data["signals"]:
            raise UserError("Cette nuit appartient déjà au lot d’adaptation.")
        w = data["weights"]
        if w.shape != (769, 5) or not np.isfinite(w).all():
            raise UserError("Sonde locale invalide.")
        return w
