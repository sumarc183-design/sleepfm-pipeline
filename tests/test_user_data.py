"""Dossier des données de l'utilisateur : `prive/` dans le dépôt, hors du programme une fois installé."""

from src.user_data import data_dir, installed


def test_the_repository_keeps_its_data_under_prive(tmp_path, monkeypatch):
    monkeypatch.delenv("SLEEPFM_DONNEES", raising=False)
    assert not installed(tmp_path) and data_dir(tmp_path) == tmp_path / "prive"


def test_the_windows_application_writes_outside_its_program_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("SLEEPFM_DONNEES", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    app = tmp_path / "Programs" / "SleepFM-Recherche" / "app"
    (app / "runtime").mkdir(parents=True)
    assert data_dir(app, "nt") == tmp_path / "local" / "SleepFM-Recherche"
    assert not data_dir(app, "nt").is_relative_to(app)


def test_an_installed_package_writes_to_the_user_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("SLEEPFM_DONNEES", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    assert data_dir(tmp_path / "site-packages", "posix") == tmp_path / "share" / "sleepfm-recherche"


def test_an_explicit_folder_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("SLEEPFM_DONNEES", str(tmp_path / "ailleurs"))
    assert data_dir(tmp_path) == tmp_path / "ailleurs"
