"""Recaler l'échelle de l'oxymètre sur les nuits déjà notées d'un centre (outil de recherche).

    python scripts/recalibrate_oximeter.py nuits.csv --out prive/echelle_centre.json
    python scripts/estimate_ahi_oximeter.py nuit.edf --scale prive/echelle_centre.json

`nuits.csv` (UTF-8) a deux colonnes, `edf` et `iah` : le chemin de l'EDF (relatif au fichier CSV ou absolu) et
l'IAH noté par le centre pour cette nuit. Il faut au moins 10 nuits interprétables, et 50 sont recommandées
(critère validé à Athènes le 24 décembre 2026, voir `src/oximeter_calibration.py`). Les nuits que l'oxymètre ne
permet pas d'interpréter (moins de 4 h évaluables) sont écartées et comptées. Le fichier écrit ne contient ni chemin
ni valeur par nuit.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.estimate_ahi_oximeter import read_spo2  # noqa: E402
from src.oximeter_calibration import fit_scale, scale_record, write_scale  # noqa: E402
from src.oximeter_estimate import COEFFICIENTS, estimate  # noqa: E402


def read_nights(table: Path) -> list[tuple[Path, float]]:
    with table.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not {"edf", "iah"} <= set(reader.fieldnames):
            raise SystemExit("Colonnes attendues : edf, iah")
        rows = []
        for line, row in enumerate(reader, start=2):
            try:
                ahi = float(row["iah"].replace(",", "."))
            except (AttributeError, ValueError):
                raise SystemExit(f"IAH illisible à la ligne {line}") from None
            if not 0 <= ahi < 200:
                raise SystemExit(f"IAH hors plage à la ligne {line}")
            path = Path(row["edf"].strip())
            rows.append((path if path.is_absolute() else table.parent / path, ahi))
    if not rows:
        raise SystemExit("Aucune nuit dans le tableau")
    return rows


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("table", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="nouveau fichier d'échelle (JSON)")
    parser.add_argument("--channel", help="nom exact de la voie SpO2, le même dans tous les EDF")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows en cp1252 : « ≥ 30 » sinon refusé
    if args.out.exists():
        parser.error("Le fichier d'échelle existe déjà : choisir un nouveau nom")
    odi_values, ahi, excluded, unreadable = [], [], 0, 0
    for path, scored in read_nights(args.table):
        try:
            result = estimate(*read_spo2(path, args.channel))
        except (OSError, ValueError, SystemExit):
            unreadable += 1
            continue
        if not result.interpretable:
            excluded += 1
            continue
        odi_values.append(result.odi)
        ahi.append(scored)
    try:
        coefficients = fit_scale(odi_values, ahi)
    except ValueError as exc:
        parser.error(f"{exc} ; {excluded} non interprétables, {unreadable} illisibles")
    record = scale_record(coefficients, odi_values, ahi)
    write_scale(args.out, record)
    summary = {
        **record,
        "shhs1_coefficients": list(COEFFICIENTS),
        "excluded_not_interpretable": excluded,
        "unreadable": unreadable,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    main()
