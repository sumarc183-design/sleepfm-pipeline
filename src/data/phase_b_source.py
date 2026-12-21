"""Format neutre d'une source de la phase B : SpO2 d'un capteur porté et de la polysomnographie (plan du 11-12).

À la réception, seule la conversion vers ce format s'écrit ; les calculs ne changent pas. Un dossier contient :
- `source.json` : `nom` (minuscules, chiffres, tirets), `identifiant_stable` (un même patient garde-t-il le même
  identifiant ?), `emplacements` mesurés, parmi bras, doigt et poignet ;
- `patients.csv` : une ligne par patient, sa première nuit. Colonnes `patient` (lettres, chiffres, `_` et `-` ;
  unique sans tenir compte de la casse), une ou plusieurs cotations de l'IAH par un humain (`iah_3`, `iah_3_eveil`,
  `iah_4`), et si possible `groupe` (`patient` ou `temoin`), `peau` (Fitzpatrick `I` à `VI`, ou Monk `monk-1` à
  `monk-10`), `cause_<emplacement>` (code de `CAUSES`). Aucun texte libre : les commentaires restent en privé ;
- `<patient>.npz` : `psg` et `<emplacement>`, SpO2 en %, une valeur par seconde, NaN quand rien n'est mesuré ou
  que le capteur a rejeté la mesure. Une valeur donnée toutes les 5 s occupe donc une seconde sur cinq.
Un emplacement absent du fichier d'un patient doit avoir une cause : aucune nuit ne disparaît sans raison.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

import numpy as np

from src.data.cache_contract import file_sha256
from src.data.oximetry import SPO2_RANGE
from src.data.sensor_error import MAX_HOLD_S, hold_values

PLACEMENTS = ("bras", "doigt", "poignet")  # ordre de priorité de la lecture principale
REFERENCES = ("iah_3", "iah_3_eveil", "iah_4")  # première disponible dans cet ordre, pour toute la source
CAUSES = ("signal", "batterie", "oubli", "refus", "autre")  # nuit perdue : signal, batterie, montre oubliée...
GROUPS = ("patient", "temoin")
SKINS = ("I", "II", "III", "IV", "V", "VI", *(f"monk-{k}" for k in range(1, 11)))
PATIENT_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


def _code(value: str | None, allowed: tuple[str, ...], what: str) -> str | None:
    """Code connu ou rien : un texte libre ne doit jamais ressortir dans un résultat."""
    value = (value or "").strip()
    if value and value not in allowed:
        raise ValueError(f"patients.csv : {what} hors des codes prévus {allowed}")
    return value or None


def in_range(signal) -> np.ndarray:
    """Plage de la phase A : hors de 50 à 100 %, la mesure est absente."""
    signal = np.asarray(signal, float)
    return np.where((signal >= SPO2_RANGE[0]) & (signal <= SPO2_RANGE[1]), signal, np.nan)


def measure_interval(signal) -> float | None:
    """Intervalle médian entre deux mesures, en secondes."""
    measured = np.flatnonzero(np.isfinite(signal))
    return float(np.median(np.diff(measured))) if len(measured) > 1 else None


def prepare_sensor(signal, sparse: bool) -> tuple[np.ndarray, float]:
    """(signal préparé, secondes valides). Capteur lent (`sparse`) : instants mesurés seuls, sans maintien."""
    signal = in_range(signal)
    if sparse:
        return signal, float(np.isfinite(signal).sum() * (measure_interval(signal) or 0))
    held = hold_values(signal)
    return held, float(np.isfinite(held).sum())


def _number(text: str | None, what: str) -> float:
    if text is None or not text.strip():
        return float("nan")
    value = float(text.replace(",", "."))
    if not np.isfinite(value) or value < 0:
        raise ValueError(f"{what} invalide")
    return value


def load_source(folder: Path) -> dict:
    """Description, patients et emplacements, contrôlés ; aucun signal n'est interprété."""
    meta = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-z0-9-]+", meta["nom"]) or not isinstance(meta["identifiant_stable"], bool):
        raise ValueError("source.json : nom ou identifiant_stable invalide")
    placements = [p for p in PLACEMENTS if p in meta["emplacements"]]
    if not placements or len(placements) != len(meta["emplacements"]):
        raise ValueError(f"Emplacements attendus parmi {PLACEMENTS}")
    with (folder / "patients.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    patients = [(row.get("patient") or "").strip() for row in rows]
    if not rows or not all(PATIENT_ID.fullmatch(p) for p in patients):
        raise ValueError("patients.csv : identifiant absent ou hors de [A-Za-z0-9_-]")
    if len({p.casefold() for p in patients}) != len(patients):  # Windows : P001 et p001 sont le même fichier
        raise ValueError("patients.csv : identifiant en double (une nuit par patient, la première)")
    # Une seule cotation pour toute la source : mélanger deux règles changerait le sens de « IAH ≥ 15 ».
    available = [r for r in REFERENCES if any((row.get(r) or "").strip() for row in rows)]
    if not available:
        raise ValueError(f"Aucune cotation humaine de l'IAH parmi {REFERENCES}")
    table = {}
    for patient, row in zip(patients, rows, strict=True):
        table[patient] = {
            "ahi": _number(row.get(available[0]), "IAH"),
            "group": _code(row.get("groupe"), GROUPS, "groupe"),
            "skin": _code(row.get("peau"), SKINS, "peau"),
            "cause": {p: _code(row.get(f"cause_{p}"), CAUSES, f"cause_{p}") for p in placements},
        }
    return {
        "name": meta["nom"],
        "stable_ids": meta["identifiant_stable"],
        "placements": placements,
        "reference": available[0],
        "patients": table,
    }


def load_signals(folder: Path, patient: str, placements: list[str]) -> dict[str, np.ndarray]:
    """SpO2 de la polysomnographie et des emplacements présents, même durée ; {} si le fichier manque."""
    if not PATIENT_ID.fullmatch(patient):
        raise ValueError("identifiant de patient invalide")
    path = folder / f"{patient}.npz"
    if not path.exists():
        return {}
    if path.is_symlink() or path.resolve().parent != folder.resolve():
        raise ValueError(f"{patient}.npz : fichier hors de la source")
    with np.load(path) as stored:
        signals = {name: np.asarray(stored[name], float) for name in ("psg", *placements) if name in stored.files}
    if "psg" not in signals:
        raise ValueError("SpO2 de la polysomnographie absente")
    if len({s.shape for s in signals.values()}) != 1 or signals["psg"].ndim != 1:
        raise ValueError("Signaux de durées différentes")
    for name, signal in signals.items():
        measured = signal[np.isfinite(signal)]
        if measured.size and measured.max() <= 1.5:
            raise ValueError(f"{name} : SpO2 en % attendue, reçue en proportion")
    return signals


def sparse_placements(folder: Path, source: dict) -> list[str]:
    """Emplacements qui donnent moins d'une valeur toutes les 10 s : ODI non calculable, question 1 seulement."""
    intervals = {p: [] for p in source["placements"]}
    for patient in source["patients"]:
        for name, signal in load_signals(folder, patient, source["placements"]).items():
            interval = measure_interval(in_range(signal)) if name != "psg" else None
            if interval is not None:
                intervals[name].append(interval)
    return [p for p, values in intervals.items() if values and np.median(values) > MAX_HOLD_S]


def data_sha256(folder: Path, patients) -> str:
    """Empreinte de toute la source : noms et contenus, dans l'ordre des noms.

    Refuse deux nuits au contenu identique sous deux identifiants : la même nuit compterait deux fois.
    """
    files = ["source.json", "patients.csv", *sorted(f"{p}.npz" for p in patients if (folder / f"{p}.npz").exists())]
    digests = {n: file_sha256(folder / n) for n in files}
    seen: dict[str, str] = {}
    for name in files[2:]:
        if (first := seen.setdefault(digests[name], name)) != name:
            raise ValueError(f"{name} et {first} : même contenu (une nuit par patient)")
    return hashlib.sha256("\n".join(f"{n} {digests[n]}" for n in files).encode("utf-8")).hexdigest()
