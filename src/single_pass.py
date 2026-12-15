"""Garde-fous communs aux évaluations en un seul passage : état Git, sorties privées, marqueur."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from src.data.cache_contract import file_sha256, write_json_atomic

ROOT = Path(__file__).resolve().parents[1]
MARKER_DIR = ROOT / "results/nsrr_runs"


def uncommitted(paths) -> list[str]:
    """Fichiers modifiés ou non suivis par git parmi `paths` (tout si git est indisponible)."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--", *map(str, paths)], cwd=ROOT, capture_output=True, text=True
        )
    except OSError:
        return [str(p) for p in paths]
    if out.returncode != 0:
        return [str(p) for p in paths]
    return [entry[3:] for entry in out.stdout.split("\0") if entry.strip()]


def ignored_by_git(path: Path) -> bool:
    """Vrai si `path` est hors du dépôt ou ignoré par Git : les exports par sujet n'y sont jamais proposés."""
    resolved = path.resolve()
    if not resolved.is_relative_to(ROOT):
        return True
    relative = str(resolved.relative_to(ROOT))
    # Un fichier déjà suivi le reste, même si une règle d'ignorance lui correspond.
    tracked = subprocess.run(["git", "ls-files", "-z", "--", relative], cwd=ROOT, capture_output=True)
    if tracked.returncode != 0 or tracked.stdout:
        return False
    result = subprocess.run(["git", "check-ignore", "-q", "--no-index", relative], cwd=ROOT, capture_output=True)
    return result.returncode == 0


@contextmanager
def single_pass(marker: Path, state: dict, report: Path) -> Iterator[None]:
    """Réserve `marker` (échoue s'il existe déjà), puis y inscrit l'issue du passage et l'empreinte de `report`.

    Registre publiable (audit du 23-11, constat 7) : en cas d'échec, le type d'erreur seulement ; le message,
    qui peut nommer une nuit ou un chemin, reste dans la sortie de la commande.

    Si l'écriture finale du marqueur échoue, il reste « started » et bloque tout second passage, même avec un
    rapport complet : voir « Marqueur resté à started » dans docs/GUIDE.md, sans jamais relancer le calcul.
    """
    state = {"state": "started", **state}
    marker.parent.mkdir(parents=True, exist_ok=True)
    with marker.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle)
    try:
        yield
        report_sha256 = file_sha256(report)  # rapport absent : échec inscrit, pas un marqueur resté « started »
    except BaseException as exc:
        write_json_atomic(marker, state | {"state": "failed", "error": type(exc).__name__})
        raise
    write_json_atomic(marker, state | {"state": "completed", "report_sha256": report_sha256})
