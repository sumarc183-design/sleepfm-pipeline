import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Journal technique de l'application (src/app_log.py) : hors du dépôt pendant les tests.
os.environ.setdefault("SLEEPFM_JOURNAL", str(Path(tempfile.gettempdir()) / "sleepfm-tests" / "sleepfm.log"))

# Sur Mac, XGBoost et torch chargent chacun leur OpenMP : XGBoost plante ou se
# bloque dès que torch a calculé dans le même processus (ce que font d'autres
# tests). Ces tests tournent sur Linux (CI) ; run_baseline retire XGBoost sur Mac.
XGBOOST_UNSAFE = sys.platform == "darwin"

# Listes d'identifiants NSRR gardées hors du dépôt (accord NSRR, section 5) : présentes sur le PC du
# projet seulement. Les tests qui les lisent sont sautés ailleurs (CI) ; empreintes dans configs/NSRR_LISTES.md.
NSRR_LISTS = (
    "nsrr_mesa_subjects",
    "nsrr_mesa_rattrapage",
    "mesa_staging_split",
    "nsrr_shhs1_subjects",
    "nsrr_shhs1_sample1600",
    "nsrr_shhs1_eval800",
    "faisabilite_spo2_nights",
)
NSRR_LISTS_ABSENT = not all(
    (Path(__file__).resolve().parents[1] / "configs" / f"{name}.json").exists() for name in NSRR_LISTS
)


def pytest_configure(config):
    config.addinivalue_line("markers", "xgboost: entraîne XGBoost (sauté sur Mac, conflit OpenMP avec torch)")
    config.addinivalue_line("markers", "nsrr_lists: lit les listes NSRR privées (sauté si elles sont absentes)")


def pytest_collection_modifyitems(config, items):
    if NSRR_LISTS_ABSENT:
        skip_nsrr = pytest.mark.skip(reason="listes NSRR privées absentes (configs/NSRR_LISTES.md)")
        for item in items:
            if "nsrr_lists" in item.keywords:
                item.add_marker(skip_nsrr)
    if not XGBOOST_UNSAFE:
        return
    skip = pytest.mark.skip(reason="XGBoost sur Mac : conflit OpenMP avec torch (testé en CI Linux)")
    for item in items:
        if "xgboost" in item.keywords:
            item.add_marker(skip)
