"""Seul chemin de l'oxymétrie : voie SpO2, contrôle qualité, lecture, estimation.

Partagé par l'application (`src/centre_session.py`), la commande `scripts/estimate_ahi_oximeter.py` et le recalage
`scripts/recalibrate_oximeter.py` : une nuit dont la SpO2 est refusée par l'un l'est par tous, avec le même motif.
"""

import math
from dataclasses import asdict

QC_REASONS = {
    "signal_constant": "signal constant",
    "trop_de_valeurs_aux_bornes": "valeurs aux bornes",
    "libelle_absent_ou_ambigu": "libellé ambigu",
    "unite_incompatible": "unité autre que %",
}
MEASURED = ("ok", "non_interpretable")  # les autres statuts sont des refus, sans aucun chiffre


def channel_source(value: str) -> str | int:
    """Option `--channel` des commandes : un numéro de voie (à partir de 1) ou un nom exact."""
    return int(value) if value.strip().isdigit() else value


def refusal(status, reason):
    """Résultat d'oxymétrie sans chiffre ni classe : `status` stable pour le JSON, `reason` pour le rapport."""
    return {"status": status, "reason": reason, "interpretable": False, "severity": None}


def spo2_channel(path, mapping):
    """Indice EDF (à partir de 0) de la voie SpO2 : celle du profil si elle y est, sinon les noms usuels."""
    from scripts.estimate_ahi_oximeter import DEFAULT_NAMES, header_names

    names = [name.strip() for name in header_names(path)]
    source = (mapping or {}).get("SpO2")
    if isinstance(source, int):
        if not 1 <= source <= len(names):
            return None, refusal("absente", f"voie {source} inexistante : l'EDF a {len(names)} voies")
        found = [source - 1]
    else:
        wanted = (source.strip(),) if isinstance(source, str) else DEFAULT_NAMES
        found = [i for i, name in enumerate(names) if name in wanted]
        if not found:  # libellé en double : lu « libellé|capteur » (signal_names), donc plus reconnu tel quel
            found = [i for i, name in enumerate(names) if "|" in name and name.split("|", 1)[0] in wanted]
    if not found:
        return None, refusal("absente", "aucune voie SpO2 reconnue (préciser la voie dans le profil si elle existe)")
    if len(found) > 1:
        numbers = ", ".join(str(i + 1) for i in found)
        return None, refusal(
            "ambigue",
            f"plusieurs voies SpO2 possibles (voies {numbers}) : préciser le numéro de voie (profil ou --channel)",
        )
    return found[0], None


def measure(path, mapping=None, qc=None, coefficients=None, nights=None, odi_range=None):
    """Oxymétrie d'une nuit, toujours un dictionnaire avec `status` : `ok`, `non_interpretable`, ou un refus
    (`absente`, `ambigue`, `refusee`, `unite`, `illisible`) sans aucun chiffre ni classe.

    `qc` : contrôle de l'EDF déjà fait par l'application (`inspect_edf`) ; sinon il est fait ici, sur la seule voie
    SpO2, avec les mêmes règles. Une voie refusée au contrôle n'est jamais calculée."""
    from scripts.estimate_ahi_oximeter import UnitError, read_spo2_at
    from src.data.centre_edf import InvalidEDF, inspect_edf
    from src.oximeter_estimate import COEFFICIENTS, estimate

    mapping = mapping or {}
    try:
        index, refused = spo2_channel(path, mapping)
    except (OSError, ValueError):
        return refusal("illisible", "en-tête EDF illisible pour la SpO2")
    if refused:
        return refused
    if qc is None:
        try:
            qc = inspect_edf(path, {k: v for k, v in mapping.items() if k == "SpO2"} or {"SpO2": index + 1}, ["SpO2"])
        except (OSError, ValueError, InvalidEDF):
            return refusal("illisible", "EDF illisible au contrôle de la SpO2")
    row = next((r for r in qc.get("channels", []) if r["index"] == index + 1), None)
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
        result = asdict(estimate(spo2, rate, coefficients or COEFFICIENTS, nights, odi_range))
    except ValueError as exc:
        return refusal("refusee", str(exc))
    result["status"] = "ok" if result["interpretable"] else "non_interpretable"
    return {k: None if isinstance(v, float) and math.isnan(v) else v for k, v in result.items()}
