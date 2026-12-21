"""Essais du plan de réglage avant le gel (18-12) : PhysioNet (400 nuits d'apprentissage) et DCSM (100 nuits).

Chaque essai change la sonde BiGRU à l'identique pour OSF et pour le témoin SLEEPYLAND réappris ; E1 ajoute la
combinaison des deux entrées. Cinq plis par patient, 50 nuits d'adaptation tirées dans les autres plis. Ni PSG-Audio
ni HMC ne sont lus. Le choix suit la règle du plan, calculée ici et publiée avec tous les essais.

    python scripts/tune_tools_before_freeze.py                      # présélection : tous les essais, graine 1
    python scripts/tune_tools_before_freeze.py --seeds 1 2 3 --trials E0 E1 E2 \\
        --out results/tuning_tools_before_freeze_choix.json            # choix : E0 et les deux finalistes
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
PROGRESS = ROOT / "prive/reglage"  # progression privée, après chaque essai : rien ne se perd si le calcul s'arrête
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
    """Stade au milieu de chaque fenêtre de 30 s, d'après `hypnogram.ids` (début, durée, stade) ; -1 hors annotation.

    Refuse un fichier vide, un code inconnu, des intervalles non croissants ou qui se chevauchent : une erreur
    d'annotation ne doit pas devenir un stade en silence. Les lacunes restent permises (fenêtres à -1).
    """
    rows = [line.split(",") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError(f"{path} : hypnogramme vide")
    unknown = sorted({r[2].strip() for r in rows} - set(STAGES))
    if unknown:
        raise ValueError(f"{path} : codes de stade inconnus {unknown}")
    starts = np.array([float(r[0]) for r in rows])
    ends = starts + np.array([float(r[1]) for r in rows])
    if (ends <= starts).any() or (starts[1:] < ends[:-1]).any():
        raise ValueError(f"{path} : intervalles vides, non croissants ou qui se chevauchent")
    codes = np.array([STAGES[r[2].strip()] for r in rows], dtype=np.int8)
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


def readings(kappa: dict) -> dict:
    """Gain de chaque essai sur E0 (OSF), par centre, en nombres Python ; E1 doit aussi battre SLEEPYLAND réappris."""
    sites, reading = list(kappa), {}
    for trial in [t for t in TRIALS if t != "E0" and all(t in kappa[s] for s in sites)]:
        method = COMBINED if trial == "E1" else ct.CANDIDATE
        gains = {s: float(np.mean(kappa[s][trial][method]) - np.mean(kappa[s]["E0"][ct.CANDIDATE])) for s in sites}
        ok = bool(np.mean(list(gains.values())) >= MIN_GAIN and min(gains.values()) >= -MAX_LOSS)
        entry = {"gain_vs_E0_osf": gains, "mean_gain": float(np.mean(list(gains.values())))}
        if trial == "E1":  # la combinaison doit aussi battre SLEEPYLAND réappris seul, mêmes conditions
            beats = {
                s: float(np.mean(kappa[s][trial][COMBINED]) - np.mean(kappa[s]["E0"]["sleepyland_readapte"]))
                for s in sites
            }
            ok = bool(ok and min(beats.values()) > 0)
            entry["gain_vs_sleepyland_readapte"] = beats
        reading[trial] = {**entry, "retenu_possible": ok}
    return reading


def preselect(kappa: dict) -> dict:
    """Premier tour (un tirage) : mesures et deux finalistes, par gain moyen ; aucun choix définitif."""
    reading = readings(kappa)
    order = sorted(reading, key=lambda t: (-reading[t]["mean_gain"], list(TRIALS).index(t)))
    return {"phase": "présélection", "essais": reading, "finalistes": order[:2]}


def choose(kappa: dict) -> dict:
    """Second tour (trois tirages, mêmes graines pour E0) : règle du plan ; à égalité, l'ordre E1, E2, E3 ; sinon E0."""
    reading = readings(kappa)
    candidates = [t for t, r in reading.items() if r["retenu_possible"]]
    best = max(candidates, key=lambda t: (reading[t]["mean_gain"], -list(TRIALS).index(t)), default="E0")
    return {"phase": "choix", "essais": reading, "choix": best}


def check_request(sites: list[str], trials: list[str], seeds: list[int]) -> str:
    """Deux centres distincts. Présélection : tous les essais, graine 1. Choix : E0 et deux finalistes, graines 1-3."""
    if sorted(sites) != ["dcsm", "physionet2018"]:
        raise SystemExit("Les deux centres, distincts, sont nécessaires : physionet2018 et dcsm")
    if len(set(trials)) != len(trials) or len(set(seeds)) != len(seeds):
        raise SystemExit("Essai ou graine répété")
    if seeds == [1] and sorted(trials) == sorted(TRIALS):
        return "présélection"
    if sorted(seeds) == [1, 2, 3] and "E0" in trials and len(trials) == 3:
        return "choix"
    raise SystemExit("Présélection : tous les essais, graine 1. Choix : E0 et les deux finalistes, graines 1 2 3")


def resume(path: Path, plan_sha: str, seeds: list[int]) -> dict:
    """Essais déjà calculés avec le même plan et les mêmes graines ; {} sinon. Un essai fini n'est jamais refait."""
    if not path.exists():
        return {}
    saved = json.loads(path.read_text(encoding="utf-8"))
    if saved["plan_sha256"] != plan_sha or saved["seeds"] != seeds:
        raise SystemExit(f"Progression {path.name} faite avec un autre plan ou d'autres graines : à examiner")
    return saved["kappa"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trials", nargs="+", default=list(TRIALS), choices=list(TRIALS))  # choix : E0 + finalistes
    parser.add_argument("--seeds", nargs="+", type=int, default=[1])
    parser.add_argument("--sites", nargs="+", default=["physionet2018", "dcsm"], choices=["physionet2018", "dcsm"])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Sortie existante : aucun résultat n'est écrasé")
    phase = check_request(args.sites, args.trials, args.seeds)
    PROGRESS.mkdir(parents=True, exist_ok=True)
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
            sorted(json.loads((ROOT / "data/outils/dcsm/nuits.json").read_text(encoding="utf-8"))["nuits"]),
            ROOT / "data/raw/dcsm",
        ),
    }
    kappa, began = resume(PROGRESS / f"{args.out.stem}.json", plan_sha, args.seeds), time.perf_counter()
    resumed = {s: sorted(t) for s, t in kappa.items()}
    for site in args.sites:
        nights, labels = load_site(site, *sites[site][:2], sites[site][2], sites[site][3])
        subjects = sorted(nights)
        kappa.setdefault(site, {})
        for trial in args.trials:
            if trial in kappa[site]:
                continue
            methods = (ct.CANDIDATE, "sleepyland_readapte", *((COMBINED,) if trial == "E1" else ()))
            kappa[site][trial] = {
                m: [cross_kappa(nights, labels, subjects, m, TRIALS[trial], seed) for seed in args.seeds]
                for m in methods
            }
            write_json_atomic(
                PROGRESS / f"{args.out.stem}.json", {"plan_sha256": plan_sha, "seeds": args.seeds, "kappa": kappa}
            )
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
        "refused_nights": {
            "dcsm": len(json.loads((ROOT / "data/outils/dcsm/nuits.json").read_text(encoding="utf-8"))["refus"])
        },
        "resumed": resumed,
        "kappa": kappa,
        "rule": {"min_mean_gain": MIN_GAIN, "max_loss_per_site": MAX_LOSS},
        **(preselect(kappa) if phase == "présélection" else choose(kappa)),
        "environment": environment,
    }
    write_json_atomic(args.out, report)
    print(f"{phase} : {report.get('choix') or report.get('finalistes')}")


if __name__ == "__main__":
    main()
