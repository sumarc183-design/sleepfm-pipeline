"""Contrôle technique local d'un fichier ou d'un dossier EDF, sans diagnostic."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if not __package__:  # lancé comme fichier (python scripts/…) ; installé, le paquet suffit
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.centre_edf import TARGETS, InvalidEDF, inspect_edf, profile


def unique_pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate")
    return result


def read_mapping(path):
    """Profil de voies JSON (BOM accepté) ; une clé en double est refusée. Sans fichier, profil standard."""
    return json.loads(path.read_bytes(), object_pairs_hook=unique_pairs) if path else {}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Fichier EDF ou dossier sans sous-dossiers")
    parser.add_argument("--out", type=Path, required=True, help="Nouveau rapport JSON local")
    parser.add_argument("--mapping", type=Path, help="Profil JSON, nom cible vers libellé EDF")
    parser.add_argument(
        "--require",
        nargs="+",
        choices=TARGETS,
        default=["EEG_C3_A2", "EOG_E1_A2", "EMG_Chin"],
        help="Voies demandées pour le contrôle technique",
    )
    args = parser.parse_args(argv)
    try:
        profile(mapping := read_mapping(args.mapping))
    except (OSError, ValueError):
        parser.error("Profil absent, invalide ou ambigu.")
    try:
        candidates = args.source.iterdir() if args.source.is_dir() else [args.source]
        files = sorted(
            (p for p in candidates if p.suffix.lower() == ".edf" and p.is_file() and not p.is_symlink()),
            key=lambda p: (p.name.casefold(), p.name),
        )
    except OSError:
        parser.error("Source inaccessible.")
    if not files:
        parser.error("Aucun fichier EDF accessible.")
    if args.out.suffix.lower() != ".json" or args.out.exists():
        parser.error("Choisir un nouveau fichier .json.")
    reports = []
    for number, path in enumerate(files, 1):
        try:
            row = inspect_edf(path, mapping, args.require)
        except InvalidEDF as exc:
            row = dict(status="rejected", issues=[str(exc)])
        except OSError:
            row = dict(status="rejected", issues=["lecture_impossible"])
        reports.append(dict(number=number, **row))
    counts = Counter(r["status"] for r in reports)
    report = dict(schema=1, required=args.require, counts=dict(counts), files=reports)
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, indent=2, allow_nan=False)
            out.write("\n")
    except OSError:
        parser.error("Écriture du rapport impossible.")
    print(
        f"{len(files)} EDF | sans alerte {counts['ok']} | à vérifier {counts['review']} | refusés {counts['rejected']}"
    )
    return int(counts["ok"] != len(files))


if __name__ == "__main__":
    sys.exit(main())
