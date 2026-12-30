"""Manifeste d'une version publiée (`results/MANIFEST_v<version>.json`) : empreintes de tout ce qui la fonde.

Même contenu que les manifestes écrits à la main jusqu'à la 1.2.0 : poids, environnement, documents, listes de
nuits, résultats publiés (`results/*.json`, `results/strict/*.json`), marqueurs des passages uniques
(`results/nsrr_runs/*.json`). Les champs descriptifs (code amont, données externes, outils, exposition au
préentraînement) sont repris du manifeste précédent.

    python scripts/build_manifest.py --version 2.0.0 --date 2027-01-15 --milestone "…"   # écrit le manifeste
    python scripts/build_manifest.py --check results/MANIFEST_v2.0.0.json               # le revérifie
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

WEIGHTS = {
    "sleepfm best.pt": "third_party/sleepfm/sleepfm/checkpoint/best.pt",
    "osf_backbone.pth": "third_party/osf/osf_backbone.pth",
    "papagei_s.pt": "models/papagei/papagei_s.pt",
    "centre_osf_v1 ridge.npz": "prive/centre_osf_v1/ridge.npz",
}
CARRIED = ("upstream", "external_data", "pretraining_exposure", "not_included", "seed", "bootstrap", "tools")
HASHED = ("documents_sha256", "lists_sha256", "results_sha256", "single_pass_markers_sha256")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def select_results(tracked: list[str], own: str) -> tuple[list[str], list[str]]:
    """Résultats publiés (copies `results/strict/` comprises) et marqueurs, parmi les fichiers suivis ; le manifeste
    lui-même exclu."""
    results = sorted(p for p in tracked if re.fullmatch(r"results/(strict/)?[^/]+\.json", p) and p != own)
    markers = sorted(p for p in tracked if re.fullmatch(r"results/nsrr_runs/[^/]+\.json", p))
    return results, markers


def select_documents(tracked: list[str], previous: dict) -> list[str]:
    notes = [p for p in tracked if re.fullmatch(r"docs/(NOTE_[^/]+|SUMMARY_[^/]+|RESULTATS)\.md", p)]
    return sorted(set(notes) | set(previous.get("documents_sha256", {})))


def registered_lists() -> list[str]:
    """Listes citées dans `configs/NSRR_LISTES.md` (privées ou non)."""
    text = (ROOT / "configs/NSRR_LISTES.md").read_text(encoding="utf-8")
    return sorted(set(re.findall(r"`(configs/[^`]+\.json)`", text)))


def latest_manifest() -> Path:
    def key(path: Path):
        return tuple(int(n) for n in path.stem.removeprefix("MANIFEST_v").split("."))

    return max((ROOT / "results").glob("MANIFEST_v*.json"), key=key)


def build(version: str, date: str, milestone: str, previous: dict) -> dict:
    own = f"results/MANIFEST_v{version}.json"
    if git("status", "--porcelain", "--", "results", "docs", "configs", "scripts", "src").strip():
        raise SystemExit(
            "Fichiers modifiés ou non suivis dans results, docs, configs, scripts ou src : commiter d'abord."
        )
    tracked = git("ls-files").splitlines()
    results, markers = select_results(tracked, own)
    lists = sorted(set(previous.get("lists_sha256", {})) | set(registered_lists()))
    missing = [p for p in [*WEIGHTS.values(), *lists] if not (ROOT / p).is_file()]
    if missing:
        raise SystemExit(f"Fichiers absents : {', '.join(missing)}")
    manifest = {
        "version": version,
        "date": date,
        "milestone": milestone,
        "source_commit_before_release": git("rev-parse", "HEAD").strip(),
        "weights_sha256": {name: sha256(ROOT / path) for name, path in WEIGHTS.items()},
        "environment": {
            "python": platform.python_version(),
            "os": platform.platform(),
            "requirements-lock-windows.txt": sha256(ROOT / "requirements-lock-windows.txt"),
        },
        "documents_sha256": {p: sha256(ROOT / p) for p in select_documents(tracked, previous)},
        "lists_sha256": {p: sha256(ROOT / p) for p in lists},
        "lists_private": [p for p in lists if p not in tracked],
        "results_sha256": {p: sha256(ROOT / p) for p in results},
        "single_pass_markers_sha256": {p: sha256(ROOT / p) for p in markers},
    }
    for field in CARRIED:
        if field in previous:
            manifest[field] = previous[field]
    if "tools" in manifest and "requirements-yasa.txt" in manifest["tools"]:
        manifest["tools"] = manifest["tools"] | {"requirements-yasa.txt": sha256(ROOT / "requirements-yasa.txt")}
    return manifest


def check(manifest: dict) -> list[str]:
    """Écarts entre le manifeste et les fichiers présents (empreinte différente ou fichier absent)."""
    gaps = []
    for field in HASHED:
        for path, expected in manifest.get(field, {}).items():
            found = sha256(ROOT / path) if (ROOT / path).is_file() else "absent"
            if found != expected:
                gaps.append(f"{path} : {found}")
    for name, expected in manifest.get("weights_sha256", {}).items():
        path = ROOT / WEIGHTS.get(name, name)
        if not path.is_file() or sha256(path) != expected:
            gaps.append(f"poids {name} : absent ou différent")
    return gaps


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version")
    parser.add_argument("--date")
    parser.add_argument("--milestone")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    if args.check:
        gaps = check(json.loads(args.check.read_text(encoding="utf-8")))
        print("\n".join(gaps) or "Manifeste conforme aux fichiers présents.")
        return 1 if gaps else 0
    if not (args.version and args.date and args.milestone):
        parser.error("--version, --date et --milestone sont requis pour écrire un manifeste")
    out = ROOT / f"results/MANIFEST_v{args.version}.json"
    if out.exists():
        raise SystemExit(f"{out.name} existe déjà : un manifeste publié ne se réécrit pas.")
    previous = json.loads(latest_manifest().read_text(encoding="utf-8"))
    manifest = build(args.version, args.date, args.milestone, previous)
    out.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode())
    print(
        f"{out.relative_to(ROOT).as_posix()} : {len(manifest['results_sha256'])} résultats, "
        f"{len(manifest['single_pass_markers_sha256'])} marqueurs, {len(manifest['lists_sha256'])} listes."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
