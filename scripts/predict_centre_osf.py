"""Stadification expérimentale locale, un EDF ou une démonstration synthétique."""

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch
from scipy.signal import resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_centre_edf import read_mapping
from scripts.fit_centre_osf import BACKBONE, PROBE, ROOT, SPLIT
from src.centre_report import STAGES, render
from src.data.cache_contract import file_sha256
from src.data.centre_edf import inspect_edf, physical_blocks, read_header
from src.data.osf_input import OSF_CHANNELS
from src.data.osf_physionet2018 import PHYSIONET_TO_OSF
from src.models.osf_vit1d import load_osf_backbone

REQUIRED = list(PHYSIONET_TO_OSF)
CHECKPOINT = ROOT / "third_party/osf/osf_backbone.pth"


class ControlError(ValueError):
    """Contrôle EDF refusé ; le message nomme les motifs, jamais le fichier."""


def prepare(path, mapping, accept_warnings=False):
    """Entrées OSF ; les avertissements du contrôle doivent être acceptés explicitement."""
    with path.open("rb") as stream:
        header = read_header(stream)
    if header.records * header.seconds > 24 * 3600 or path.stat().st_size > 1_500_000_000:
        raise ValueError("EDF trop volumineux")
    qc = inspect_edf(path, mapping, REQUIRED)
    if qc["blocking"]:
        raise ControlError("Contrôle EDF refusé : " + ", ".join(qc["blocking"]))
    if qc["warnings"] and not accept_warnings:
        reasons = ", ".join(qc["warnings"])
        raise ControlError(f"Contrôle EDF, avertissements à revoir : {reasons}. Puis ajouter --accept-warnings.")
    used = [r for r in qc["channels"] if r["channel"] in REQUIRED]
    if any(not 1 <= r["hz"] <= 1024 or not r["hz"].is_integer() for r in used):
        raise ValueError("Fréquence incompatible")
    n = int(qc["duration_s"] // 30)
    series = np.zeros((n, 12, 1920), dtype=np.float32)
    parts = {name: [] for name in REQUIRED}
    for block in physical_blocks(path, mapping, REQUIRED):
        for name, (_rate, _, values) in block.items():
            parts[name].append(values)
    for row in used:
        name, rate = row["channel"], int(row["hz"])
        signal = np.concatenate(parts.pop(name))[: n * rate * 30].reshape(n, -1)
        if not np.isfinite(signal).all() or np.any(np.ptp(signal, axis=1) == 0):
            raise ValueError("Fenêtre constante ou invalide")
        down = resample_poly(signal, 64, rate, axis=1)
        std = down.std()
        if not np.isfinite(std) or std <= 0:
            raise ValueError("Signal inutilisable")
        series[:, OSF_CHANNELS.index(name)] = np.clip((down - down.mean()) / std, -6, 6)
    return series, qc["duration_s"] - 30 * n, qc["warnings"]


def load_weights(path):
    if file_sha256(path) != path.with_suffix(".sha256").read_text("ascii").strip():
        raise ControlError("Empreinte de sonde incompatible")
    with np.load(path, allow_pickle=False) as data:
        if data["split"] != SPLIT or data["backbone"] != BACKBONE or data["version"] != 1:
            raise ControlError("Contrat de sonde incompatible")
        w = data["weights"]
        if w.shape != (769, 5) or not np.isfinite(w).all():
            raise ControlError("Sonde invalide")
        return w


@torch.inference_mode()
def encode(series, model):
    result = []
    for i in range(0, len(series), 16):
        batch = torch.from_numpy(series[i : i + 16])
        x = model(batch).cpu().numpy()
        if x.shape != (len(batch), 768) or not np.isfinite(x).all():
            raise ValueError("Sortie OSF invalide")
        result.append(x)
    return np.concatenate(result)


def predict(x, weights):
    scores = x @ weights[:-1] + weights[-1]
    if not np.isfinite(scores).all():
        raise ValueError("Scores non finis")
    return scores.argmax(axis=1)


def classify(series, model, weights):
    return predict(encode(series, model), weights)


def example(path):
    def field(value, size):
        return str(value).encode("ascii").ljust(size)

    duration = 600
    head = (
        b"0       "
        + b" " * 160
        + b"01.01.2600.00.00"
        + field(2304, 8)
        + b" " * 44
        + field(duration, 8)
        + field(1, 8)
        + field(8, 4)
    )
    head += b"".join(field(k, 16) for k in REQUIRED)
    for v, width in [
        ("", 80),
        ("uV", 8),
        (-32768, 8),
        (32767, 8),
        (-32768, 8),
        (32767, 8),
        ("", 80),
        (128, 8),
        ("", 32),
    ]:
        head += field(v, width) * 8
    rng = np.random.default_rng(42)
    noise = rng.normal(size=(duration, 8, 128))
    t = np.arange(duration * 128).reshape(duration, 1, 128) / 128
    waves = np.sin(2 * np.pi * t * np.array([1, 18, 0.2, 0.2, 0.2, 1, 8, 10])[None, :, None])
    path.write_bytes(head + (100 * waves + 20 * noise).astype("<i2").tobytes())


def mapping_sha256(mapping: dict) -> str:
    """Empreinte du profil de voies, la même dans la provenance et dans une sonde locale."""
    return hashlib.sha256(json.dumps(mapping, sort_keys=True).encode()).hexdigest()


def run(edf, mapping, accept_warnings, probe=None, digest=None, local_weights=None):
    """Seule lecture EDF -> stades, pour la commande et l'interface.

    EDF et sonde doivent rester inchangés du contrôle (`digest`) à la fin de la lecture. `local_weights(series)`
    remplace la sonde de référence par une sonde du centre, vérifiée sur les signaux lus."""
    probe = probe or PROBE
    probe_hash = file_sha256(probe)
    weights = None if local_weights else load_weights(probe)
    if file_sha256(CHECKPOINT) != BACKBONE:
        raise ControlError("Empreinte OSF incompatible")
    source_hash = file_sha256(edf)
    if digest is not None and source_hash != digest:
        raise ControlError("Le fichier a changé depuis le contrôle. Relancer le contrôle.")
    series, tail, warnings = prepare(edf, mapping, accept_warnings)
    if file_sha256(edf) != source_hash:
        raise ControlError("Le fichier a changé pendant la lecture. Relancer le contrôle.")
    if local_weights:
        weights = local_weights(series)
    stages = classify(series, load_osf_backbone(CHECKPOINT), weights)
    if file_sha256(probe) != probe_hash:
        raise ControlError("La sonde a changé pendant la lecture.")
    return stages, tail, warnings, source_hash, probe_hash


def unchanged(edf, digest):
    """Contrôle à appeler après la dernière lecture de l'EDF : même empreinte que celle écrite en provenance."""

    def check():
        try:
            same = file_sha256(edf) == digest
        except OSError as exc:
            raise ControlError("Le fichier a disparu pendant l'analyse. Relancer le contrôle.") from exc
        if not same:
            raise ControlError("Le fichier a changé pendant l'analyse. Relancer le contrôle.")

    return check


def export(
    out,
    stages,
    tail,
    demo,
    probe_hash,
    source_hash,
    warnings=(),
    local=False,
    mapping=None,
    oximetry=None,
    qc=None,
    verify=None,
):
    """Écrit le dossier complet ou rien : tout va d'abord dans `<out>.partiel`, renommé à la fin.

    `verify()` est appelé juste avant la publication (voir `unchanged`) : une erreur l'arrête et efface le partiel.
    Un dossier final contient donc toujours PDF, CSV, provenance et JSON d'une même lecture."""
    fig = render(stages, tail, demo, local, oximetry)
    if out.exists():
        raise FileExistsError(out)
    partial = out.with_name(out.name + ".partiel")
    partial.mkdir(parents=True, exist_ok=False)
    try:
        fig.savefig(partial / "rapport.pdf", metadata={"CreationDate": None})
        rows = ["debut_s,fin_s,stade,synthetique"] + [
            f"{30 * i},{30 * (i + 1)},{STAGES[s]},{int(demo)}" for i, s in enumerate(stages)
        ]
        (partial / "stades.csv").write_bytes(("\n".join(rows) + "\n").encode())
        meta = dict(
            schema=1,
            synthetic=demo,
            backbone=BACKBONE,
            probe=probe_hash,
            source_sha256=source_hash,
            accepted_warnings=list(warnings),
            split=None if local else SPLIT,
            training="centre" if local else "PhysioNet 2018",
            channels=REQUIRED,
            mapping_sha256=mapping_sha256(mapping or {}),
            excluded_seconds=tail,
            epochs=len(stages),
        )
        if oximetry is not None:
            if oximetry.get("status") in ("ok", "non_interpretable"):
                nights = oximetry.get("centre_nights")
                centre = oximetry.get("scale_centre")
                meta["oximetry_scale"] = f"centre {centre}, {nights} nuits" if nights else "SHHS-1"
                meta["oximetry_scale_sha256"] = oximetry.get("scale_sha256")
            text = json.dumps(oximetry, ensure_ascii=False, indent=2) + "\n"
            (partial / "oxymetrie.json").write_bytes(text.encode())
        if qc is not None:
            (partial / "controle.json").write_bytes((json.dumps(qc, indent=2) + "\n").encode())
        (partial / "provenance.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode())
        if verify is not None:
            verify()
        partial.rename(out)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--edf", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--mapping", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--accept-warnings", action="store_true", help="Continuer après revue des avertissements")
    args = parser.parse_args()
    if args.out.exists() or not args.out.resolve().is_relative_to((ROOT / "prive").resolve()):
        parser.error("Choisir un nouveau dossier sous prive/.")
    if args.demo and args.mapping:
        parser.error("Profil incompatible avec la démo")
    if not PROBE.is_file():
        parser.error("Sonde absente, lancer scripts/fit_centre_osf.py")
    torch.set_num_threads(3)
    try:
        mapping = read_mapping(args.mapping)
        if args.demo:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "demo.edf"
                example(path)
                stages, tail, warnings, source_hash, probe_hash = run(path, {}, False)
        else:
            stages, tail, warnings, source_hash, probe_hash = run(args.edf, mapping, args.accept_warnings)
        verify = None if args.demo else unchanged(args.edf, source_hash)
        export(args.out, stages, tail, args.demo, probe_hash, source_hash, warnings, mapping=mapping, verify=verify)
    except ControlError as error:
        parser.error(str(error))
    except (OSError, ValueError, KeyError, RuntimeError):
        parser.error("Analyse interrompue. Vérifier le profil, le contrôle EDF, les modèles et les droits locaux.")
    print(f"{len(stages)} fenêtres. Rapport de recherche local, sans usage clinique.")


if __name__ == "__main__":
    main()
