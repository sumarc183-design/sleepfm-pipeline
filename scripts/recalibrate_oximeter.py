"""Recaler l'échelle de l'oxymètre sur les nuits déjà notées d'un centre (outil de recherche).

    python scripts/recalibrate_oximeter.py nuits.csv --centre "Centre A" --out prive/echelle_centre.json
    python scripts/estimate_ahi_oximeter.py nuit.edf --scale prive/echelle_centre.json

`nuits.csv` (UTF-8) a deux colonnes, `edf` et `iah` : le chemin de l'EDF (relatif au fichier CSV ou absolu) et
l'IAH noté par le centre pour cette nuit ; une colonne `patient` facultative (identifiant interne) permet de
compter les patients distincts, qui doivent alors être au moins 10. Il faut au moins 10 nuits interprétables, et
50 sont recommandées (critère validé à Athènes le 24 décembre 2026, voir `src/oximeter_calibration.py`). Un même EDF
cité deux fois, même sous deux noms (contenu identique), refuse tout le tableau. Les nuits que l'oxymètre ne permet
pas d'interpréter sont écartées et comptées. Une relation inversée (pente nulle ou négative) est refusée. Le fichier
écrit ne contient ni chemin ni valeur par nuit.

L'échelle garde l'empreinte du profil de voies (`--profil`, ou `--channel` équivalant au profil {"SpO2": voie}, ou
le profil standard) : l'application ne l'applique qu'aux examens lus avec ce même profil, sinon elle garde l'échelle
de SHHS-1 et le rapport le dit.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__:  # lancé comme fichier (python scripts/…) ; installé, le paquet suffit
    sys.path.insert(0, str(ROOT))

from scripts.check_centre_edf import read_mapping  # noqa: E402
from src.data.centre_edf import mapping_sha256, profile  # noqa: E402
from src.errors import InputError  # noqa: E402
from src.oximeter_calibration import centre_name, fingerprint, fit_scale, scale_record, write_scale  # noqa: E402
from src.oximeter_estimate import COEFFICIENTS  # noqa: E402
from src.oximetry_check import MEASURED, channel_source, measure  # noqa: E402


def read_nights(table: Path) -> list[tuple[Path, float, str | None]]:
    """(EDF, IAH noté, patient ou None) par ligne ; refuse un EDF cité deux fois, par chemin ou par contenu."""
    with table.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not {"edf", "iah"} <= set(reader.fieldnames):
            raise InputError("Colonnes attendues : edf, iah (et patient, facultative)")
        with_patient = "patient" in reader.fieldnames
        rows, seen_paths, seen_contents = [], {}, {}
        for line, row in enumerate(reader, start=2):
            try:
                ahi = float(row["iah"].replace(",", "."))
            except (AttributeError, ValueError):
                raise InputError(f"IAH illisible à la ligne {line}") from None
            if not 0 <= ahi < 200:
                raise InputError(f"IAH hors plage à la ligne {line}")
            path = Path(row["edf"].strip())
            path = path if path.is_absolute() else table.parent / path
            patient = (row.get("patient") or "").strip() if with_patient else None
            if with_patient and not patient:
                raise InputError(f"Patient manquant à la ligne {line}")
            key = str(path.resolve()).casefold()
            if key in seen_paths:
                raise InputError(f"EDF cité deux fois (lignes {seen_paths[key]} et {line})")
            seen_paths[key] = line
            try:
                content = fingerprint(path)
            except OSError:
                content = None  # illisible : compté plus loin
            if content is not None:
                if content in seen_contents:
                    raise InputError(f"Même EDF sous deux noms (lignes {seen_contents[content]} et {line})")
                seen_contents[content] = line
            rows.append((path, ahi, patient))
    if not rows:
        raise InputError("Aucune nuit dans le tableau")
    return rows


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("table", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="nouveau fichier d'échelle (JSON)")
    parser.add_argument("--centre", required=True, help="nom court du centre, écrit dans l'échelle et le rapport")
    voies = parser.add_mutually_exclusive_group()
    voies.add_argument("--profil", type=Path, help="profil JSON du centre, le même que celui des analyses")
    voies.add_argument(
        "--channel", help="nom exact ou numéro (à partir de 1) de la voie SpO2, le même dans tous les EDF"
    )
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows en cp1252 : « ≥ 30 » sinon refusé
    if args.out.exists():
        parser.error("Le fichier d'échelle existe déjà : choisir un nouveau nom")
    try:
        centre = centre_name(args.centre)
    except ValueError as exc:
        parser.error(str(exc))
    try:
        mapping = (
            read_mapping(args.profil)
            if args.profil
            else ({"SpO2": channel_source(args.channel)} if args.channel else {})
        )
        profile(mapping)
    except (OSError, ValueError) as exc:
        parser.error(f"Profil JSON illisible ou ambigu ({exc})")
    odi_values, ahi, patients, excluded, unreadable, refused = [], [], [], 0, 0, 0
    reasons = Counter()  # motifs fixes du contrôle, jamais un chemin ni un nom de patient
    try:
        nights = read_nights(args.table)
    except InputError as exc:
        parser.error(str(exc))
    with_patient = nights[0][2] is not None
    for path, scored, patient in nights:
        result = measure(path, mapping)  # même voie et même contrôle que l'application avec ce profil
        if result["status"] == "illisible":
            unreadable += 1
            continue
        if result["status"] not in MEASURED:
            refused += 1
            reasons[result["reason"]] += 1
            continue
        if not result["interpretable"]:
            excluded += 1
            continue
        odi_values.append(result["odi"])
        ahi.append(scored)
        patients.append(patient)
    try:
        coefficients = fit_scale(odi_values, ahi)
        record = scale_record(
            coefficients,
            odi_values,
            ahi,
            centre,
            len(set(patients)) if with_patient else None,
            mapping_sha256(mapping),
            patients if with_patient else None,
        )
    except ValueError as exc:
        detail = "".join(f" ; {n} × {reason}" for reason, n in reasons.most_common())
        parser.error(
            f"{exc} ; {refused} refusées au contrôle, {excluded} non interprétables, {unreadable} illisibles{detail}"
        )
    write_scale(args.out, record)
    summary = {
        **record,
        "shhs1_coefficients": list(COEFFICIENTS),
        "refused_quality": refused,
        "refused_reasons": dict(reasons.most_common()),
        "excluded_not_interpretable": excluded,
        "unreadable": unreadable,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def command(argv: list[str] | None = None) -> int:
    """Point d'entrée de la commande installée : 0 après un calcul réussi (`main` rend le résultat, pour les tests)."""
    main(argv)
    return 0


if __name__ == "__main__":
    sys.exit(command())
