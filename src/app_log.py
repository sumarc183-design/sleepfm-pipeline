"""Journal technique local de l'application, sans donnée de patient.

Il sert à comprendre une panne a posteriori : étape, durée, version, type d'erreur et lignes de code en cause.
Il n'écrit jamais de chemin, de nom de fichier, de nom de voie, de valeur de signal ni de message d'erreur
(un message peut citer un fichier ou une voie).
Fichier tournant : `journal/sleepfm.log` du dossier des données (`prive/` dans le dépôt, voir `src/user_data.py`)
ou `SLEEPFM_JOURNAL`, 3 × 1 Mo au plus.
"""

import logging
import os
import time
import traceback
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.user_data import data_dir

ROOT = Path(__file__).resolve().parents[1]
LOG_FILE = Path(os.environ.get("SLEEPFM_JOURNAL", data_dir(ROOT) / "journal" / "sleepfm.log"))
NAME = "sleepfm.app"


def logger() -> logging.Logger:
    """Journal de l'application ; s'il ne peut pas être ouvert (droits, disque), l'application continue sans."""
    log = logging.getLogger(NAME)
    if not any(getattr(h, "sleepfm", False) for h in log.handlers):  # d'autres outils peuvent en ajouter
        log.setLevel(logging.INFO)
        log.propagate = False
        try:
            LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        except OSError:
            handler = logging.NullHandler()
        handler.sleepfm = True
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
        from src.version import PRODUCT, VERSION

        log.info("%s %s démarré", PRODUCT, VERSION)
    return log


def frames(exc: BaseException) -> str:
    """Lieux de l'erreur, du plus externe au plus interne : fichier de code (nom seul), ligne, fonction."""
    seen = traceback.extract_tb(exc.__traceback__)
    return " > ".join(f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in seen[-6:])


def failure(exc: BaseException) -> str:
    """Types de l'erreur et de sa cause, sans leurs messages."""
    names = [type(exc).__name__]
    cause = exc.__cause__ or exc.__context__
    if cause is not None:
        names.append(type(cause).__name__)
    return " < ".join(names)


@contextmanager
def step(name: str, **facts):
    """Consigne le début, la fin et la durée d'une étape ; `facts` : seulement des nombres ou des drapeaux."""
    for key, value in facts.items():
        if not isinstance(value, (bool, int, float, type(None))):
            raise TypeError(f"Fait non consignable : {key}")
    log = logger()
    detail = " ".join(f"{k}={v}" for k, v in facts.items())
    log.info("%s début %s", name, detail)
    start = time.perf_counter()
    try:
        yield
    except BaseException as exc:
        cause = exc.__cause__ or exc.__context__
        log.warning(
            "%s échec après %.1f s : %s ; %s",
            name,
            time.perf_counter() - start,
            failure(exc),
            frames(cause if cause is not None else exc),
        )
        raise
    log.info("%s fin en %.1f s", name, time.perf_counter() - start)
