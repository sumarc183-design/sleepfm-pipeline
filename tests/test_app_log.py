import logging

import pytest

from src import app_log
from src.errors import InputError


@pytest.fixture
def journal(tmp_path, monkeypatch):
    """Journal neuf dans un dossier temporaire ; rend le texte écrit."""
    log = logging.getLogger(app_log.NAME)
    for handler in list(log.handlers):
        log.removeHandler(handler)
        handler.close()
    monkeypatch.setattr(app_log, "LOG_FILE", tmp_path / "journal" / "sleepfm.log")
    yield lambda: (tmp_path / "journal" / "sleepfm.log").read_text(encoding="utf-8")
    for handler in list(log.handlers):
        log.removeHandler(handler)
        handler.close()


def test_a_step_logs_version_duration_and_facts(journal):
    from src.version import VERSION

    with app_log.step("analyse", demo=True, adaptation=False):
        pass
    text = journal()
    assert VERSION in text and "analyse début demo=True adaptation=False" in text and "analyse fin en" in text


def test_a_failure_logs_the_error_type_and_code_lines_but_never_its_message(journal):
    secret = "C:/patients/DUPONT_Jean/nuit.edf"
    with pytest.raises(InputError):
        with app_log.step("contrôle"):
            try:
                open(secret, "rb")
            except OSError as exc:
                raise InputError(f"EDF illisible : {secret}") from exc
    text = journal()
    assert "contrôle échec" in text and "InputError < FileNotFoundError" in text
    assert "test_app_log.py:" in text
    assert "DUPONT" not in text and "patients" not in text and "nuit.edf" not in text


def test_only_numbers_and_flags_can_be_logged(journal):
    with pytest.raises(TypeError, match="non consignable"):
        with app_log.step("analyse", fichier="nuit.edf"):
            pass


def test_the_application_runs_without_a_journal_when_it_cannot_be_written(tmp_path, monkeypatch):
    log = logging.getLogger(app_log.NAME)
    for handler in list(log.handlers):
        log.removeHandler(handler)
    blocker = tmp_path / "fichier"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app_log, "LOG_FILE", blocker / "journal" / "sleepfm.log")  # parent impossible à créer
    with app_log.step("analyse"):
        pass
    assert isinstance(log.handlers[0], logging.NullHandler)
    log.removeHandler(log.handlers[0])


def test_the_centre_session_logs_the_demo_check_without_patient_data(journal):
    from src import centre_session as app

    review = app.check()
    assert not review.problems
    text = journal()
    assert "contrôle début demo=True profil=False" in text and "contrôle fin en" in text
