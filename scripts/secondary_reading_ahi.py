"""Seconde lecture (hors plan, 20-11) des résultats IAH déjà obtenus, à partir des nuits archivées.

Relit `results/<nom>.nights.npz` (IAH de référence, taux brut, IAH estimé par la règle figée) et écrit
`results/<nom>.secondary.json` : VPP, VPN, F1, AUPRC, compromis à plusieurs seuils, calibration (voir
`src/data/ahi_secondary.py`). Aucun modèle n'est appliqué, aucun seuil ni règle n'est réajusté ; les
résultats d'origine ne sont pas modifiés. PhysioNet 2018 : partition `test` seulement (celle du verdict).

    python scripts/secondary_reading_ahi.py respiratory_ahi_physionet2018 ucddb_ahi ucddb_ahi_v2
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.ahi_secondary import secondary_reading  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402

MODELS = ("osf", "sleepfm")


def read(name: str, results: Path) -> dict:
    path = results / f"{name}.nights.npz"
    night = dict(np.load(path, allow_pickle=False))
    keep = night["partition"] == "test" if "partition" in night else np.ones(len(night["subject"]), dtype=bool)
    reading = secondary_reading(
        night["reference_ahi"][keep],
        {m: night[f"estimated_ahi_{m}"][keep] for m in MODELS},
        {m: night[f"rate_{m}"][keep] for m in MODELS},
    )
    reading["source"] = {
        "nights_npz": path.name,
        "sha256": file_sha256(path),
        "partition": "test" if "partition" in night else "toutes",
    }
    reading["code_sha256"] = {
        p: file_sha256(ROOT / p) for p in ("src/data/ahi_secondary.py", "scripts/secondary_reading_ahi.py")
    }
    return reading


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    for name in args.names:
        reading = read(name, args.results)
        write_json_atomic(args.results / f"{name}.secondary.json", reading)
        for model, m in reading["models"].items():
            a = m["at_15"]

            def pct(v):
                return "—" if v is None else f"{100 * v:.0f} %"

            print(
                f"{name} {model} : sens {pct(a['sensitivity'])}, spéc {pct(a['specificity'])}, "
                f"VPP {pct(a['ppv'])}, VPN {pct(a['npv'])}, F1 {a['f1'] if a['f1'] is None else round(a['f1'], 2)}, "
                f"AUPRC {m['auprc_rate'] if m['auprc_rate'] is None else round(m['auprc_rate'], 2)} "
                f"(prévalence {reading['prevalence_15']:.2f})"
            )


if __name__ == "__main__":
    main()
