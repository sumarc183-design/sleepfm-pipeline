"""Dossier des données de l'utilisateur : sessions, adaptations, échelle de l'oxymètre et journal.

Dans le dépôt, c'est `prive/`, ignoré par Git. Une fois installé (application Windows, ou paquet installé dans
`site-packages`), c'est un dossier de l'utilisateur hors du programme, que la désinstallation ne touche pas :
`%LOCALAPPDATA%\\SleepFM-Recherche` sous Windows, `$XDG_DATA_HOME/sleepfm-recherche` (ou `~/.local/share/…`)
ailleurs. `SLEEPFM_DONNEES` impose un autre dossier.
"""

import os
from pathlib import Path


def installed(root: Path) -> bool:
    """Vrai pour l'application Windows (Python embarqué sous `runtime/`) ou un paquet installé hors du dépôt."""
    return (root / "runtime").is_dir() or root.name in {"site-packages", "dist-packages"}


def data_dir(root: Path, system: str = os.name) -> Path:
    """Dossier des données de l'utilisateur pour un programme situé sous `root` (non créé ici)."""
    chosen = os.environ.get("SLEEPFM_DONNEES")
    if chosen:
        return Path(chosen)
    if not installed(root):
        return root / "prive"
    if system == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "SleepFM-Recherche"
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "sleepfm-recherche"
