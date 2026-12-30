"""Poids du dépôt : aucun nouveau fichier suivi de plus de 5 Mo (un clone pèse déjà environ 50 Mo).

Les gros fichiers déjà publiés sont gardés, à taille constante : ils sont cités par les résultats et l'historique
les contient de toute façon. Un nouveau gros fichier (modèle, prédictions) va en pièce jointe d'une version
publiée, téléchargée et vérifiée par empreinte comme dans `scripts/setup_models.py`."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 5_000_000
KNOWN = {  # taille au 29 décembre 2026, en octets
    "results/confirmation_physionet2018.predictions.npz": 17_415_552,
    "results/results_physionet2018_500.predictions.npz": 6_902_478,
    "models/physionet2018_500/mlp.joblib": 6_321_651,
    "models/physionet2018_200/mlp.joblib": 6_321_651,
}


def tracked_sizes() -> dict[str, int]:
    names = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout.decode("utf-8")
    return {name: (ROOT / name).stat().st_size for name in names.split("\0") if name and (ROOT / name).is_file()}


def test_no_new_large_file_is_tracked():
    sizes = tracked_sizes()
    too_large = {name: size for name, size in sizes.items() if size > LIMIT and size > KNOWN.get(name, 0)}
    assert not too_large, f"Fichiers suivis de plus de {LIMIT // 1_000_000} Mo : {too_large}"


def test_known_large_files_are_still_tracked():
    sizes = tracked_sizes()
    assert {name for name in KNOWN if sizes.get(name) == KNOWN[name]} == set(KNOWN)
