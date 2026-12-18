"""Essais du plan de réglage avant le gel (18-12) : PhysioNet (400 nuits d'apprentissage) et DCSM (100 nuits).

Chaque essai change la sonde BiGRU à l'identique pour OSF et pour le témoin SLEEPYLAND réappris ; E1 ajoute la
combinaison des deux entrées. Cinq plis par patient, 50 nuits d'adaptation tirées dans les autres plis. Ni PSG-Audio
ni HMC ne sont lus. Le choix suit la règle du plan, calculée ici et publiée avec tous les essais.

    python scripts/tune_tools_before_freeze.py --seeds 1
    python scripts/tune_tools_before_freeze.py --seeds 1 2 3 --trials E0 E1 --out results/tuning_tools_3seeds.json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import compare_tools_psgaudio as ct  # noqa: E402
from scripts.compare_osf_sleepfm import SEED, scores  # noqa: E402
from scripts.staging_learning_curve_mesa import draw_nights  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.linear_probe import predict_labels, subject_folds  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

PLAN = ROOT / "docs/plans/Plan réglage avant gel outils existants 18-12.md"
OUT = ROOT / "results/tuning_tools_before_freeze.json"
SIZE, N_FOLDS = 50, 5
TRIALS = {  # réglages de la sonde BiGRU ; E1 garde ceux de E0 et ajoute la combinaison
    "E0": {},
    "E1": {},
    "E2": {"hidden_dim": 64, "dropout": 0.5},
    "E3": {"epochs": 50},
}
COMBINED = "combinaison"
MIN_GAIN, MAX_LOSS = 0.01, 0.005
STAGES = {"W": 0, "Wake": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4, "REM": 4}


def dcsm_labels(path: Path, onsets: np.ndarray) -> np.ndarray:
    """Stade au milieu de chaque fenêtre de 30 s, d'après `hypnogram.ids` (début, durée, stade) ; -1 si absent."""
    rows = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    starts = np.array([float(r[0]) for r in rows])
    ends = starts + np.array([float(r[1]) for r in rows])
    codes = np.array([STAGES.get(r[2].strip(), -1) for r in rows], dtype=np.int8)
    middle = np.asarray(onsets, float) + 15.0
    row = np.searchsorted(starts, middle, side="right") - 1
    inside = (row >= 0) & (middle < ends[np.clip(row, 0, None)])
    return np.where(inside, codes[np.clip(row, 0, None)], -1).astype(np.int8)


def load_site(site: str, embeddings: Path, tools: Path, subjects: list[str], hypnograms: Path | None) -> tuple:
    nights, labels = {}, {}
    with tempfile.TemporaryDirectory() as folder:
        source = argparse.Namespace(embeddings=Path(folder), tools=tools)
        for subject in subjects:
            with np.load(embeddings / f"{subject}.npz") as stored:
                X = stored["X"] if "X" in stored.files else stored["X_osf"]
                onsets = stored["onset_s"]
                np.savez(source.embeddings / f"{subject}.npz", onset_s=onsets, epoch_idx=stored["epoch_idx"], X_osf=X)
                if site == "physionet2018":
                    labels[subject] = stored["y"].astype(np.int8)
                else:
                    labels[subject] = dcsm_labels(hypnograms / subject / "hypnogram.ids", onsets)
            night = ct.load_night(source, subject)
            night["inputs"][COMBINED] = np.concatenate(
                [night["inputs"][ct.CANDIDATE], night["inputs"]["sleepyland_readapte"]], axis=1
            )
            nights[subject] = night
    return nights, labels


def fit_predict(params: dict, train: tuple, test: tuple) -> np.ndarray:
    from src.models.sequence_probe import SequenceProbe

    X, y, groups = train
    return predict_labels(SequenceProbe(seed=SEED, **params).fit(X, y, groups), test[0], test[2])


def cross_kappa(nights: dict, labels: dict, subjects: list[str], method: str, params: dict, seed: int) -> float:
    names, predicted = np.array(subjects), {}
    for train_rows, test_rows in subject_folds(names, N_FOLDS, SEED):
        drawn = draw_nights(names[train_rows].tolist(), SIZE, seed)
        test = ct.assemble(nights, labels, names[test_rows].tolist(), method)
        result = fit_predict(params, ct.assemble(nights, labels, drawn, method), test)
        predicted |= {s: result[test[2][0] == s] for s in names[test_rows].tolist()}
    _, y, _ = ct.assemble(nights, labels, subjects, method)
    return float(scores(y, np.concatenate([predicted[s] for s in subjects]))["cohen_kappa"])


def choose(kappa: dict) -> dict:
    """Règle du plan : +0,01 de κ en moyenne sur les deux centres, pas plus de 0,005 de perte sur l'un ; sinon E0."""
    sites, reading = list(kappa), {}
    for trial in [t for t in TRIALS if t != "E0" and all(t in kappa[s] for s in sites)]:
        method = COMBINED if trial == "E1" else ct.CANDIDATE
        gains = {s: np.mean(kappa[s][trial][method]) - np.mean(kappa[s]["E0"][ct.CANDIDATE]) for s in sites}
        ok = np.mean(list(gains.values())) >= MIN_GAIN and min(gains.values()) >= -MAX_LOSS
        if trial == "E1":  # la combinaison doit aussi battre SLEEPYLAND réappris seul, mêmes conditions
            beats = {
                s: np.mean(kappa[s][trial][COMBINED]) - np.mean(kappa[s]["E0"]["sleepyland_readapte"]) for s in sites
            }
            ok = ok and min(beats.values()) > 0
            reading[trial] = {"gain_vs_E0_osf": gains, "gain_vs_sleepyland_readapte": beats, "retenu_possible": ok}
        else:
            reading[trial] = {"gain_vs_E0_osf": gains, "retenu_possible": ok}
    candidates = [t for t, r in reading.items() if r["retenu_possible"]]
    best = max(candidates, key=lambda t: np.mean(list(reading[t]["gain_vs_E0_osf"].values())), default="E0")
    return {"essais": reading, "choix": best}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trials", nargs="+", default=list(TRIALS), choices=list(TRIALS))
    parser.add_argument("--seeds", nargs="+", type=int, default=[1])
    parser.add_argument("--sites", nargs="+", default=["physionet2018", "dcsm"], choices=["physionet2018", "dcsm"])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Sortie existante : aucun résultat n'est écrasé")
    if "E0" not in args.trials:
        raise SystemExit("E0 est la référence de chaque comparaison")
    plan_sha, environment = file_sha256(PLAN), run_environment(ROOT)
    sites = {
        "physionet2018": (
            ROOT / "embeddings/physionet2018_osf",
            ROOT / "data/outils/physionet2018_train",
            sorted(json.loads((ROOT / "configs/split_physionet2018.json").read_text(encoding="utf-8"))["train"]),
            None,
        ),
        "dcsm": (
            ROOT / "embeddings/dcsm",
            ROOT / "data/outils/dcsm",
            json.loads((ROOT / "data/raw/dcsm/sujets.json").read_text(encoding="utf-8"))["sujets"],
            ROOT / "data/raw/dcsm",
        ),
    }
    kappa, began = {}, time.perf_counter()
    for site in args.sites:
        nights, labels = load_site(site, *sites[site][:2], sites[site][2], sites[site][3])
        subjects = sorted(nights)
        kappa[site] = {}
        for trial in args.trials:
            methods = (ct.CANDIDATE, "sleepyland_readapte", *((COMBINED,) if trial == "E1" else ()))
            kappa[site][trial] = {
                m: [cross_kappa(nights, labels, subjects, m, TRIALS[trial], seed) for seed in args.seeds]
                for m in methods
            }
            shown = {m: [round(k, 3) for k in v] for m, v in kappa[site][trial].items()}
            print(f"{site} {trial} : κ {shown} ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
    report = {
        "kind": "tuning_tools_before_freeze",
        "reading": "réglage exploratoire, nuits de développement ; aucun verdict",
        "plan_sha256": plan_sha,
        "adaptation_nights": SIZE,
        "folds": N_FOLDS,
        "seeds": args.seeds,
        "trials": {t: TRIALS[t] for t in args.trials},
        "nights": {s: len(sites[s][2]) for s in args.sites},
        "kappa": kappa,
        "rule": {"min_mean_gain": MIN_GAIN, "max_loss_per_site": MAX_LOSS},
        **(choose(kappa) if len(args.sites) == 2 else {}),
        "environment": environment,
    }
    write_json_atomic(args.out, report)
    print(f"Choix selon la règle du plan : {report.get('choix', 'non calculé (un seul centre)')}")


if __name__ == "__main__":
    main()
