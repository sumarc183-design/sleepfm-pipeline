"""Représentations OSF des nuits de La Haye (HMC) avec l'ECG seul, les autres voies à zéro.

Même préparation que `embeddings/hmc` (`hmc_signals`, `osf_epochs`, puis `embed_night` d'OSF), seules les voies de la
variante restent. Aucun stade n'est lu (les fichiers `*_sleepscoring` ne sont jamais ouverts).
Plan : docs/plans/Plan stades ECG seul La Haye 26-12.md.

    python scripts/embed_osf_ecg_hmc.py --variant complet --limit 3   # contrôle : refait embeddings/hmc
    python scripts/embed_osf_ecg_hmc.py --variant ecg                 # ECG seul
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

from scripts.embed_osf_reduced_psgaudio import check_against_reference, keep_channels, unchanged  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.extract_physionet2018 import ALL_CHANNELS  # noqa: E402

VARIANTS = {"complet": tuple(ALL_CHANNELS), "ecg": ("ECG",)}
CODE = (
    "scripts/embed_osf_ecg_hmc.py",
    "scripts/embed_osf_reduced_psgaudio.py",
    "scripts/prepare_hmc.py",
    "scripts/embed_osf_physionet2018.py",
    "src/data/nsrr_signals.py",
    "src/data/osf_physionet2018.py",
    "src/models/osf_vit1d.py",
)
FILE_KEYS = ("source_sha256", "cache_sha256")


def code_sha256() -> dict[str, str]:
    return {path: file_sha256(ROOT / path) for path in CODE}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "data/raw/hmc/recordings")
    parser.add_argument("--reference", type=Path, default=ROOT / "embeddings/hmc")
    parser.add_argument("--out", type=Path, help="défaut : embeddings/hmc_<variante>")
    parser.add_argument("--osf-checkpoint", type=Path, default=ROOT / "third_party/osf/osf_backbone.pth")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--limit", type=int, help="Essai sur les premières nuits")
    args = parser.parse_args()

    import torch

    from scripts.embed_osf_physionet2018 import embed_night
    from scripts.prepare_hmc import hmc_signals, osf_epochs
    from src.models.osf_vit1d import load_osf_backbone

    kept = VARIANTS[args.variant]
    out = args.out or ROOT / f"embeddings/hmc_{args.variant}"
    out.mkdir(parents=True, exist_ok=True)
    subjects = sorted(p.stem for p in args.reference.glob("SN*.npz"))[: args.limit]
    if not subjects:
        parser.error(f"Aucune nuit dans {args.reference}")
    contract = {
        "cohorte": "hmc",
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
            epochs = osf_epochs(hmc_signals(source))
            with torch.no_grad():
                X, flat = embed_night(model, keep_channels(epochs, kept), args.batch_size, "cpu")
            onsets = np.arange(len(X)) * 30.0
            cosine = None
            if args.variant == "complet":
                cosine = check_against_reference(X, onsets, args.reference / f"{subject}.npz")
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
            "cosinus_reference": cosine,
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
