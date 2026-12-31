"""IAH estimé par l'oxymètre seul sur un EDF : ODI, puis échelle apprise sur SHHS-1 (outil de recherche).

    python scripts/estimate_ahi_oximeter.py nuit.edf                 # voie nommée SpO2 ou SaO2
    python scripts/estimate_ahi_oximeter.py nuit.edf --channel "Pulse Ox"
    python scripts/estimate_ahi_oximeter.py nuit.edf --scale prive/echelle_centre.json   # échelle du centre

Rien n'est écrit sur le disque ; la sortie est un JSON. Pas un diagnostic : voir `src/oximeter_estimate.py`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__:  # lancé comme fichier (python scripts/…) ; installé, le paquet suffit
    sys.path.insert(0, str(ROOT))

from src.data.nsrr_signals import _field, read_edf, signal_names  # noqa: E402
from src.errors import InputError  # noqa: E402
from src.oximeter_calibration import load_scale  # noqa: E402
from src.oximeter_estimate import COEFFICIENTS  # noqa: E402

DEFAULT_NAMES = ("SpO2", "SaO2", "SPO2", "SAO2", "Sat", "OSAT")


def header_names(path: Path) -> list[str]:
    """Noms des voies lus dans l'en-tête seul : le corps de l'EDF n'est lu qu'une fois, pour la voie choisie."""
    with path.open("rb") as handle:
        head = handle.read(256)
        if len(head) < 256:
            raise InputError("EDF tronqué")
        n_signals = int(head[252:256])
        rest = handle.read(int(head[184:192]) - 256)
    if len(rest) < 96 * n_signals:
        raise InputError("En-tête EDF tronqué")
    return signal_names(_field(rest, 0, 16, n_signals), _field(rest, 16 * n_signals, 80, n_signals))


def spo2_index(names: list[str], channel: str | None) -> int:
    wanted = (channel,) if channel else DEFAULT_NAMES
    found = [i for i, name in enumerate(names) if name.strip() in wanted]
    if len(found) != 1:
        raise InputError(f"Voie SpO2 introuvable ou ambiguë (cherché : {', '.join(wanted)}) ; préciser --channel")
    return found[0]


class UnitError(InputError):
    """Voie SpO2 dans une unité autre que %."""


def read_spo2_at(path: Path, index: int):
    """SpO2 en % et fréquence de la voie `index` (à partir de 0) ; seul le corps de cette voie est lu."""
    data = read_edf(path, [index])
    unit = data["units"][index].strip()
    if unit not in ("%", ""):
        raise UnitError(f"SpO2 en % attendue (unité {unit!r})")
    return data["signals"][index], float(data["sample_rates"][index])


def read_spo2(path: Path, channel: str | None):
    """SpO2 en % et fréquence de la voie choisie ; seul le corps de cette voie est lu."""
    return read_spo2_at(path, spo2_index(header_names(path), channel))


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("edf", type=Path)
    parser.add_argument("--channel", help="nom exact de la voie SpO2 dans l'EDF, ou son numéro (à partir de 1)")
    parser.add_argument("--scale", type=Path, help="échelle du centre écrite par scripts/recalibrate_oximeter.py")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows en cp1252 : « ≥ 30 » sinon refusé
    coefficients, nights, odi_range = COEFFICIENTS, None, None
    if args.scale:
        try:
            scale = load_scale(args.scale)
        except ValueError as exc:
            parser.error(str(exc))
        coefficients, nights, odi_range = tuple(scale["coefficients"]), scale["nights"], scale["odi_range"]
    from src.oximetry_check import MEASURED, channel_source, measure

    mapping = {"SpO2": channel_source(args.channel)} if args.channel else {}
    result = measure(args.edf, mapping, None, coefficients, nights, odi_range)
    if result["status"] not in MEASURED:  # même contrôle et même motif que l'application et le recalage
        raise SystemExit(f"Pas d'estimation : {result['reason']}")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return result


def command(argv: list[str] | None = None) -> int:
    """Point d'entrée de la commande installée : 0 après un calcul réussi (`main` rend le résultat, pour les tests)."""
    main(argv)
    return 0


if __name__ == "__main__":
    sys.exit(command())
