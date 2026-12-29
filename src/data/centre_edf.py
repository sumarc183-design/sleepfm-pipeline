"""Import local de signaux EDF continus à leurs fréquences natives, hors caches de recherche."""

import hashlib
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import numpy as np

from src.data.osf_input import OSF_CHANNELS

BLOCK_SAMPLES = 1_048_576
TARGETS = (*OSF_CHANNELS, "SpO2")
UNITS = {"uV", "mV", "V", "%", "mmHg", "cmH2O", "L/s", "mV/V", "a.u."}
# Choix technique du 16 décembre 2026 : au-delà de cette part d'échantillons aux bornes ou hors plage, voie refusée.
MAX_LIMIT_SHARE = 0.05


class InvalidEDF(ValueError):
    """Motif fixe utilisable dans le rapport local."""


@dataclass(frozen=True)
class Channel:
    label: str
    unit: str
    samples: int
    low: int
    high: int
    minimum: float
    maximum: float

    def physical(self, digital):
        gain = (self.maximum - self.minimum) / (self.high - self.low)
        return (digital.astype(np.float64) - self.low) * gain + self.minimum


@dataclass(frozen=True)
class Header:
    records: int
    seconds: float
    channels: tuple[Channel, ...]

    @property
    def width(self):
        return sum(c.samples for c in self.channels)


def read_header(stream: BinaryIO) -> Header:
    """Positionne la lecture au début des signaux. Les champs patient et examen sont ignorés."""
    raw = stream.read(256)
    if len(raw) != 256 or raw[:8].strip() != b"0":
        raise InvalidEDF("format_ou_entete_invalide")
    if raw[192:197] == b"EDF+D":
        raise InvalidEDF("edf_discontinu")
    try:
        count = int(raw[252:256])
        offset = int(raw[184:192])
        records = int(raw[236:244])
        seconds = float(raw[244:252])
        if not 1 <= count <= 1024 or offset != 256 * (1 + count):
            raise InvalidEDF("taille_entete_invalide")
        if records <= 0 or not math.isfinite(seconds) or seconds <= 0:
            raise InvalidEDF("duree_invalide")
        fields = stream.read(offset - 256)
        if len(fields) != offset - 256:
            raise InvalidEDF("entete_tronque")

        def column(start, width, index):
            pos = start * count + index * width
            return fields[pos : pos + width].decode("latin1").strip()

        channels = []
        for i in range(count):
            c = Channel(
                column(0, 16, i),
                column(96, 8, i).replace("µ", "u"),
                int(column(216, 8, i)),
                int(column(120, 8, i)),
                int(column(128, 8, i)),
                float(column(104, 8, i)),
                float(column(112, 8, i)),
            )
            if c.samples <= 0 or not math.isfinite(c.samples / seconds):
                raise InvalidEDF("frequence_invalide")
            if (
                not -32768 <= c.low < c.high <= 32767
                or not math.isfinite(c.maximum - c.minimum)
                or c.minimum == c.maximum
            ):
                raise InvalidEDF("etalonnage_invalide")
            channels.append(c)
    except InvalidEDF:
        raise
    except (ValueError, OverflowError):
        raise InvalidEDF("champ_numerique_invalide") from None
    header = Header(records, seconds, tuple(channels))
    if header.width > 8_388_608:
        raise InvalidEDF("bloc_trop_grand")
    if os.fstat(stream.fileno()).st_size != offset + records * header.width * 2:
        raise InvalidEDF("taille_donnees_incoherente")
    return header


def blocks(stream: BinaryIO, header: Header):
    """Blocs de données numériques, une matrice par canal, dans l'ordre EDF."""
    width = header.width
    edges = np.cumsum([0, *(c.samples for c in header.channels)])
    step = max(1, BLOCK_SAMPLES // width)
    for start in range(0, header.records, step):
        n = min(step, header.records - start)
        data = stream.read(2 * n * width)
        if len(data) != 2 * n * width:
            raise InvalidEDF("lecture_incomplete")
        matrix = np.frombuffer(data, dtype="<i2").reshape(n, width)
        yield tuple(matrix[:, a:b] for a, b in zip(edges[:-1], edges[1:], strict=True))


def assign(names: dict[str | int, str], channels: tuple[Channel, ...]) -> list[str | None]:
    """Cible de chaque voie, par numéro EDF (à partir de 1) ou par libellé exact."""
    targets = []
    for number, channel in enumerate(channels, 1):
        if number in names and (channel.label in names or channel.label == "EDF Annotations"):
            raise InvalidEDF("voie_ambigue")
        targets.append(names.get(number, names.get(channel.label)))
    return targets


def physical_blocks(path: Path, mapping: dict[str, str | int], required: list[str]):
    """Importe les voies demandées en unités EDF natives, sans mélange ni rééchantillonnage."""
    names = profile(mapping)
    if not required or not set(required) <= set(TARGETS):
        raise ValueError("voies_requises_invalides")
    with path.open("rb") as stream:
        header = read_header(stream)
        selected = {}
        for i, target in enumerate(assign(names, header.channels)):
            if target in required:
                if target in selected:
                    raise InvalidEDF("voie_ambigue")
                selected[target] = i
        if set(selected) != set(required):
            raise InvalidEDF("voies_requises_absentes")
        for data in blocks(stream, header):
            yield {
                name: (
                    header.channels[i].samples / header.seconds,
                    header.channels[i].unit,
                    header.channels[i].physical(data[i]).reshape(-1),
                )
                for name, i in selected.items()
            }


def valid_source(value) -> bool:
    if isinstance(value, str):
        return value.strip() not in ("", "EDF Annotations")
    return type(value) is int and value >= 1


def mapping_sha256(mapping: dict) -> str:
    """Empreinte du profil de voies, la même dans la provenance, une sonde locale et une échelle d'oxymètre."""
    return hashlib.sha256(json.dumps(mapping, sort_keys=True).encode()).hexdigest()


def profile(mapping) -> dict[str | int, str]:
    """{libellé ou numéro de voie: cible} ; le numéro sert quand plusieurs voies portent le même libellé."""
    if not isinstance(mapping, dict) or any(k not in TARGETS or not valid_source(v) for k, v in mapping.items()):
        raise ValueError("profil_invalide")
    sources = {k: mapping.get(k, k) for k in TARGETS}
    names = {v.strip() if isinstance(v, str) else v: k for k, v in sources.items()}
    if len(names) != len(TARGETS):
        raise ValueError("source_en_double")
    return names


def unit_problem(target: str | None, unit: str) -> str | None:
    """« absente » : avertissement, le modèle normalise chaque voie ; « incompatible » : sans doute la mauvaise voie."""
    if unit not in UNITS:
        return "unite_absente_ou_inconnue"
    if target == "SpO2":
        return None if unit == "%" else "unite_incompatible"
    if target and target.startswith(("EEG", "EOG", "EMG", "ECG")) and unit not in {"uV", "mV", "V"}:
        return "unite_incompatible"
    return None


def inspect_edf(path: Path, mapping: dict[str, str | int], required: list[str]) -> dict:
    """Contrôle toutes les voies. `blocking` et `warnings` ne portent que sur la durée et les voies demandées."""
    names = profile(mapping)
    if not required or not set(required) <= set(TARGETS):
        raise ValueError("voies_requises_invalides")
    with path.open("rb") as stream:
        header = read_header(stream)
        channels = header.channels
        targets = assign(names, channels)
        size = len(channels)
        minima, maxima = [32768] * size, [-32769] * size
        limits, outside = [0] * size, [0] * size
        indices = [i for i, c in enumerate(channels) if c.label != "EDF Annotations"]
        if not indices:
            raise InvalidEDF("aucun_signal")
        for block in blocks(stream, header):
            for i in indices:
                c, x = channels[i], block[i]
                minima[i] = min(minima[i], int(x.min()))
                maxima[i] = max(maxima[i], int(x.max()))
                limits[i] += int(np.count_nonzero((x == c.low) | (x == c.high)))
                outside[i] += int(np.count_nonzero((x < c.low) | (x > c.high)))

    duration = header.records * header.seconds
    labels = [c.label for c in channels]
    issues = ["moins_de_30_s"] if duration < 30 else []
    missing = [target for target in names.values() if target not in targets]
    rows, blocking, warnings = [], set(issues), set()
    for i in indices:
        c = channels[i]
        target = targets[i]
        refused, noted = [], []
        if i + 1 not in names and (not c.label or labels.count(c.label) > 1):
            refused.append("libelle_absent_ou_ambigu")
        if minima[i] == maxima[i]:
            refused.append("signal_constant")
        share = (limits[i] + outside[i]) / (header.records * c.samples)
        if share > MAX_LIMIT_SHARE:
            refused.append("trop_de_valeurs_aux_bornes")
        if outside[i]:
            noted.append("hors_plage_numerique")
        if limits[i]:
            noted.append("bornes_atteintes")
        unit = unit_problem(target, c.unit)
        if unit:
            (refused if unit == "unite_incompatible" else noted).append(unit)
        if target in required:
            blocking.update(refused)
            warnings.update(noted)
        rows.append(
            dict(
                index=i + 1,
                channel=target,
                unit=c.unit if c.unit in UNITS else None,
                hz=c.samples / header.seconds,
                flags=refused + noted,
                blocked=bool(refused),
                at_limit=limits[i],
                outside=outside[i],
            )
        )
    if set(missing).intersection(required):
        issues.append("voies_requises_absentes")
        blocking.add("voies_requises_absentes")
    if any(row["flags"] for row in rows):
        issues.append("voies_a_verifier")
    return dict(
        status="review" if issues else "ok",
        issues=issues,
        blocking=sorted(blocking),
        warnings=sorted(warnings),
        duration_s=duration,
        missing=missing,
        channels=rows,
    )
