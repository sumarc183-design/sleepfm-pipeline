"""Interface Windows de bout en bout sur la démo : contrôle, analyse, relecture, enregistrement, erreur et reprise.

Vraie fenêtre Tk ; seule la lecture OSF est remplacée (comme dans tests/test_centre_session.py), pour ne pas dépendre
des poids. Sauté sans affichage (Linux sans écran).
"""

import time

import pytest

from scripts import predict_centre_osf as pc
from src import centre_session as app

tk = pytest.importorskip("tkinter")


@pytest.fixture(scope="module")
def tk_root():
    """Une seule racine Tk pour le fichier : en recréer une sous Windows échoue parfois (« tcl_findLibrary »)."""
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"pas d'affichage pour Tk : {exc}")
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def desktop(tk_root, tmp_path, monkeypatch):
    from scripts import sleepfm_desktop as ui

    monkeypatch.setattr(
        pc, "run", lambda edf, mapping, accept, probe, digest, local: ([0, 2, 2, 4], 0, [], digest, "s")
    )
    monkeypatch.setattr(app, "ROOT", tmp_path)
    models = {pc.PROBE, pc.PROBE.with_suffix(".sha256"), pc.CHECKPOINT}
    is_file = type(pc.PROBE).is_file
    monkeypatch.setattr(type(pc.PROBE), "is_file", lambda self: self in models or is_file(self))
    monkeypatch.setattr(pc.torch, "set_num_threads", lambda n: None)
    window = tk.Toplevel(tk_root)
    window.withdraw()
    screen = ui.Desktop(window)
    yield screen
    screen.pool.shutdown(wait=True)
    window.destroy()


def pump(window, condition, timeout=60):
    end = time.monotonic() + timeout
    while not condition():
        window.root.update()
        assert time.monotonic() < end, "l'interface n'a pas fini à temps"
        time.sleep(0.02)
    window.root.update()


def texts(widget):
    found = []
    for child in widget.winfo_children():
        try:
            found.append(str(child.cget("text")))
        except tk.TclError:
            pass
        found += texts(child)
    return found


def test_the_demo_goes_from_check_to_a_saved_review(desktop):
    pump(desktop, lambda: desktop.status.cget("text") == "Prêt")
    desktop.demo()
    pump(desktop, lambda: desktop.review is not None and not desktop.busy)
    assert "Contrôle terminé" in texts(desktop.panel)
    desktop.run()
    pump(desktop, lambda: desktop.folder is not None and not desktop.busy)
    assert desktop.original == ["Éveil", "N2", "N2", "REM"]
    assert any("SleepFM-Recherche" in t for t in texts(desktop.panel))  # version et sonde affichées
    desktop.select(1)
    desktop.change("N3")
    assert desktop.dirty and desktop.status.cget("text") == "Non enregistré"
    desktop.save()
    assert not desktop.dirty and desktop.status.cget("text") == "CSV enregistré"
    assert any(p.suffix == ".csv" and p.name != "stades.csv" for p in desktop.folder.iterdir())


def test_an_analysis_error_is_shown_and_the_next_one_works(desktop, monkeypatch):
    pump(desktop, lambda: desktop.warming.done())
    desktop.demo()
    pump(desktop, lambda: desktop.review is not None and not desktop.busy)
    run = pc.run
    monkeypatch.setattr(pc, "run", lambda *a: (_ for _ in ()).throw(pc.ControlError("Sonde invalide")))
    desktop.run()
    pump(desktop, lambda: not desktop.busy and desktop.status.cget("text") == "Interrompu")
    assert "Sonde invalide" in texts(desktop.panel)  # message de l'application, montré tel quel
    assert all(str(b.cget("state")) == "normal" for b in desktop.buttons)
    monkeypatch.setattr(pc, "run", run)
    desktop.run()
    pump(desktop, lambda: desktop.folder is not None and not desktop.busy)
    assert desktop.original == ["Éveil", "N2", "N2", "REM"]


def test_an_unexpected_error_gives_a_generic_message(desktop, monkeypatch):
    pump(desktop, lambda: desktop.warming.done())
    desktop.demo()
    pump(desktop, lambda: desktop.review is not None and not desktop.busy)
    monkeypatch.setattr(app, "_analyze", lambda *a: (_ for _ in ()).throw(RuntimeError("C:/patients/X.edf")))
    desktop.run()
    pump(desktop, lambda: not desktop.busy and desktop.status.cget("text") == "Interrompu")
    shown = texts(desktop.panel)
    assert "Vérifiez le fichier, les modèles et les droits locaux." in shown
    assert not any("patients" in t for t in shown)  # le détail technique ne s'affiche pas


def test_a_saved_review_is_resumed_from_previous_sessions(desktop, monkeypatch):
    from scripts import sleepfm_desktop as ui

    pump(desktop, lambda: desktop.warming.done())
    desktop.demo()
    pump(desktop, lambda: desktop.review is not None and not desktop.busy)
    desktop.run()
    pump(desktop, lambda: desktop.folder is not None and not desktop.busy)
    desktop.select(2)
    desktop.change("N1")
    desktop.save()
    folder = desktop.folder
    desktop.reset()
    monkeypatch.setattr(ui.filedialog, "askdirectory", lambda **kw: str(folder))
    desktop.sessions()
    assert desktop.folder == folder and desktop.original == ["Éveil", "N2", "N2", "REM"]
    assert desktop.edited == ["Éveil", "N2", "N1", "REM"] and not desktop.dirty
    desktop.select(3)
    desktop.change("N2")
    desktop.save()
    assert app.load_session(folder)[1] == ["Éveil", "N2", "N1", "N2"]


def test_a_folder_that_is_not_a_session_is_refused(desktop, monkeypatch, tmp_path):
    from scripts import sleepfm_desktop as ui

    shown = []
    monkeypatch.setattr(ui.filedialog, "askdirectory", lambda **kw: str(tmp_path))
    monkeypatch.setattr(ui.messagebox, "showerror", lambda title, message: shown.append(message))
    desktop.sessions()
    assert shown == ["Ce dossier n'est pas une session publiée par l'application."] and desktop.folder is None
