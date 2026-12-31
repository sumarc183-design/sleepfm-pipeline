"""Travail local de l'interface, indépendant de Tk."""

import csv
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from scripts import predict_centre_osf as pc
from scripts.check_centre_edf import read_mapping
from scripts.predict_centre_osf import REQUIRED, ROOT, STAGES, example, export, file_sha256
from src.data.centre_edf import InvalidEDF, inspect_edf, mapping_sha256, profile
from src.oximetry_check import QC_REASONS, refusal  # noqa: F401  (réexportés pour l'interface et les tests)
from src.user_data import data_dir

OXIMETRY_SCALE = data_dir(ROOT) / "echelle_oxymetre.json"  # écrite par scripts/recalibrate_oximeter.py
# Limites techniques du prototype, reprises dans PREDICTION_EDF.md et ERREURS.md (test : tests/test_doc_parameters.py).
MAX_FILE_BYTES = 1_500_000_000
MIN_DURATION_S, MAX_DURATION_S = 30, 24 * 3600
MIN_RATE_HZ, MAX_RATE_HZ = 1, 1024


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
        if path.stat().st_size > MAX_FILE_BYTES:
            raise UserError("Le fichier dépasse la limite de 1,5 Go.")
        try:
            digest = file_sha256(path)
            qc = inspect_edf(path, mapping, REQUIRED)
        except InvalidEDF as exc:
            raise UserError("EDF refusé • " + str(exc).replace("_", " ")) from exc
    problems = []
    doubled = [row["index"] for row in qc["channels"] if "libelle_absent_ou_ambigu" in row["flags"]]
    if doubled:  # cause première : la voie qui porte le bon libellé n'est pas identifiable
        problems.append(
            "Libellé absent ou en double • voies " + ", ".join(map(str, doubled)) + " : désignez-les par leur numéro."
        )
    missing = [k for k in REQUIRED if k in qc["missing"]]
    if missing:
        problems.append("Voies absentes • " + ", ".join(missing))
    if not MIN_DURATION_S <= qc["duration_s"] <= MAX_DURATION_S:
        problems.append("Durée attendue entre 30 secondes et 24 heures.")
    for row in qc["channels"]:
        hz = row["hz"]
        if row["channel"] in REQUIRED and (not MIN_RATE_HZ <= hz <= MAX_RATE_HZ or not hz.is_integer()):
            problems.append(f"Fréquence incompatible sur la voie {row['index']}.")
    if qc["blocking"] and not problems:
        problems.append("Voies refusées • " + ", ".join(qc["blocking"]).replace("_", " "))
    return Review(source, mapping, digest, qc, problems, [w.replace("_", " ") for w in qc["warnings"]])


def spo2_channel(path, review):
    """Voie SpO2 du profil de la relecture ; voir `src.oximetry_check.spo2_channel`."""
    from src.oximetry_check import spo2_channel as channel

    return channel(path, review.mapping)


def oximetry(path, review, scale_path=None):
    """IAH estimé par l'oxymètre seul, avec l'échelle du centre si elle existe.

    Toujours un dictionnaire avec `status` : `ok`, `non_interpretable`, ou un refus (`absente`, `ambigue`, `refusee`,
    `unite`, `illisible`) sans aucun chiffre ni classe. La voie est celle du profil et son contrôle est celui de
    `review.qc` ; une voie refusée n'est jamais calculée. Les stades ne dépendent pas de ce résultat."""
    from src.oximeter_calibration import fingerprint, load_scale
    from src.oximeter_estimate import COEFFICIENTS
    from src.oximetry_check import MEASURED, measure

    coefficients, nights, odi_range, centre, digest, skipped = COEFFICIENTS, None, None, None, None, None
    weaker = None  # recalage qui, en validation croisée, ne fait pas mieux que l'échelle de SHHS-1
    scale_path = OXIMETRY_SCALE if scale_path is None else scale_path
    if scale_path.is_file():
        try:
            scale = load_scale(scale_path)
            digest = fingerprint(scale_path)
        except (OSError, ValueError) as exc:
            raise UserError(f"Échelle d’oxymétrie du centre refusée ({exc}) : refaire le recalage.") from exc
        if scale["profile_sha256"] == mapping_sha256(review.mapping):
            coefficients, nights = tuple(scale["coefficients"]), scale["nights"]
            odi_range, centre = scale["odi_range"], scale["centre"]
            check = scale.get("cross_validation") or {}
            if isinstance(check.get("gap"), float | int) and check["gap"] <= 0:
                kappas = (check.get("kappa_centre_scale"), check.get("kappa_shhs1_scale"))
                detail = (
                    f" (κ {kappas[0]:.2f} contre {kappas[1]:.2f})"
                    if all(isinstance(k, float | int) for k in kappas)
                    else ""
                )
                weaker = f"Recalage sans gain sur l'échelle de SHHS-1 en validation croisée{detail} : à vérifier."
        else:  # apprise sur des EDF lus avec un autre profil de voies : pas pour cet examen
            skipped, digest = scale["centre"], None
    result = measure(path, review.mapping, review.qc, coefficients, nights, odi_range)
    if result["status"] in MEASURED:
        result["centre_nights"] = nights
        result["scale_centre"], result["scale_sha256"] = centre, digest
        result["scale_skipped"] = skipped
        if weaker:
            result["warnings"] = [*result.get("warnings", []), weaker]
        if not result["interpretable"]:
            result["severity"] = None  # aucune classe dans le rapport d'une nuit non interprétable
    return result


def analyze(review, accept_warnings=False, local=None, out=None):
    """Voir `_analyze` ; consigne l'étape dans le journal technique (durée, type d'erreur, sans donnée de patient)."""
    from src.app_log import step

    with step(
        "analyse", demo=review.source is None, adaptation=local is not None, avertissements=bool(review.warnings)
    ):
        return _analyze(review, accept_warnings, local, out)


def _analyze(review, accept_warnings=False, local=None, out=None):
    """Seule chaîne d'analyse, pour l'interface et la commande : lecture OSF, oxymétrie, publication en une fois.

    `out` : dossier de sortie, nouveau et dans le dossier des données (`src/user_data.py`) ; par défaut une nouvelle
    session datée."""
    if review.problems:
        raise UserError("Corrigez les alertes avant de lancer l’analyse.")
    if review.warnings and not accept_warnings:
        raise UserError("Confirmez les avertissements avant de lancer l’analyse.")
    missing = [p.name for p in (pc.CHECKPOINT, pc.PROBE, pc.PROBE.with_suffix(".sha256")) if not p.is_file()]
    if missing:
        raise UserError(
            f"Modèle absent : {', '.join(missing)}. Depuis le dépôt, lancez « python scripts/setup_models.py » ; "
            "sinon, réinstallez l’application."
        )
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
    # Construit ici, donc toujours dans le dossier des données ; un nom unique même pour des analyses simultanées.
    if out is None:
        name = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
        out = data_dir(ROOT) / "sessions" / name
    elif not out.resolve().is_relative_to(data_dir(ROOT).resolve()):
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
    folder = data_dir(ROOT) / "sessions"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def load_session(folder):
    """Reprise d'une session publiée : (prédictions, dernière relecture enregistrée, démo ?).

    Relit `stades.csv` ; la relecture est celle du CSV `relecture-*.csv` le plus récent, s'il en existe un, et doit
    reprendre les mêmes prédictions. Un dossier incomplet ou modifié est refusé sans rien corriger."""
    folder = Path(folder)
    if not (folder / "provenance.json").is_file() or not (folder / "stades.csv").is_file():
        raise UserError("Ce dossier n'est pas une session publiée par l'application.")
    try:
        with (folder / "stades.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        original = [row["stade"] for row in rows]
        demo = {row["synthetique"] for row in rows} == {"1"}
        edited = original.copy()
        reviews = sorted(folder.glob("relecture-*.csv"), key=lambda p: p.stat().st_mtime)
        if reviews:
            with reviews[-1].open(encoding="utf-8-sig", newline="") as stream:
                saved = list(csv.DictReader(stream))
            if [row["prediction"] for row in saved] != original:
                raise UserError("La dernière relecture ne correspond pas aux prédictions de la session.")
            edited = [row["relecture"] for row in saved]
    except (OSError, KeyError, csv.Error, UnicodeDecodeError) as exc:
        raise UserError("Session illisible : fichiers incomplets ou modifiés.") from exc
    if not original or not set(original) | set(edited) <= set(STAGES):
        raise UserError("Session illisible : fichiers incomplets ou modifiés.")
    return original, edited, demo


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
