"""Téléchargement des modèles : empreinte vérifiée avant de renommer, sans réseau (ouverture simulée)."""

import hashlib
import io

import pytest

from scripts import build_windows, fit_centre_osf
from scripts import setup_models as setup


def opener_for(payload: bytes, calls: list):
    def opener(url, timeout):
        calls.append(url)
        return io.BytesIO(payload)

    return opener


def test_same_digests_as_the_application_and_the_installer():
    assert setup.OSF_SHA256 == fit_centre_osf.BACKBONE == build_windows.OSF
    assert setup.PROBE_SHA256 == build_windows.RIDGE
    assert setup.MODELS[0][1] == build_windows.ROOT / "third_party/osf/osf_backbone.pth"
    assert setup.MODELS[1][1] == fit_centre_osf.PROBE


def test_osf_revision_matches_the_bash_script():
    text = (setup.ROOT / "scripts/setup_sleepfm.sh").read_text(encoding="utf-8")
    assert f'OSF_WEIGHTS_REVISION="{setup.OSF_WEIGHTS_REVISION}"' in text
    assert f'OSF_SHA256="{setup.OSF_SHA256}"' in text


def test_download_is_verified_then_kept(tmp_path):
    payload, calls = b"poids", []
    dest = tmp_path / "m" / "ridge.npz"
    digest = hashlib.sha256(payload).hexdigest()
    assert setup.fetch("https://x/ridge.npz", dest, digest, opener_for(payload, calls))
    assert dest.read_bytes() == payload and not dest.with_name("ridge.npz.part").exists()
    assert not setup.fetch("https://x/ridge.npz", dest, digest, opener_for(payload, calls))
    assert len(calls) == 1  # déjà présent et conforme : pas de second téléchargement


def test_wrong_digest_leaves_nothing(tmp_path):
    dest = tmp_path / "osf_backbone.pth"
    with pytest.raises(RuntimeError, match="empreinte inattendue"):
        setup.fetch("https://x", dest, "0" * 64, opener_for(b"autre", []))
    assert list(tmp_path.iterdir()) == []


def test_main_writes_the_probe_digest(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup, "ROOT", tmp_path)
    payload = b"sonde"
    digest = hashlib.sha256(payload).hexdigest()
    probe = tmp_path / "prive/centre_osf_v1/ridge.npz"
    assert setup.main(((setup.PROBE_URL, probe, digest),), opener_for(payload, [])) == 0
    assert probe.with_suffix(".sha256").read_text("ascii").strip() == digest
    assert "Essayer la démo" in capsys.readouterr().out
