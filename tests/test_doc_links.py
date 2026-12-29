"""Chaque lien relatif d'un fichier Markdown suivi mène à un fichier existant.

Exception : trois liens de plans figés, que l'on ne corrige pas pour garder le texte gelé
(le plan UCDDB est même consigné par son empreinte dans `results/ucddb_ahi_v2.json`).
Leurs cibles sont données dans `docs/plans/README.md`.
"""

import re
import subprocess
import urllib.parse
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

FROZEN_PLAN_LINKS = {
    ("docs/plans/Plan contrôle externe IAH UCDDB PSG-Audio 13-11.md", "Compte rendu contrôle externe UCDDB 13-11.md"),
    ("docs/plans/Plan robustesse SleepFM canaux PhysioNet 16-11.md", "Compte rendu contrôle externe UCDDB 13-11.md"),
    (
        "docs/plans/Plan examen hypopnées médecin 17-11.md",
        "../sleepfm-pipeline/docs/resultats/respiratoire_erreurs_2026-11-12.md",
    ),
}
LINK = re.compile(r"\]\(<?([^)>]+?)>?\)")


def tracked_markdown() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=off", "ls-files", "*.md"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("dépôt Git indisponible")
    return [line for line in out.splitlines() if (ROOT / line).is_file()]


def broken_links() -> set[tuple[str, str]]:
    broken = set()
    for name in tracked_markdown():
        path = ROOT / name
        text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for match in LINK.finditer(text):
            target = match.group(1).strip()
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            target = urllib.parse.unquote(target.split("#")[0])
            if target and not (path.parent / target).exists():
                broken.add((name, target))
    return broken


def test_every_relative_link_resolves():
    broken = broken_links()
    assert broken <= FROZEN_PLAN_LINKS, sorted(broken - FROZEN_PLAN_LINKS)


def test_frozen_plan_exceptions_are_still_needed():
    """Une exception devenue inutile (lien réparé, plan déplacé) doit être retirée."""
    assert FROZEN_PLAN_LINKS <= broken_links()
