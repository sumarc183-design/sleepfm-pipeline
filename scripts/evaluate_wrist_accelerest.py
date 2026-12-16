"""Accéléromètre du poignet : encodeur AcceleRest figé contre la règle simple, sur les mêmes nuits DREAMT.

Plan exploratoire du 16 décembre 2026 (`docs/plans/Plan accéléromètre AcceleRest DREAMT 16-12.md`). Un détecteur
linéaire d'événements respiratoires est appris sur une moitié des nuits et lit l'autre, puis l'inverse. Le score
d'une nuit est la probabilité moyenne d'événement pendant le sommeil. L'IAH ne sert qu'aux plis, au seuil et à
la lecture finale. Descriptif, sans verdict. Les valeurs par nuit restent dans `prive/`.

    python scripts/evaluate_wrist_accelerest.py --extract         # représentations, sans lire l'IAH
    python scripts/evaluate_wrist_accelerest.py --precheck-only
    python scripts/evaluate_wrist_accelerest.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_wrist_dreamt import cross_fitted, two_folds  # noqa: E402
from src.data.ahi import AHI_CUTOFF, percentile_ci  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.wrist_embeddings import embed, patch_labels, to_patches  # noqa: E402
from src.data.wrist_respiration import from_dreamt_64hz  # noqa: E402
from src.evaluation import N_BOOT, SEED, best_threshold, fmt, judge  # noqa: E402
from src.models.accelerest_encoder import WEIGHTS_SHA256, load_encoder  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan accéléromètre AcceleRest DREAMT 16-12.md"
MARKER = MARKER_DIR / "accelerest_dreamt_16-12.json"
OUT = ROOT / "results/accelerest_dreamt.json"
PRIVATE = ROOT / "prive/resultats/accelerest_dreamt_nuits.npz"
PREVIOUS = ROOT / "results/faisabilite_dreamt.json"
PREVIOUS_PRIVATE = ROOT / "prive/resultats/faisabilite_dreamt_nuits.npz"
WEIGHTS = ROOT / "models/accelerest/accelerest_autoencoder_weights.pt"
EMBEDDINGS = ROOT / "embeddings/dreamt_accelerest"
MIN_SLEEP_S = 4 * 3600
INNER_FOLDS = 5
EVENTS = ("Obstructive_Apnea", "Central_Apnea", "Hypopnea", "Multiple_Events")
CODE = (
    "scripts/evaluate_wrist_accelerest.py",
    "scripts/evaluate_wrist_dreamt.py",
    "src/data/ahi.py",
    "src/data/ahi_secondary.py",
    "src/data/wrist_embeddings.py",
    "src/data/wrist_respiration.py",
    "src/evaluation.py",
    "src/models/accelerest_encoder.py",
    "src/single_pass.py",
)


def read_night(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(accéléromètre brut à 32 Hz, stade par seconde, seconde avec au moins un événement annoté)."""
    acc, stages, marks = [], [], []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        axes = [header.index(c) for c in ("ACC_X", "ACC_Y", "ACC_Z")]
        stage, events = header.index("Sleep_Stage"), [header.index(c) for c in EVENTS]
        for row in reader:
            acc.append([float(row[k]) for k in axes])
            stages.append(row[stage])
            marks.append(any(row[k] for k in events))
    seconds = len(stages) // 64
    per_second = np.asarray(marks[: seconds * 64]).reshape(seconds, 64).mean(axis=1) >= 0.5
    return from_dreamt_64hz(acc), np.asarray(stages[: seconds * 64 : 64]), per_second


def previous_nights() -> dict[str, np.ndarray]:
    """Nuits et scores de la règle simple, repris du passage du 10 décembre (empreinte contrôlée)."""
    published = json.loads(PREVIOUS.read_text(encoding="utf-8"))
    if file_sha256(PREVIOUS_PRIVATE) != published["private_sha256"]:
        raise SystemExit("Valeurs par nuit du 10 décembre : empreinte inattendue")
    table = dict(np.load(PREVIOUS_PRIVATE, allow_pickle=False))
    kept = table["secondes_sommeil_valides"] >= MIN_SLEEP_S
    table = {key: values[kept] for key, values in table.items()}
    truth = table["ahi"] >= AHI_CUTOFF
    reference = published["readings"]["principale"]
    for name in ("indice_sommeil", "indice_signal"):
        predicted, _ = cross_fitted(table[name], truth, two_folds(truth))
        again = (len(truth), int((predicted & truth).sum()), float(roc_auc_score(truth, table[name])))
        if again != (reference["nights"], reference[name]["true_positive"], reference[name]["auc"]):
            raise SystemExit("La règle simple publiée n'est pas retrouvée")
    return table


def extract(data: Path) -> None:
    """Une représentation par nuit, reprise possible ; l'IAH n'est pas lu."""
    if not ignored_by_git(EMBEDDINGS / "nuit.npz"):
        raise SystemExit("Représentations dans un chemin suivi par Git")
    model = load_encoder(WEIGHTS)
    EMBEDDINGS.mkdir(parents=True, exist_ok=True)
    for path in sorted((data / "data_64Hz").glob("*_whole_df.csv")):
        target = EMBEDDINGS / f"{path.name.split('_')[0]}.npz"
        if target.exists():
            continue
        acc, stages, event = read_night(path)
        signal, calibrated = to_patches(acc)
        x = embed(signal, model)
        asleep, events = patch_labels(stages, event, len(x))
        partial = target.with_suffix(".partiel.npz")
        np.savez(partial, x=x, asleep=asleep, event=events, calibrated=calibrated)
        partial.replace(target)
    files = sorted(p for p in EMBEDDINGS.glob("*.npz") if ".partiel" not in p.name)
    manifest = {
        "weights_sha256": WEIGHTS_SHA256,
        "preparation_sha256": preparation_hashes(),
        "files": {p.stem: file_sha256(p) for p in files},
    }
    write_json_atomic(EMBEDDINGS / "manifest.json", manifest)
    print(len(files), "nuits prêtes")


def preparation_hashes() -> dict[str, str]:
    names = ("src/data/wrist_embeddings.py", "src/data/wrist_respiration.py", "src/models/accelerest_encoder.py")
    return {name: file_sha256(ROOT / name) for name in names}


def detector():
    """Un seul modèle, sans réglage : régression logistique sur les 256 valeurs centrées et réduites."""
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=5000))


def fit(nights: list[dict]):
    x = np.concatenate([n["x"][n["asleep"]] for n in nights])
    y = np.concatenate([n["event"][n["asleep"]] for n in nights])
    return detector().fit(x, y)


def scores(model, night: dict) -> tuple[float, float]:
    """Probabilité moyenne d'événement : pendant le sommeil, puis sur tout l'enregistrement du bracelet."""
    probability = model.predict_proba(night["x"])[:, 1]
    return float(probability[night["asleep"]].mean()), float(probability.mean())


def inner_folds(truth: np.ndarray, seed: int = SEED) -> np.ndarray:
    rng, fold = np.random.default_rng(seed), np.zeros(len(truth), int)
    for label in (False, True):
        members = rng.permutation(np.flatnonzero(truth == label))
        fold[members] = np.arange(len(members)) % INNER_FOLDS
    return fold


def cross_detect(nights: list[dict], truth: np.ndarray, fold: np.ndarray) -> dict:
    """Score et décision de chaque nuit, sans qu'elle ait servi au détecteur ni au seuil qui la lisent.

    Le seuil d'une moitié vient de scores eux-mêmes croisés (cinq plis internes), sinon le détecteur noterait
    des nuits déjà apprises et le seuil serait décalé.
    """
    score, predicted = np.zeros((len(nights), 2)), np.zeros((len(nights), 2), bool)
    thresholds, patches = [], []
    for k in (0, 1):
        learn, read = np.flatnonzero(fold != k), np.flatnonzero(fold == k)
        inner, held_out = inner_folds(truth[learn]), np.zeros((len(learn), 2))
        for j in range(INNER_FOLDS):
            model = fit([nights[i] for i in learn[inner != j]])
            for position in np.flatnonzero(inner == j):
                held_out[position] = scores(model, nights[learn[position]])
        cut = [best_threshold(held_out[:, c], truth[learn]) for c in (0, 1)]
        model = fit([nights[i] for i in learn])
        for i in read:
            score[i] = scores(model, nights[i])
        predicted[read] = score[read] >= cut
        thresholds.append(cut)
        x = np.concatenate([nights[i]["x"][nights[i]["asleep"]] for i in read])
        y = np.concatenate([nights[i]["event"][nights[i]["asleep"]] for i in read])
        patches.append(float(roc_auc_score(y, model.predict_proba(x)[:, 1])))
    return {"score": score, "predicted": predicted, "thresholds": thresholds, "patch_auc_by_fold": patches}


def fold_auc(truth, score, fold) -> float:
    """Moyenne des AUC des deux moitiés : deux détecteurs différents n'ont pas la même échelle de score."""
    return float(np.mean([roc_auc_score(truth[fold == k], score[fold == k]) for k in (0, 1)]))


def compare(truth, new, old, fold) -> dict:
    """Écart d'AUC apparié (nouveau − règle simple), nuits retirées au hasard dans chaque moitié et chaque classe."""
    rng = np.random.default_rng(SEED)
    groups = [np.flatnonzero((fold == k) & (truth == c)) for k in (0, 1) for c in (False, True)]
    draws = []
    for _ in range(N_BOOT):
        rows = np.concatenate([rng.choice(g, len(g)) for g in groups])
        t, f = truth[rows], fold[rows]
        draws.append([fold_auc(t, new[rows], f), fold_auc(t, old[rows], f)])
    a, b = np.array(draws).T
    return {
        "auc_accelerest": fold_auc(truth, new, fold),
        "auc_accelerest_ci95": percentile_ci(a),
        "auc_simple_rule": fold_auc(truth, old, fold),
        "auc_simple_rule_ci95": percentile_ci(b),
        "difference": fold_auc(truth, new, fold) - fold_auc(truth, old, fold),
        "difference_ci95": percentile_ci(a - b),
    }


def reading(ci) -> str:
    if ci[0] > 0:
        return "gain sur ces nuits, à confirmer sur d'autres"
    return "moins bien que la règle simple" if ci[1] < 0 else "aucun gain démontré"


def precheck() -> tuple[dict, dict, dict]:
    if MARKER.exists() or OUT.exists() or PRIVATE.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if not ignored_by_git(PRIVATE):
        raise SystemExit("Sortie par nuit dans un chemin suivi par Git")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT)])
    if dirty:
        raise SystemExit(f"Code ou plan non commités : {dirty}")
    manifest = json.loads((EMBEDDINGS / "manifest.json").read_text(encoding="utf-8"))
    if manifest["weights_sha256"] != WEIGHTS_SHA256 or manifest["preparation_sha256"] != preparation_hashes():
        raise SystemExit("Représentations faites avec un autre code ou d'autres poids")
    table = previous_nights()
    for sid in table["sid"]:
        if file_sha256(EMBEDDINGS / f"{sid}.npz") != manifest["files"].get(str(sid)):
            raise SystemExit("Représentation absente ou modifiée")
    return table, manifest, run_environment(ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/dreamt")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--extract", action="store_true")
    mode.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    if args.extract:
        return extract(args.data)
    table, manifest, environment = precheck()
    truth = table["ahi"] >= AHI_CUTOFF
    nights = [dict(np.load(EMBEDDINGS / f"{sid}.npz", allow_pickle=False)) for sid in table["sid"]]
    counts = {
        "nights": len(truth),
        "positive_15": int(truth.sum()),
        "sleep_patches": int(sum(n["asleep"].sum() for n in nights)),
        "event_patches": int(sum((n["asleep"] & n["event"]).sum() for n in nights)),
        "not_calibrated": int(sum(not n["calibrated"] for n in nights)),
    }
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {"plan_sha256": file_sha256(PLAN), "code_commit": environment["code_commit"]}
    with single_pass(MARKER, state, OUT):
        fold = two_folds(truth)
        result = cross_detect(nights, truth, fold)
        readings = {}
        for column, (name, rule) in enumerate((("sommeil", "indice_sommeil"), ("bracelet_seul", "indice_signal"))):
            score = result["score"][:, column]
            judged = judge(truth, result["predicted"][:, column])
            judged.pop("success_criterion")  # descriptif : pas de verdict
            readings[name] = {
                **judged,
                "thresholds_by_fold": [t[column] for t in result["thresholds"]],
                "auc_pooled": float(roc_auc_score(truth, score)),
                "spearman_ahi": float(spearmanr(score, table["ahi"]).statistic),
                "comparison": compare(truth, score, table[rule], fold),
            }
        report = {
            "kind": "wrist_accelerest_dreamt_exploratory",
            **state,
            "dataset": "DREAMT 2.2.0 (PhysioNet, DOI 10.13026/3f7y-2d80)",
            "weights_sha256": WEIGHTS_SHA256,
            "preparation_sha256": manifest["preparation_sha256"],
            "counts": counts,
            "patch_auc_by_fold": result["patch_auc_by_fold"],
            "readings": readings,
            "conclusion": reading(readings["sommeil"]["comparison"]["difference_ci95"]),
            "verdict": "descriptif, moins de 80 nuits par classe, nuits déjà lues",
            "environment": environment,
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            PRIVATE, sid=table["sid"], ahi=table["ahi"], fold=fold, score=result["score"], predicted=result["predicted"]
        )
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    main_reading = readings["sommeil"]
    c = main_reading["comparison"]
    print(f"AUC {fmt(c['auc_accelerest'])} contre {fmt(c['auc_simple_rule'])} ; écart {c['difference']:+.3f}")
    print("IC 95 % :", [round(v, 3) for v in c["difference_ci95"]], ";", report["conclusion"])


if __name__ == "__main__":
    main()
