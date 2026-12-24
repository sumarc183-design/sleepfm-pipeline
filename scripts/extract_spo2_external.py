"""Voie SpO2 des nuits d'Athènes (PSG-Audio) et de Dublin (UCDDB), pour l'ODI appris (plan du 24 décembre 2026).

Lit la seule voie SpO2 de chaque EDF brut, à sa fréquence propre, et l'écrit dans `data/external_spo2/<cohorte>/`
(ignoré par Git). Aucun ODI ni aucune annotation n'est lu ici. Une nuit dont la voie est illisible est écartée
avec son motif (`.skipped`). Reprise automatique.

    python scripts/extract_spo2_external.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.extract_spo2_nsrr import read_spo2, save_night  # noqa: E402

SOURCES = {"psgaudio": (ROOT / "data/raw/psg_audio", "*.edf"), "ucddb": (ROOT / "data/raw/ucddb", "*.rec")}
OUT = ROOT / "data/external_spo2"


def main() -> None:
    for cohort, (folder, pattern) in SOURCES.items():
        out = OUT / cohort
        out.mkdir(parents=True, exist_ok=True)
        done = skipped = 0
        for edf in sorted(folder.glob(pattern)):
            subject = edf.stem
            if (out / f"{subject}.npz").exists() or (out / f"{subject}.skipped").exists():
                done += 1
                continue
            try:
                save_night(out, subject, read_spo2(edf, cohort))
                done += 1
            except ValueError as exc:
                (out / f"{subject}.skipped").write_text(f"{exc}\n", encoding="utf-8", newline="\n")
                skipped += 1
        print(f"{cohort} : {done} nuits extraites, {skipped} écartées")


if __name__ == "__main__":
    main()
