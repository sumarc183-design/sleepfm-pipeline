"""Prédictions des neuf modèles de SLEEPYLAND sur des EDF neutres, avec l'image Docker des auteurs, hors ligne.

Trois réseaux (U-Sleep, DeepResNet, SleepTransformer), chacun en trois versions : EEG + EOG, EEG seule, EOG
seule. Les commandes sont celles de `src/predict.py` des auteurs (prédiction d'un EDF), avec les voies nommées
explicitement. Leur ensemble complet est la moyenne simple des neuf sorties.

    python scripts/run_sleepyland.py --data data/outils/physionet2018 --workers 3
"""

import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

IMAGE = "bspsupsi/sleepyland@sha256:2c2b523d1237f8ec3640535ee5a031c1c4edcb9b8b954a739745868f0a801217"
ENVIRONMENT = "/opt/conda/envs/u-sleepyland-tfcuda/bin"
NETWORKS = {  # réseau : (dossier des poids, option propre au réseau)
    "usleep": ("u-sleep-nsrr-2024", "--one_shot"),
    "deepresnet": ("deepresnet-nsrr-2024", ""),
    "transformer": ("sleeptransformer-nsrr-2024", "--is_logits"),
}
INPUTS = {"": ("EEG", "EOG"), "_eeg": ("EEG",), "_eog": ("EOG",)}  # suffixe des poids : types de voies en entrée
MODELS = [network + suffix for network in NETWORKS for suffix in INPUTS]


def channel_arguments(channels: list[str], kinds: tuple[str, ...]) -> list[str]:
    """Voies d'un modèle, avec leur type : EOG pour E1 et E2, EEG sinon. L'EMG n'est pas une entrée."""
    types = {name: "EOG" if name.startswith("E") else "EEG" for name in channels if name != "Chin"}
    if set(types.values()) != {"EEG", "EOG"}:
        raise ValueError("Au moins une EEG et une EOG attendues")
    return [f"{name}=={kind}" for name, kind in types.items() if kind in kinds]


def container_script(subject: str, channels: list[str]) -> str:
    lines = ["set -e", "cd /app/uSLEEPYLAND", "export PYTHONPATH=/app/uSLEEPYLAND", f"export PATH={ENVIRONMENT}:$PATH"]
    for network, (project, option) in NETWORKS.items():
        for suffix, kinds in INPUTS.items():
            name = network + suffix
            lines.append(
                f"python ./utime/bin/ut.py predict_one --num_gpus 0 -f /in/{subject}.edf --seed 123"
                f" --channels {' '.join(channel_arguments(channels, kinds))} --auto_channel_grouping {' '.join(kinds)}"
                f" --project_dir ./{project}{suffix} --strip_func trim_psg_trailing --majority --no_argmax"
                f" --out_dir /tmp/{name} --overwrite {option} > /tmp/{name}.txt 2>&1"
                f" || {{ tail -20 /tmp/{name}.txt; exit 1; }}"
            )
            lines.append(f"cp /tmp/{name}/majority/{subject}_PRED.npy /out/{subject}.{name}.npy")
    return "\n".join(lines)


def check_probabilities(p: np.ndarray, n_epochs: int) -> np.ndarray:
    if p.shape != (n_epochs, 5) or not np.isfinite(p).all():
        raise ValueError(f"Sortie {p.shape} au lieu de {(n_epochs, 5)}, ou non finie")
    if np.abs(p.sum(axis=1) - 1).max() > 1e-3:
        raise ValueError("Probabilités dont la somme n'est pas 1")
    return p.astype(np.float32)


def run_night(data: Path, subject: str, night: dict) -> str | None:
    """Une nuit, neuf modèles ; renvoie le motif en cas d'échec."""
    out = data / "sleepyland"
    target = out / f"{subject}.npz"
    if target.exists():
        return None
    start = time.time()
    mounts = [f"{(data / 'edf').resolve()}:/in:ro", f"{out.resolve()}:/out"]
    command = ["docker", "run", "--rm", "--network", "none", "-v", mounts[0], "-v", mounts[1]]
    command += ["--entrypoint", "bash", IMAGE, "-c", container_script(subject, night["voies"])]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    parts = {name: out / f"{subject}.{name}.npy" for name in MODELS}
    if result.returncode != 0:
        return (result.stdout + result.stderr)[-800:]
    try:
        probabilities = {name: check_probabilities(np.load(path), night["epoques"]) for name, path in parts.items()}
    except (OSError, ValueError) as error:
        return str(error)
    partial = out / f"{subject}.part.npz"
    np.savez(partial, **probabilities, seconds=time.time() - start)
    partial.replace(target)
    for path in parts.values():
        path.unlink()
    return None


def docker_blocker() -> str | None:
    """Docker absent ou arrêté (par exemple après un redémarrage) : refus avant la première nuit, pas 494 échecs."""
    try:
        result = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return "Docker introuvable ou sans réponse : lancer Docker Desktop, puis relancer."
    if result.returncode != 0:
        return "Docker arrêté ou image SLEEPYLAND absente : lancer Docker Desktop, vérifier l'image, puis relancer."
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="Sortie de export_tool_signals.py")
    parser.add_argument("--workers", type=int, default=1, help="Nuits traitées en même temps")
    args = parser.parse_args()
    if blocker := docker_blocker():
        raise SystemExit(blocker)
    nights = json.loads((args.data / "nuits.json").read_text(encoding="utf-8"))["nuits"]
    (args.data / "sleepyland").mkdir(exist_ok=True)
    failures = {}
    with ThreadPoolExecutor(args.workers) as pool:
        results = pool.map(lambda item: (item[0], run_night(args.data, *item)), nights.items())
        for i, (subject, error) in enumerate(results, 1):
            print(f"{i}/{len(nights)} {subject} {'échec' if error else 'ok'}", flush=True)
            if error:
                failures[subject] = error
    for subject, error in failures.items():
        print(f"--- {subject}\n{error}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
