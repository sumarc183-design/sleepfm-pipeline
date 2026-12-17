"""EDF neutre : signaux électriques en µV, sans annotation ni identité, pour les outils comparés.

Chaque outil lit exactement les mêmes échantillons, à la fréquence d'origine, et ne reçoit aucun stade.
"""

from pathlib import Path

import numpy as np


def edf_bytes(signals: dict[str, np.ndarray], rate: int) -> bytes:
    """Encode en EDF 16 bits (enregistrements de 1 s). Plage physique propre à chaque voie, symétrique."""
    if rate <= 0 or rate != int(rate):
        raise ValueError("Fréquence entière positive attendue")
    arrays = {name: np.asarray(x, dtype=np.float64) for name, x in signals.items()}
    sizes = {x.size for x in arrays.values()}
    if len(sizes) != 1 or any(x.ndim != 1 for x in arrays.values()):
        raise ValueError("Voies de longueurs différentes")
    n_records, rest = divmod(sizes.pop(), int(rate))
    if n_records == 0 or rest:
        raise ValueError("Durée non multiple d'une seconde")
    if any(len(name.encode("ascii")) > 16 for name in arrays):
        raise ValueError("Libellé de plus de 16 caractères")
    if not all(np.isfinite(x).all() for x in arrays.values()):
        raise ValueError("Valeurs non finies")
    limits = {name: max(1, int(np.ceil(np.abs(x).max()))) for name, x in arrays.items()}
    if max(limits.values()) > 9_999_999:
        raise ValueError("Amplitude hors de l'en-tête EDF")
    n = len(arrays)

    def column(values, width: int) -> bytes:
        return b"".join(str(v).encode("ascii").ljust(width) for v in values)

    header = b"0".ljust(8) + b"X X X X".ljust(80) + b"Startdate X X X X".ljust(80)
    header += b"01.01.85" + b"00.00.00" + column([256 * (n + 1)], 8) + b" " * 44
    header += column([n_records], 8) + column([1], 8) + column([n], 4)
    header += column(arrays, 16) + b" " * 80 * n + column(["uV"] * n, 8)
    header += column([-limits[k] for k in arrays], 8) + column([limits[k] for k in arrays], 8)
    header += column([-32767] * n, 8) + column([32767] * n, 8) + b" " * 80 * n
    header += column([int(rate)] * n, 8) + b" " * 32 * n
    digital = [np.rint(x * 32767 / limits[k]).astype("<i2").reshape(n_records, int(rate)) for k, x in arrays.items()]
    return header + np.concatenate(digital, axis=1).tobytes()


def write_neutral_edf(path: str | Path, signals: dict[str, np.ndarray], rate: int) -> None:
    path = Path(path)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(edf_bytes(signals, rate))
    partial.replace(path)
