"""Voie SpO2 des nuits de l'étude de faisabilité (plan du 7 décembre 2026, phase A).

Télécharge les EDF de la liste figée par petits lots, garde la seule voie SpO2 à sa fréquence propre dans
`data/nsrr/<cohorte>/spo2/` (ignoré par Git), puis supprime chaque EDF. Reprise automatique. Aucun ODI ni
aucune étiquette n'est lu ici. Une nuit dont la voie est illisible est écartée avec son motif (`.skipped`) ;
un échec de téléchargement n'écarte rien et sera retenté au lancement suivant.

    python scripts/extract_spo2_nsrr.py --freeze-list           # une fois, avant tout téléchargement
    python scripts/extract_spo2_nsrr.py --cohort shhs1 --limit 2
    python scripts/extract_spo2_nsrr.py --cohort shhs1
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_nsrr_local import DATASET, EDF_PATH, download_lot, folder_index, read_token  # noqa: E402
from src.data.cache_contract import file_sha256  # noqa: E402
from src.data.nsrr_channels import find_signal  # noqa: E402
from src.data.nsrr_signals import read_edf  # noqa: E402

NIGHTS = ROOT / "configs/faisabilite_spo2_nights.json"
TRAIN_NIGHTS = 400
LOT = 8


def freeze_list(path: Path = NIGHTS) -> dict:
    """400 premières nuits extraites de l'apprentissage SHHS-1 (ordre du tirage), 679 de test, 500 MESA."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import compare_staging_mesa as mesa
    import compare_staging_shhs1 as shhs

    split = shhs.load_split(ROOT / "embeddings/nsrr_shhs1")
    data = {
        "plan": "docs/plans/Plan étude de faisabilité objet connecté apnée 07-12.md",
        "rule": "shhs1_train : 400 premières nuits extraites de nsrr_shhs1_sample1600.json, dans l'ordre du "
        "tirage ; shhs1_test : nuits extraites de nsrr_shhs1_eval800.json ; mesa_test : test de "
        "mesa_staging_split.json ; aucun label lu",
        "shhs1_train": split["train"][:TRAIN_NIGHTS],
        "shhs1_test": split["test"],
        "mesa_test": mesa.load_split()["test"],
    }
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    return data


def cohort_nights(nights: dict, cohort: str) -> list[str]:
    return [s for key, subjects in nights.items() if key.startswith(f"{cohort}_") for s in subjects]


def read_spo2(edf: Path, cohort: str) -> dict:
    index = find_signal(read_edf(edf, [])["names"], cohort, "SPO2")
    data = read_edf(edf, [index])
    return {
        "spo2": data["signals"][index].astype(np.float32),
        "rate": float(data["sample_rates"][index]),
        "unit": data["units"][index],
    }


def save_night(out: Path, subject: str, night: dict) -> None:
    partial = out / f"{subject}.part"
    with partial.open("wb") as handle:
        np.savez_compressed(handle, **night)
    os.replace(partial, out / f"{subject}.npz")


def pending(subjects: list[str], out: Path) -> list[str]:
    return [s for s in subjects if not (out / f"{s}.npz").exists() and not (out / f"{s}.skipped").exists()]


def extract_lot(cohort: str, lot: list[str], folder: Path, out: Path) -> None:
    """SpO2 des EDF présents ; chaque EDF est supprimé, que sa voie soit lisible ou non."""
    for subject in lot:
        edf = folder / f"{subject}.edf"
        if not edf.exists():
            continue
        try:
            save_night(out, subject, read_spo2(edf, cohort))
        except ValueError as exc:  # fichier conforme au MD5 de NSRR : le défaut vient de la nuit
            (out / f"{subject}.skipped").write_text(f"{exc}\n", encoding="utf-8", newline="\n")
        edf.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze-list", action="store_true")
    mode.add_argument("--cohort", choices=sorted(DATASET))
    parser.add_argument("--limit", type=int, default=None, help="nombre de nuits (essai court)")
    parser.add_argument("--workers", type=int, default=4, help="téléchargements simultanés")
    parser.add_argument("--token-file", type=Path, default=Path.home() / ".nsrr_token")
    args = parser.parse_args()
    if args.freeze_list:
        data = freeze_list()
        print({k: len(v) for k, v in data.items() if isinstance(v, list)}, file_sha256(NIGHTS))
        return
    token = read_token(args.token_file)
    subjects = cohort_nights(json.loads(NIGHTS.read_text(encoding="utf-8")), args.cohort)
    out = ROOT / "data/nsrr" / args.cohort / "spo2"
    folder = ROOT / "data/nsrr" / args.cohort / "edf_spo2"
    out.mkdir(parents=True, exist_ok=True)
    index = folder_index(DATASET[args.cohort], EDF_PATH[args.cohort], token)
    todo = pending(subjects, out)[: args.limit]
    for start in range(0, len(todo), LOT):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        lot = todo[start : start + LOT]
        download_lot(args.cohort, lot, index, folder, token, args.workers)
        extract_lot(args.cohort, lot, folder, out)
        print(f"{len(subjects) - len(pending(subjects, out))}/{len(subjects)} nuits", flush=True)
    shutil.rmtree(folder, ignore_errors=True)
    print(f"Restantes : {len(pending(subjects, out))} ; écartées : {len(list(out.glob('*.skipped')))}")


if __name__ == "__main__":
    main()
