"""Télécharge les deux fichiers de modèle de l'application, sous Windows, Linux ou macOS, sans bash.

- `third_party/osf/osf_backbone.pth` : poids OSF préentraînés (Hugging Face, licence MIT), même révision et même
  empreinte que `scripts/setup_sleepfm.sh` ;
- `prive/centre_osf_v1/ridge.npz` : sonde des stades apprise sur PhysioNet 2018 (`scripts/fit_centre_osf.py`),
  jointe à la version publiée ; elle ne contient que des coefficients, aucune donnée de patient.

Chaque fichier est écrit à côté (`.part`), vérifié par SHA-256 puis renommé : une coupure ne laisse jamais un
fichier partiel. Un fichier déjà présent et conforme n'est pas retéléchargé.

    python scripts/setup_models.py
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

OSF_WEIGHTS_REVISION = "f2067f2d95b3bff43e4a690a471ba3d4457f12a7"
OSF_URL = f"https://huggingface.co/yang-ai-lab/OSF-Base/resolve/{OSF_WEIGHTS_REVISION}/osf_backbone.pth"
OSF_SHA256 = "c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857"
PROBE_URL = "https://github.com/sumarc183-design/sleepfm-pipeline/releases/download/v1.2.0/centre_osf_v1_ridge.npz"
PROBE_SHA256 = "280376d39deb61a10f510c20ed1e15b2b3e154c6def7427ce6f986e23b6d6777"

MODELS = (
    (OSF_URL, ROOT / "third_party/osf/osf_backbone.pth", OSF_SHA256),
    (PROBE_URL, ROOT / "prive/centre_osf_v1/ridge.npz", PROBE_SHA256),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(url: str, dest: Path, expected: str, opener=urllib.request.urlopen) -> bool:
    """Télécharge `url` vers `dest` si besoin ; renvoie True si un fichier a été écrit."""
    if dest.is_file() and sha256(dest) == expected:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    try:
        with opener(url, timeout=60) as response, part.open("wb") as out:
            for block in iter(lambda: response.read(1 << 20), b""):
                out.write(block)
        found = sha256(part)
        if found != expected:
            raise RuntimeError(f"{dest.name} : empreinte inattendue {found}, fichier refusé.")
        part.replace(dest)
    finally:
        part.unlink(missing_ok=True)
    return True


def main(models=MODELS, opener=urllib.request.urlopen) -> int:
    for url, dest, expected in models:
        written = fetch(url, dest, expected, opener)
        print(f"{dest.relative_to(ROOT).as_posix()} : {'téléchargé et vérifié' if written else 'déjà présent'}")
        if dest.suffix == ".npz":  # l'application exige l'empreinte de la sonde à côté d'elle
            dest.with_suffix(".sha256").write_text(expected + "\n", encoding="ascii", newline="\n")
    print("Modèles prêts : lancer `sleepfm-desktop`, puis « Essayer la démo ».")
    return 0


if __name__ == "__main__":
    sys.exit(main())
