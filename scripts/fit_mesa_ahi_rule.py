"""Règle d'IAH réapprise sur MESA (plan du 24 novembre 2026), avant la confirmation sur SHHS-1.

Deux candidats, fixés par le plan :

- A : sonde OSF et seuil de fenêtre du 12 novembre inchangés, droite `IAH = a + b·x` réajustée ;
- B : régression logistique réapprise sur les fenêtres MESA, seuil de fenêtre et droite réajustés.

Choix par validation croisée à 5 plis sur les nuits (graine 42) : moyenne de la sensibilité et de la
spécificité à IAH ≥ 15 contre `ahi_a0h3`, sur les prédictions hors pli ; B n'est retenu que s'il
gagne plus de 0,02. Le candidat retenu est réajusté sur toutes les nuits et figé dans
`prive/regle_mesa/` (données dérivées de NSRR). Comparaisons de référence (hors verdict) :
démographie (âge, sexe, IMC) et ODI 3 %.

    python scripts/fit_mesa_ahi_rule.py --check-only   # contrôles et effectifs, aucun apprentissage
    python scripts/fit_mesa_ahi_rule.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.evaluate_nsrr_ahi import load_frozen, subject_number  # noqa: E402
from scripts.respiratory_baseline import select_threshold  # noqa: E402
from src.data.ahi import AHI_CUTOFF, fit_line, positive_rate  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import parse_nsrr_xml  # noqa: E402
from src.data.respiratory_events import window_targets  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/plans/Plan recalibration IAH MESA confirmation SHHS-1 24-11.md"
SEED = 42
N_FOLDS = 5
MIN_GAIN_B = 0.02
REFERENCE = "ahi_a0h3"
LABEL_RATE = 10  # échantillons par seconde pour le recouvrement fenêtre / événement (0,1 s)
DEMOGRAPHY = ("sleepage5c", "gender1", "bmi5c")
ODI = "odi35"
OSF_DIM = 768


def window_labels(onsets, events) -> np.ndarray:
    """1 si la fenêtre recouvre au moins 10 s d'événement, 0 si aucun, -1 sinon (règle PhysioNet)."""
    onsets = np.asarray(onsets, dtype=float)
    events = np.asarray(events, dtype=float).reshape(-1, 3)
    end = (onsets.max() + 30.0) if len(onsets) else 0.0
    if len(events):
        end = max(end, float(events[:, 1].max()))
    n_samples = int(np.ceil(end * LABEL_RATE)) + 1
    merged = []
    for start, stop in sorted(np.rint(events[:, :2] * LABEL_RATE).astype(np.int64).tolist()):
        start, stop = max(start, 0), min(stop, n_samples)
        if stop <= start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], stop)
        else:
            merged.append([start, stop])
    intervals = np.asarray(merged, dtype=np.int64).reshape(-1, 2)
    y, _ = window_targets(onsets, intervals, LABEL_RATE, n_samples)
    return y


def balanced_accuracy(truth, predicted) -> dict:
    truth, predicted = np.asarray(truth, bool), np.asarray(predicted, bool)
    sensitivity = float(predicted[truth].mean())
    specificity = float((~predicted[~truth]).mean())
    return {"sensitivity": sensitivity, "specificity": specificity, "balanced": (sensitivity + specificity) / 2}


def choose(score_a: float, score_b: float) -> str:
    """B seulement s'il gagne plus de 0,02 (plan du 24 novembre) ; sinon A, plus simple."""
    return "B" if round(score_b - score_a, 10) > MIN_GAIN_B else "A"  # arrondi : 0,72 − 0,70 n'est pas > 0,02


def load_nights(report_path: Path) -> tuple[dict, dict]:
    """Nuits du passage MESA du 24 novembre, archive contrôlée par l'empreinte du rapport."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    archive = report_path.with_name(report_path.name.replace(".json", ".nights.npz"))
    expected = report["artifacts"]["nights.npz"]["sha256"]
    if file_sha256(archive) != expected:
        raise ValueError("Archive des nuits différente de celle du passage")
    with np.load(archive, allow_pickle=False) as data:
        nights = {k: data[k] for k in data.files}
    return nights, {"report_sha256": file_sha256(report_path), "nights_sha256": expected}


def covariates(csv_path: Path, subjects) -> dict[str, np.ndarray]:
    """Âge, sexe, IMC et ODI par nuit ; NaN si absent."""
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = {int(r["mesaid"]): r for r in csv.DictReader(handle)}
    out = {}
    for column in (*DEMOGRAPHY, ODI):
        values = []
        for subject in subjects:
            text = rows.get(subject_number(str(subject)), {}).get(column, "").strip()
            values.append(float(text) if text else np.nan)
        out[column] = np.asarray(values)
    return out


def load_windows(subjects, embeddings: Path, annotations: Path, pattern: str):
    """Embeddings OSF de toutes les fenêtres (float32) et étiquettes ; une seule copie en mémoire."""
    sizes = []
    for subject in subjects:
        with np.load(embeddings / f"{subject}.npz") as data:
            sizes.append(len(data["onset_s"]))
    total = int(sum(sizes))
    X = np.empty((total, OSF_DIM), dtype=np.float32)
    y = np.empty(total, dtype=np.int8)
    night = np.empty(total, dtype=np.int32)
    offset = 0
    for i, (subject, size) in enumerate(zip(subjects, sizes, strict=True)):
        with np.load(embeddings / f"{subject}.npz") as data:
            onsets, features = data["onset_s"], data["X_osf"]
        parsed = parse_nsrr_xml(annotations / pattern.format(subject=subject))
        rows = slice(offset, offset + size)
        X[rows], y[rows], night[rows] = features, window_labels(onsets, parsed["events"]), i
        offset += size
        if (i + 1) % 250 == 0:
            print(f"Fenêtres : {i + 1}/{len(subjects)} nuits", flush=True)
    return X, y, night


def probabilities(model, X, chunk: int = 200_000) -> np.ndarray:
    return np.concatenate([model.predict_proba(X[i : i + chunk])[:, 1] for i in range(0, len(X), chunk)])


def night_rates(model, threshold: float, X, night, nights) -> np.ndarray:
    """`x` de chaque nuit demandée, sur toutes ses fenêtres (règle du 13 novembre).

    Les fenêtres d'une nuit sont contiguës (`load_windows`) : bornes par recherche dichotomique.
    """
    probability = probabilities(model, X)
    bounds = np.searchsorted(night, np.arange(int(night.max()) + 2))
    rates = np.full(int(night.max()) + 1, np.nan)
    for i in nights:
        rates[i] = positive_rate(probability[bounds[i] : bounds[i + 1]], threshold)[0]
    return rates


def fit_probe(X, y, night, train_nights) -> tuple[LogisticRegression, float, dict]:
    """Logistique réapprise ; pondération équilibrée sur les fenêtres d'apprentissage, sans copie de X."""
    train = np.isin(night, train_nights) & (y >= 0)
    positives, negatives = int((y[train] == 1).sum()), int((y[train] == 0).sum())
    weight = np.zeros(len(y), dtype=np.float32)
    weight[train & (y == 1)] = len(y[train]) / (2 * positives)
    weight[train & (y == 0)] = len(y[train]) / (2 * negatives)
    model = LogisticRegression(C=1.0, max_iter=1000)
    began = time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        model.fit(X, np.where(y > 0, 1, 0), sample_weight=weight)
    threshold = select_threshold(y[train], probabilities(model, X)[train])
    info = {
        "windows": {"positive": positives, "negative": negatives},
        "seconds": round(time.perf_counter() - began, 1),
        "converged": not any(issubclass(w.category, ConvergenceWarning) for w in caught),
    }
    return model, float(threshold), info


def cross_validate(nights, truth, rate_a, X, y, night, demography, odi) -> dict:
    folds = list(KFold(N_FOLDS, shuffle=True, random_state=SEED).split(np.arange(len(truth))))
    estimate = {"A": np.full(len(truth), np.nan), "B": np.full(len(truth), np.nan)}
    scores = {"demography": np.full(len(truth), np.nan)}
    per_fold = []
    for k, (train, test) in enumerate(folds):
        a, b = fit_line(rate_a[train], nights[REFERENCE][train])
        estimate["A"][test] = a + b * rate_a[test]
        fold = {"fold": k, "nights": {"train": len(train), "test": len(test)}, "A": {"a": a, "b": b}}
        if X is not None:
            model, threshold, info = fit_probe(X, y, night, train)
            rates = night_rates(model, threshold, X, night, np.arange(len(truth)))
            a_b, b_b = fit_line(rates[train], nights[REFERENCE][train])
            estimate["B"][test] = a_b + b_b * rates[test]
            fold["B"] = {"threshold": threshold, "a": a_b, "b": b_b, **info}
        complete = train[np.isfinite(demography[train]).all(axis=1)]
        mean, std = demography[complete].mean(axis=0), demography[complete].std(axis=0)
        baseline = LogisticRegression(max_iter=1000).fit((demography[complete] - mean) / std, truth[complete])
        ok = test[np.isfinite(demography[test]).all(axis=1)]
        scores["demography"][ok] = baseline.predict_proba((demography[ok] - mean) / std)[:, 1]
        per_fold.append(fold)
        print(f"Pli {k + 1}/{N_FOLDS} terminé", flush=True)
    results = {}
    for name, values in estimate.items():
        if np.isfinite(values).all():
            results[name] = {
                **balanced_accuracy(truth, values >= AHI_CUTOFF),
                "auc": float(roc_auc_score(truth, values)),
            }
    for name, values in {**scores, "odi": odi}.items():
        ok = np.isfinite(values)
        results[name] = {"auc": float(roc_auc_score(truth[ok], values[ok])), "nights": int(ok.sum())}
    return {"folds": per_fold, "out_of_fold": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", type=Path, default=ROOT / "prive/resultats/nsrr_ahi_mesa.json")
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/nsrr_mesa")
    parser.add_argument("--annotations-dir", type=Path, default=ROOT / "data/nsrr/mesa/annotations-events-nsrr")
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument(
        "--official-csv", type=Path, default=ROOT / "data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "prive/regle_mesa")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--skip-b", action="store_true", help="candidat A seul (essai rapide, pas de choix final)")
    args = parser.parse_args()

    nights, sources = load_nights(args.report)
    keep = np.isfinite(nights[f"official_{REFERENCE}"])
    print(f"{len(keep)} nuits du passage, {int((~keep).sum())} sans {REFERENCE} écartées")
    nights = {k: v[keep] for k, v in nights.items()}
    nights[REFERENCE] = nights[f"official_{REFERENCE}"]
    subjects = [str(s) for s in nights["subject"]]
    truth = nights[REFERENCE] >= AHI_CUTOFF
    extra = covariates(args.official_csv, subjects)
    demography = np.column_stack([extra[c] for c in DEMOGRAPHY])
    print(
        f"Positives ({REFERENCE} ≥ {AHI_CUTOFF:g}) : {int(truth.sum())} / {len(truth)} ; "
        f"démographie complète : {int(np.isfinite(demography).all(axis=1).sum())} ; "
        f"ODI : {int(np.isfinite(extra[ODI]).sum())}"
    )
    frozen = load_frozen(
        ROOT / "results/respiratory_ahi_physionet2018.json",
        ROOT / "results/respiratory_baseline_physionet2018.json",
        ROOT / "results/respiratory_osf_vs_sleepfm_physionet2018.json",
    )
    if args.check_only:
        return
    X = y = night = None
    if not args.skip_b:
        X, y, night = load_windows(subjects, args.embeddings, args.annotations_dir, args.xml_pattern)
        print(
            f"{len(y)} fenêtres : {int((y == 1).sum())} positives, {int((y == 0).sum())} négatives, "
            f"{int((y < 0).sum())} ignorées",
            flush=True,
        )
    cv = cross_validate(nights, truth, nights["rate_osf"], X, y, night, demography, extra[ODI])
    print(json.dumps(cv["out_of_fold"], indent=1, ensure_ascii=False))
    if args.skip_b:
        return
    chosen = choose(cv["out_of_fold"]["A"]["balanced"], cv["out_of_fold"]["B"]["balanced"])
    every = np.arange(len(truth))
    if chosen == "A":
        model, threshold = frozen["models"]["osf"], frozen["thresholds"]["osf"]
        rates = nights["rate_osf"]
    else:
        model, threshold, _ = fit_probe(X, y, night, every)
        rates = night_rates(model, threshold, X, night, every)
    a, b = fit_line(rates, nights[REFERENCE])
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "threshold": threshold}, args.out / "regle_mesa.joblib")
    rule = {
        "plan": str(PLAN.relative_to(ROOT)),
        "plan_sha256": file_sha256(PLAN),
        "code_sha256": file_sha256(Path(__file__)),
        "sources": sources,
        "reference": REFERENCE,
        "nights": len(truth),
        "chosen": chosen,
        "window_threshold": threshold,
        "calibration": {"a": a, "b": b},
        "decision": f"IAH estimé ≥ {AHI_CUTOFF:g}",
        "model_sha256": file_sha256(args.out / "regle_mesa.joblib"),
        "cross_validation": cv,
        "environment": run_environment(),
    }
    write_json_atomic(args.out / "regle_mesa.json", rule)
    np.savez_compressed(args.out / "regle_mesa.nights.npz", subject=nights["subject"], rate=rates, truth=truth)
    print(f"Candidat retenu : {chosen} ; règle figée, SHA-256 {file_sha256(args.out / 'regle_mesa.json')}")


if __name__ == "__main__":
    main()
