"""Représentations OSF des nuits d'Athènes (PSG-Audio) avec une partie des voies seulement, les autres à zéro.

Même préparation que `embeddings/psgaudio_v2` (`nsrr_night`, puis `embed_night` d'OSF) ; seules les voies
gardées par la variante restent, les autres sont mises à zéro avant la conversion OSF, comme les voies absentes de
HMC. Aucun stade n'est lu. Plan : docs/plans/Plan stades sans EEG polygraphie Athènes 26-12.md.

    python scripts/embed_osf_reduced_psgaudio.py --variant complet --limit 1   # contrôle : refait psgaudio_v2
    python scripts/embed_osf_reduced_psgaudio.py --variant polygraphie        # ECG, sangles, débit
    python scripts/embed_osf_reduced_psgaudio.py --variant ecg                # ECG seul
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.extract_physionet2018 import ALL_CHANNELS  # noqa: E402

# Voies d'entrée gardées (ordre `ALL_CHANNELS`) ; toutes les autres sont mises à zéro.
VARIANTS = {
    "complet": tuple(ALL_CHANNELS),  # contrôle : doit redonner `embeddings/psgaudio_v2`
    "polygraphie": ("ECG", "ABD", "CHEST", "AIRFLOW"),  # enregistreur de dépistage à domicile, sans la SpO2 (non lue)
    "ecg": ("ECG",),
}
CODE = (
    "scripts/embed_osf_reduced_psgaudio.py",
    "scripts/embed_nsrr.py",
    "scripts/embed_osf_physionet2018.py",
    "src/data/nsrr_signals.py",
    "src/data/nsrr_channels.py",
    "src/data/osf_physionet2018.py",
    "src/models/osf_vit1d.py",
)
FILE_KEYS = ("source_sha256", "cache_sha256")
# Variante « complet » : similarité cosinus minimale par fenêtre avec psgaudio_v2. Pas d'égalité au bit près : refaites
# le 26 décembre avec le code d'origine, les représentations diffèrent déjà de 4e-3 au plus (cosinus 0,999998), effet
# de la version de torch et du nombre de fils.
REFERENCE_MIN_COSINE = 0.9999


def keep_channels(epochs: np.ndarray, kept: tuple[str, ...]) -> np.ndarray:
    """Copie des époques (n, 13, 7680) où seules les voies gardées restent ; les autres sont à zéro."""
    unknown = set(kept) - set(ALL_CHANNELS)
    if unknown:
        raise ValueError(f"Voies inconnues : {sorted(unknown)}")
    mask = np.array([name in kept for name in ALL_CHANNELS])
    out = np.zeros_like(epochs)
    out[:, mask] = epochs[:, mask]
    return out


def code_sha256() -> dict[str, str]:
    return {path: file_sha256(ROOT / path) for path in CODE}


def unchanged(entry: dict, files: dict[str, Path]) -> bool:
    """Nuit sautée seulement si la source et le cache ont les empreintes enregistrées (leçon de l'audit du 24-12)."""
    return all(path.exists() and entry.get(key) == file_sha256(path) for key, path in files.items())


def check_against_reference(X: np.ndarray, onsets: np.ndarray, reference: Path) -> float:
    """Variante « complet » : mêmes fenêtres et mêmes représentations que psgaudio_v2, à la tolérance près."""
    with np.load(reference) as stored:
        if stored["X_osf"].shape != X.shape or not np.array_equal(stored["onset_s"], onsets):
            raise ValueError("Fenêtres différentes de psgaudio_v2")
        reference = stored["X_osf"].astype(np.float64)
    cosine = (X * reference).sum(1) / (np.linalg.norm(X, axis=1) * np.linalg.norm(reference, axis=1))
    lowest = float(cosine.min())
    if not lowest >= REFERENCE_MIN_COSINE:
        raise ValueError(f"Représentations différentes de psgaudio_v2 (cosinus minimal {lowest:.6f})")
    return lowest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "data/raw/psg_audio")
    parser.add_argument("--reference", type=Path, default=ROOT / "embeddings/psgaudio_v2")
    parser.add_argument("--out", type=Path, help="défaut : embeddings/psgaudio_<variante>")
    parser.add_argument("--osf-checkpoint", type=Path, default=ROOT / "third_party/osf/osf_backbone.pth")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--limit", type=int, help="Essai sur les premières nuits")
    args = parser.parse_args()

    import torch

    from scripts.embed_nsrr import identity_scale
    from scripts.embed_osf_physionet2018 import embed_night
    from src.data.nsrr_signals import nsrr_night
    from src.models.osf_vit1d import load_osf_backbone

    kept = VARIANTS[args.variant]
    out = args.out or ROOT / f"embeddings/psgaudio_{args.variant}"
    out.mkdir(parents=True, exist_ok=True)
    subjects = sorted(p.stem for p in args.reference.glob("*.npz"))[: args.limit]
    if not subjects:
        parser.error(f"Aucune nuit dans {args.reference}")
    contract = {
        "cohorte": "psgaudio",
        "variante": args.variant,
        "voies_gardees": list(kept),
        "osf_sha256": file_sha256(args.osf_checkpoint),
        "code_sha256": code_sha256(),
    }
    manifest = out / "nuits.json"
    nights, refused = {}, {}
    if manifest.exists():
        stored = json.loads(manifest.read_text(encoding="utf-8"))
        if {k: stored.get(k) for k in contract} != contract:
            raise SystemExit(f"Reprise refusée : {manifest} décrit une autre variante, d'autres poids ou un autre code")
        nights, refused = stored["nuits"], dict(stored.get("refus", {}))
    model = load_osf_backbone(args.osf_checkpoint).eval()
    for k, subject in enumerate(subjects, 1):
        source, cache = args.source / f"{subject}.edf", out / f"{subject}.npz"
        files = dict(zip(FILE_KEYS, (source, cache), strict=True))
        if subject in nights and unchanged(nights[subject], files):
            continue
        began = time.perf_counter()
        try:
            epochs, _ = nsrr_night(source, "psgaudio", identity_scale)
            with torch.no_grad():
                X, flat = embed_night(model, keep_channels(epochs, kept), args.batch_size, "cpu")
            onsets = 30.0 * np.arange(len(X))
            gap = None
            if args.variant == "complet":
                gap = check_against_reference(X, onsets, args.reference / f"{subject}.npz")
        except (OSError, ValueError, KeyError) as error:
            refused[subject] = f"{type(error).__name__} : {error}"
            nights.pop(subject, None)
            write_json_atomic(manifest, contract | {"nuits": nights, "refus": refused})
            continue
        partial = cache.with_suffix(".part.npz")
        np.savez(partial, X_osf=X, epoch_idx=np.arange(len(X)), onset_s=onsets)
        partial.replace(cache)
        seconds = time.perf_counter() - began
        nights[subject] = {
            "epoques": len(X),
            "voies_plates": sorted(flat),
            "secondes": round(seconds, 1),
            "cosinus_reference": gap,
            **{key: file_sha256(path) for key, path in files.items()},
        }
        refused.pop(subject, None)
        write_json_atomic(manifest, contract | {"nuits": nights, "refus": refused})
        print(f"{k}/{len(subjects)} {len(X)} fenêtres {seconds:.0f} s", flush=True)
    print(f"{len(nights)} nuits, {len(refused)} refusées")
    if refused:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
