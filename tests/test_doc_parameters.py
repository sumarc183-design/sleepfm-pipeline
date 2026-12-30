"""Les seuils de l'application écrits dans les guides sont ceux du code.

Chaque phrase attendue est construite à partir de la constante : changer un seuil sans mettre à jour
le guide fait échouer le test.
"""

from pathlib import Path

import pytest

from src import centre_session as cs
from src.data.centre_edf import MAX_LIMIT_SHARE
from src.oximeter_calibration import MIN_NIGHTS, RECOMMENDED_NIGHTS
from src.oximeter_estimate import MIN_EVALUABLE_SHARE, MIN_VALID_HOURS

DOCS = Path(__file__).resolve().parents[1] / "docs"


def fr(value: float) -> str:
    """Nombre à la française : virgule décimale, espace fine des milliers comme dans les guides."""
    text = f"{value:,.1f}".rstrip("0").rstrip(".") if value != int(value) else f"{int(value):,}"
    return text.replace(",", " ").replace(".", ",")


def percent(share: float) -> str:
    return f"{fr(round(share * 100, 1))} %"


EXPECTED = [
    (
        "FICHE_TECHNIQUE.md",
        f"{fr(cs.MAX_FILE_BYTES / 1e9)} Go au plus, de {cs.MIN_DURATION_S} s à {cs.MAX_DURATION_S // 3600} h "
        f"d'enregistrement, voies de {cs.MIN_RATE_HZ} à {fr(cs.MAX_RATE_HZ)} Hz.",
    ),
    ("FICHE_TECHNIQUE.md", f"au moins {fr(MIN_VALID_HOURS)} h où une désaturation"),
    ("FICHE_TECHNIQUE.md", f"au moins {MIN_NIGHTS} nuits notées du centre, {RECOMMENDED_NIGHTS} recommandées"),
    ("FICHE_TECHNIQUE.md", f"(plus de {percent(MAX_LIMIT_SHARE)} des"),
    (
        "PREDICTION_EDF.md",
        f"Limites techniques choisies pour le prototype : {cs.MAX_DURATION_S // 3600} heures, "
        f"{fr(cs.MAX_FILE_BYTES / 1e9)} Go et fréquences entières de {cs.MIN_RATE_HZ} à {fr(cs.MAX_RATE_HZ)} Hz.",
    ),
    ("ERREURS.md", f"Le fichier dépasse la limite de {fr(cs.MAX_FILE_BYTES / 1e9)} Go."),
    (
        "ERREURS.md",
        f"Durée attendue entre {cs.MIN_DURATION_S} secondes et {cs.MAX_DURATION_S // 3600} heures.",
    ),
    ("PREDICTION_EDF.md", f"Avec moins de {fr(MIN_VALID_HOURS)} h évaluables"),
    ("PREDICTION_EDF.md", f"moins de {percent(MIN_EVALUABLE_SHARE)} de la SpO2 valide"),
    ("REGLEMENTAIRE.md", f"sous {fr(MIN_VALID_HOURS)} h évaluables ou sous {percent(MIN_EVALUABLE_SHARE)}"),
    ("ERREURS.md", f"moins de {fr(MIN_VALID_HOURS)} h où une désaturation"),
    ("PREDICTION_EDF.md", f"au moins {MIN_NIGHTS} nuits interprétables, et {MIN_NIGHTS} patients distincts"),
    ("PREDICTION_EDF.md", f"en dessous de {RECOMMENDED_NIGHTS}\n  nuits"),
    ("IMPORT_EDF.md", f"plus de {percent(MAX_LIMIT_SHARE)} du signal aux bornes"),
    ("IMPORT_EDF.md", f"Le seuil de {percent(MAX_LIMIT_SHARE)} est un choix technique"),
]


@pytest.mark.parametrize(("doc", "phrase"), EXPECTED, ids=[f"{d}:{p[:30]}" for d, p in EXPECTED])
def test_guide_states_the_code_threshold(doc, phrase):
    assert phrase in (DOCS / doc).read_text(encoding="utf-8")


def test_user_messages_use_the_same_limits():
    source = Path(cs.__file__).read_text(encoding="utf-8")
    assert f"limite de {fr(cs.MAX_FILE_BYTES / 1e9)} Go" in source
    assert f"entre {cs.MIN_DURATION_S} secondes et {cs.MAX_DURATION_S // 3600} heures" in source
