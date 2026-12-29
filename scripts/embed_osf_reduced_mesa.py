"""Représentations OSF de 300 nuits MESA avec les voies d'une polygraphie ou l'ECG seul, les autres voies à zéro.

Même préparation que `embeddings/nsrr_mesa` (`nsrr_night` de la cohorte `mesa` avec la règle `physionet_median_v2`
de ce calcul, puis `embed_night` d'OSF), seules les voies de la variante restent. Aucun stade n'est lu (les XML ne
sont jamais ouverts). Plan : docs/plans/Plan stades sans EEG polygraphie MESA 28-12.md.

    python scripts/embed_osf_reduced_mesa.py --variant complet --limit 3   # contrôle : refait embeddings/nsrr_mesa
    python scripts/embed_osf_reduced_mesa.py --variant polygraphie         # ECG, sangles, débit
    python scripts/embed_osf_reduced_mesa.py --variant ecg                 # ECG seul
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

from scripts.embed_osf_reduced_psgaudio import VARIANTS, check_against_reference, keep_channels, unchanged  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402

NIGHTS = ROOT / "configs/mesa_staging_reduced.json"  # tirage du 28 décembre (plan), 100 de test + 200 d'adaptation
RULE = "physionet_median_v2"  # règle du calcul de `embeddings/nsrr_mesa` (manifeste, `respiratory_rule`)
CODE = (
    "scripts/embed_osf_reduced_mesa.py",
    "scripts/embed_osf_reduced_psgaudio.py",
    "scripts/embed_nsrr.py",
    "scripts/embed_osf_physionet2018.py",
    "src/data/nsrr_signals.py",
    "src/data/nsrr_channels.py",
    "src/data/osf_physionet2018.py",
    "src/models/osf_vit1d.py",
)
FILE_KEYS = ("source_sha256", "cache_sha256")


def code_sha256() -> dict[str, str]:
    return {path: file_sha256(ROOT / path) for path in CODE}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "data/nsrr/mesa/edfs")
    parser.add_argument("--reference", type=Path, default=ROOT / "embeddings/nsrr_mesa")
    parser.add_argument("--nights", type=Path, default=NIGHTS)
    parser.add_argument("--out", type=Path, help="défaut : embeddings/mesa_<variante>")
    parser.add_argument("--osf-checkpoint", type=Path, default=ROOT / "third_party/osf/osf_backbone.pth")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--limit", type=int, help="Essai sur les premières nuits")
    args = parser.parse_args()

    import torch

    from scripts.embed_nsrr import RESPIRATORY_RULES
    from scripts.embed_osf_physionet2018 import embed_night
    from src.data.nsrr_signals import nsrr_night
    from src.models.osf_vit1d import load_osf_backbone

    kept = VARIANTS[args.variant]
    out = args.out or ROOT / f"embeddings/mesa_{args.variant}"
    out.mkdir(parents=True, exist_ok=True)
    chosen = json.loads(args.nights.read_text(encoding="utf-8"))
    subjects = sorted(chosen["test"] + chosen["adaptation"])[: args.limit]
    contract = {
        "cohorte": "mesa",
        "regle": RULE,
        "nuits_sha256": file_sha256(args.nights),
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
            epochs, _ = nsrr_night(source, "mesa", RESPIRATORY_RULES[RULE])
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
