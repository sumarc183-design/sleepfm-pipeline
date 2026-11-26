"""Réunit les parties Kaggle d'une extraction NSRR (`embeddings_nsrr_<cohorte>_part<N>.zip`).

Contrôles avant toute écriture :
- chaque zip ne contient que des fichiers à plat (`.npz`, `.json`, `.skipped`), sans chemin ;
- toutes les parties portent le même `manifest.json`, identique à celui du dossier de sortie s'il
  existe (même liste figée, mêmes poids, même règle, même code de préparation) ;
- une nuit présente dans deux sources doit y être identique octet pour octet, sinon refus ;
- `run_status.json` des parties est ignoré : relancer `embed_nsrr.py` sans EDF le recalcule.

Lecture en flux (audit B4, 20-11) : seules les empreintes SHA-256 des fichiers sont gardées en
mémoire, puis chaque fichier est copié par blocs ; une partie MESA pèse environ 2,8 Go. On peut
fusionner une partie à la fois dans le même dossier : les contrôles portent aussi sur ce qui s'y
trouve déjà.

Affiche la couverture de la liste figée (faites, rejetées, manquantes). Avec `--rattrapage-parts`,
écrit aussi `configs/nsrr_<cohorte>_rattrapage.json` : nuits des parties déjà passées ni faites ni
rejetées, à relancer avec `PART = "rattrapage"` dans le notebook (audit B5).

    python scripts/merge_embedding_parts.py --out embeddings/nsrr_mesa ~/Downloads/embeddings_nsrr_mesa_part1.zip
    python scripts/merge_embedding_parts.py --out embeddings/nsrr_mesa --rattrapage-parts 0 1 --reason "..." <zips>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEPT_SUFFIXES = (".npz", ".json", ".skipped")
IGNORED = {"run_status.json"}
PART_SIZE = 400  # nuits par partie, comme `PART_SIZE` du notebook
CHUNK = 1 << 20


def stream_sha256(handle) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: handle.read(CHUNK), b""):
        digest.update(block)
    return digest.hexdigest()


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return stream_sha256(handle)


def read_parts(zips: list[Path]) -> tuple[dict, dict[str, tuple[str, Path]]]:
    """Manifeste commun et {nom: (SHA-256, zip d'origine)} ; lève une erreur sinon. Rien n'est écrit."""
    manifest, files = None, {}
    for path in zips:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            unsafe = [n for n in names if "/" in n or "\\" in n or n.startswith(".") or ".." in n]
            if unsafe:
                raise ValueError(f"{path.name} : chemins refusés {unsafe[:3]}")
            if "manifest.json" not in names:
                raise ValueError(f"{path.name} : manifest.json absent")
            this = json.loads(archive.read("manifest.json"))
            if manifest is not None and this != manifest:
                raise ValueError(f"{path.name} : manifeste différent des autres parties")
            manifest = this
            for name in names:
                if name == "manifest.json" or name in IGNORED or ".tmp" in name:
                    continue
                if not name.endswith(KEPT_SUFFIXES):
                    raise ValueError(f"{path.name} : fichier inattendu {name}")
                with archive.open(name) as member:
                    sha = stream_sha256(member)
                if name in files and files[name][0] != sha:
                    raise ValueError(f"{name} : différent entre {files[name][1].name} et {path.name}")
                files.setdefault(name, (sha, path))
    if manifest is None:
        raise ValueError("Aucune partie")
    check_pairs(set(files))
    return manifest, files


def check_pairs(names: set[str], present: set[str] = frozenset()) -> None:
    """Chaque NPZ a sa fiche et inversement ; une nuit n'est jamais à la fois faite et rejetée."""
    every = names | present
    stems = {n.rsplit(".", 1)[0] for n in names if n.endswith(KEPT_SUFFIXES)}
    for stem in sorted(stems):
        npz, card, skipped = (f"{stem}.npz" in every), (f"{stem}.json" in every), (f"{stem}.skipped" in every)
        if npz != card:
            raise ValueError(f"{stem} : NPZ et fiche JSON pas tous deux présents")
        if npz and skipped:
            raise ValueError(f"{stem} : nuit à la fois extraite et rejetée")


def part_order(cohort: str) -> list[str]:
    """Nuits dans l'ordre des parties Kaggle : l'échantillon s'il existe (SHHS-1, plan du 24-11), sinon
    la liste figée de la cohorte (`nsrr_<cohorte>` pour NSRR, `<cohorte>` pour PSG-Audio)."""
    candidates = [f"nsrr_{cohort}_sample1600.json", f"nsrr_{cohort}_subjects.json", f"{cohort}_subjects.json"]
    path = next((ROOT / "configs" / name for name in candidates if (ROOT / "configs" / name).exists()), None)
    if path is None:
        raise FileNotFoundError(f"Aucune liste figée pour la cohorte {cohort}")
    return json.loads(path.read_text(encoding="utf-8"))["subjects"]


def coverage(cohort: str, out: Path) -> tuple[list[str], list[str], list[str]]:
    """Nuits faites (NPZ et fiche), rejetées et manquantes, dans l'ordre des parties (`part_order`)."""
    subjects = part_order(cohort)
    done = [s for s in subjects if (out / f"{s}.npz").exists() and (out / f"{s}.json").exists()]
    rejected = [s for s in subjects if (out / f"{s}.skipped").exists()]
    seen = set(done) | set(rejected)
    return done, rejected, [s for s in subjects if s not in seen]


def merge(zips: list[Path], out: Path) -> dict:
    manifest, files = read_parts(zips)
    existing = out / "manifest.json"
    if existing.exists() and json.loads(existing.read_text(encoding="utf-8")) != manifest:
        raise ValueError(f"{existing} : manifeste différent des parties (utiliser un dossier neuf)")
    present = {n: sha for n, (sha, _) in files.items() if (out / n).exists()}
    if out.exists():
        check_pairs(set(files), {p.name for p in out.iterdir() if p.name.endswith(KEPT_SUFFIXES)})
    conflicts = [n for n, sha in present.items() if file_sha256(out / n) != sha]
    if conflicts:
        raise ValueError(f"Fichiers déjà présents et différents dans {out} : {sorted(conflicts)[:5]}")
    out.mkdir(parents=True, exist_ok=True)
    if not existing.exists():
        existing.write_bytes(json.dumps(manifest).encode("utf-8"))
    by_zip: dict[Path, list[str]] = {}
    for name, (_, source) in files.items():
        if name not in present:
            by_zip.setdefault(source, []).append(name)
    for source, names in by_zip.items():
        with zipfile.ZipFile(source) as archive:
            for name in names:
                partial = out / f"{name}.part"
                with archive.open(name) as member, partial.open("wb") as handle:
                    shutil.copyfileobj(member, handle, CHUNK)
                os.replace(partial, out / name)
    done, rejected, missing = coverage(manifest["cohort"], out)
    return {
        "cohort": manifest["cohort"],
        "parts": len(zips),
        "files_written": sum(len(v) for v in by_zip.values()),
        "done": len(done),
        "rejected": len(rejected),
        "missing": missing,
        "sha256_of_parts": {p.name: file_sha256(p) for p in zips},
    }


def rattrapage(cohort: str, out: Path, parts: list[int], reason: str) -> dict:
    """Nuits des parties `parts` ni faites ni rejetées, dans l'ordre des parties (`part_order`)."""
    subjects = part_order(cohort)
    _, _, missing = coverage(cohort, out)
    scope = {s for p in parts for s in subjects[p * PART_SIZE : (p + 1) * PART_SIZE]}
    return {
        "cohort": cohort,
        "reason": reason,
        "parts": sorted(parts),
        "subjects": [s for s in missing if s in scope],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("zips", type=Path, nargs="*")
    parser.add_argument("--rattrapage-parts", type=int, nargs="+", default=None)
    parser.add_argument("--reason", default="nuits non obtenues lors des parties déjà passées")
    args = parser.parse_args()
    if args.zips:
        report = merge(sorted(args.zips), args.out)
        missing = report["missing"]
        print(
            f"{report['cohort']} : {report['parts']} partie(s), {report['done']} nuits faites, "
            f"{report['rejected']} rejetées, {len(missing)} manquantes {missing[:5]}"
        )
        print("Ensuite : relancer embed_nsrr.py sur ce dossier (sans EDF) pour recalculer run_status.json.")
    if args.rattrapage_parts is not None:
        manifest = json.loads((args.out / "manifest.json").read_text(encoding="utf-8"))
        doc = rattrapage(manifest["cohort"], args.out, args.rattrapage_parts, args.reason)
        path = ROOT / f"configs/nsrr_{doc['cohort']}_rattrapage.json"
        path.write_bytes((json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        print(f"{path.name} : {len(doc['subjects'])} nuit(s) à rattraper (parties {doc['parts']})")


if __name__ == "__main__":
    main()
