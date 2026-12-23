"""Pouls optique du poignet : encodeur PaPaGei-S figé contre l'accéléromètre, sur les mêmes nuits DREAMT.

Plan exploratoire du 23 décembre 2026 (`docs/plans/Plan pouls optique PaPaGei DREAMT 23-12.md`). Même méthode que
l'essai AcceleRest du 16 décembre : un détecteur linéaire d'événements respiratoires, appris sur une moitié des nuits,
lit l'autre, puis l'inverse ; le score d'une nuit est la probabilité moyenne d'événement pendant le sommeil. Mesure
principale : écart d'AUC face à la règle simple de l'accéléromètre. Descriptif, sans verdict ; valeurs par nuit dans
`prive/`.

    ../outils-comparaison/papagei-env/Scripts/python.exe scripts/extract_papagei_dreamt.py   # sans lire l'IAH
    python scripts/evaluate_wrist_papagei.py --precheck-only
    python scripts/evaluate_wrist_papagei.py                   # une seule fois, avec l'accord de Marc
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import evaluate_wrist_accelerest as accelerest  # noqa: E402
from scripts.evaluate_wrist_dreamt import two_folds  # noqa: E402
from scripts.extract_papagei_dreamt import EMBEDDINGS, WEIGHTS, WEIGHTS_SHA256  # noqa: E402
from src.data.ahi import AHI_CUTOFF  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.evaluation import fmt, judge  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, ignored_by_git, single_pass, uncommitted  # noqa: E402

PLAN = ROOT / "docs/plans/Plan pouls optique PaPaGei DREAMT 23-12.md"
MARKER = MARKER_DIR / "papagei_dreamt_23-12.json"
OUT = ROOT / "results/papagei_dreamt.json"
PRIVATE = ROOT / "prive/resultats/papagei_dreamt_nuits.npz"
ACCELEREST_OUT = ROOT / "results/accelerest_dreamt.json"
ACCELEREST_PRIVATE = ROOT / "prive/resultats/accelerest_dreamt_nuits.npz"
CODE = (
    "scripts/evaluate_wrist_papagei.py",
    "scripts/extract_papagei_dreamt.py",
    "scripts/evaluate_wrist_accelerest.py",
    "scripts/evaluate_wrist_dreamt.py",
    "src/data/ahi.py",
    "src/data/wrist_embeddings.py",
    "src/evaluation.py",
    "src/single_pass.py",
)
STAGES = ("veille", "léger", "profond", "paradoxal")


def apnea_night(stored: dict) -> dict:
    """Tranches complètes seulement : une tranche au pouls incomplet n'entre ni dans le détecteur ni dans le score."""
    valid = stored["valid"].astype(bool)
    return {"x": stored["x"][valid], "asleep": stored["asleep"][valid], "event": stored["event"][valid]}


def accelerest_scores(sids: np.ndarray, fold: np.ndarray) -> np.ndarray:
    """Scores de nuit d'AcceleRest publiés le 16 décembre (empreinte contrôlée), dans l'ordre des nuits."""
    published = json.loads(ACCELEREST_OUT.read_text(encoding="utf-8"))
    if file_sha256(ACCELEREST_PRIVATE) != published["private_sha256"]:
        raise SystemExit("Valeurs par nuit d'AcceleRest : empreinte inattendue")
    table = dict(np.load(ACCELEREST_PRIVATE, allow_pickle=False))
    if table["sid"].tolist() != sids.tolist() or table["fold"].tolist() != fold.tolist():
        raise SystemExit("AcceleRest : autres nuits ou autres moitiés")
    return table["score"][:, 0]


def compare(truth, new, old, fold) -> dict:
    """Écart d'AUC apparié (PaPaGei − comparateur), avec le rééchantillonnage du 16 décembre."""
    c = accelerest.compare(truth, new, old, fold)
    return {
        "auc_papagei": c["auc_accelerest"],
        "auc_papagei_ci95": c["auc_accelerest_ci95"],
        "auc_comparator": c["auc_simple_rule"],
        "auc_comparator_ci95": c["auc_simple_rule_ci95"],
        "difference": c["difference"],
        "difference_ci95": c["difference_ci95"],
    }


def staging_model():
    """Même régression logistique que le détecteur, en quatre classes."""
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=5000))


def staging_kappa(features: list[np.ndarray], stages: list[np.ndarray], fold: np.ndarray) -> float:
    """κ des quatre stades, chaque tranche lue une fois par le modèle appris sur l'autre moitié des nuits."""
    truth, predicted = [], []
    for k in (0, 1):
        learn, read = np.flatnonzero(fold != k), np.flatnonzero(fold == k)
        model = staging_model().fit(
            np.concatenate([features[i][stages[i] >= 0] for i in learn]),
            np.concatenate([stages[i][stages[i] >= 0] for i in learn]),
        )
        for i in read:
            keep = stages[i] >= 0
            truth.append(stages[i][keep])
            predicted.append(model.predict(features[i][keep]))
    return float(cohen_kappa_score(np.concatenate(truth), np.concatenate(predicted)))


def staging(stored: list[dict], sids: np.ndarray, fold: np.ndarray) -> dict:
    """Repère : κ de PaPaGei, d'AcceleRest et des deux réunis, sur les tranches complètes des deux."""
    papagei, acc, both, stages = [], [], [], []
    for sid, night in zip(sids, stored, strict=True):
        other = np.load(accelerest.EMBEDDINGS / f"{sid}.npz", allow_pickle=False)["x"]
        n = min(len(night["x"]), len(other))
        keep = night["valid"][:n].astype(bool)
        papagei.append(night["x"][:n][keep])
        acc.append(other[:n][keep])
        both.append(np.hstack([papagei[-1], acc[-1]]))
        stages.append(night["stage"][:n][keep])
    return {
        "classes": list(STAGES),
        "patches": int(sum((s >= 0).sum() for s in stages)),
        "kappa_papagei": staging_kappa(papagei, stages, fold),
        "kappa_accelerest": staging_kappa(acc, stages, fold),
        "kappa_papagei_accelerest": staging_kappa(both, stages, fold),
    }


def deployment_cost(stored: list[dict]) -> dict:
    """Taille des encodeurs et temps de PaPaGei par nuit sur ce PC sans carte graphique."""
    import torch

    def parameters(path: Path) -> int:
        state = torch.load(path, map_location="cpu", weights_only=True)
        state = state.get("state_dict", state) if isinstance(state, dict) else state
        return int(sum(v.numel() for v in state.values() if hasattr(v, "numel")))

    seconds = np.array([float(n["seconds"]) for n in stored])
    return {
        "papagei": {
            "parameters": parameters(WEIGHTS),
            "file_mb": round(WEIGHTS.stat().st_size / 1e6, 1),
            "seconds_per_night": {"median": round(float(np.median(seconds)), 1), "max": round(float(seconds.max()), 1)},
        },
        "accelerest": {
            "parameters": parameters(accelerest.WEIGHTS),
            "file_mb": round(accelerest.WEIGHTS.stat().st_size / 1e6, 1),
            "seconds_per_night": "non enregistré le 16 décembre",
        },
        "simple_rule": {"parameters": 0, "note": "filtre et seuil, sans modèle appris"},
        "hardware": "PC Windows sans carte graphique, 4 fils",
    }


def reading(ci) -> str:
    if ci[0] > 0:
        return "le pouls optique fait mieux que l'accéléromètre sur ces nuits, à confirmer sur une autre source"
    return "moins bien que l'accéléromètre" if ci[1] < 0 else "aucun gain démontré du pouls optique"


def precheck() -> tuple[dict, list[dict], dict, dict]:
    if MARKER.exists() or OUT.exists() or PRIVATE.exists():
        raise SystemExit("Passage déjà fait ou commencé : un seul passage")
    if not ignored_by_git(PRIVATE):
        raise SystemExit("Sortie par nuit dans un chemin suivi par Git")
    dirty = uncommitted([*CODE, PLAN.relative_to(ROOT)])
    if dirty:
        raise SystemExit(f"Code ou plan non commités : {dirty}")
    manifest = json.loads((EMBEDDINGS / "manifest.json").read_text(encoding="utf-8"))
    script = ROOT / "scripts/extract_papagei_dreamt.py"
    if manifest["weights_sha256"] != WEIGHTS_SHA256 or manifest["script_sha256"] != file_sha256(script):
        raise SystemExit("Représentations faites avec un autre code ou d'autres poids")
    table = accelerest.previous_nights()
    for sid in table["sid"]:
        if file_sha256(EMBEDDINGS / f"{sid}.npz") != manifest["files"].get(str(sid)):
            raise SystemExit("Représentation absente ou modifiée")
    stored = [dict(np.load(EMBEDDINGS / f"{sid}.npz", allow_pickle=False)) for sid in table["sid"]]
    return table, stored, manifest, run_environment(ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    table, stored, manifest, environment = precheck()
    truth = table["ahi"] >= AHI_CUTOFF
    nights = [apnea_night(n) for n in stored]
    counts = {
        "nights": len(truth),
        "positive_15": int(truth.sum()),
        "patches": int(sum(len(n["valid"]) for n in stored)),
        "complete_patches": int(sum(n["valid"].sum() for n in stored)),
        "sleep_patches": int(sum(n["asleep"].sum() for n in nights)),
        "event_patches": int(sum((n["asleep"] & n["event"]).sum() for n in nights)),
    }
    print("Précontrôle réussi :", json.dumps(counts, ensure_ascii=False))
    if args.precheck_only:
        return
    state = {"plan_sha256": file_sha256(PLAN), "code_commit": environment["code_commit"]}
    with single_pass(MARKER, state, OUT):
        fold = two_folds(truth)
        result = accelerest.cross_detect(nights, truth, fold)
        score = result["score"][:, 0]
        judged = judge(truth, result["predicted"][:, 0])
        judged.pop("success_criterion")  # descriptif : pas de verdict
        main_reading = {
            **judged,
            "thresholds_by_fold": [t[0] for t in result["thresholds"]],
            "auc_pooled": float(roc_auc_score(truth, score)),
            "spearman_ahi": float(spearmanr(score, table["ahi"]).statistic),
            "versus_simple_rule": compare(truth, score, table["indice_sommeil"], fold),
            "versus_accelerest": compare(truth, score, accelerest_scores(table["sid"], fold), fold),
        }
        report = {
            "kind": "wrist_papagei_dreamt_exploratory",
            **state,
            "dataset": "DREAMT 2.2.0 (PhysioNet, DOI 10.13026/3f7y-2d80)",
            "weights_sha256": WEIGHTS_SHA256,
            "papagei_code_commit": manifest["papagei_code_commit"],
            "counts": counts,
            "patch_auc_by_fold": result["patch_auc_by_fold"],
            "apnea": main_reading,
            "staging": staging(stored, table["sid"], fold),
            "deployment_cost": deployment_cost(stored),
            "conclusion": reading(main_reading["versus_simple_rule"]["difference_ci95"]),
            "verdict": "descriptif, moins de 80 nuits par classe, nuits déjà lues",
            "environment": environment,
        }
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            PRIVATE, sid=table["sid"], ahi=table["ahi"], fold=fold, score=result["score"], predicted=result["predicted"]
        )
        report["private_sha256"] = file_sha256(PRIVATE)
        write_json_atomic(OUT, report)
    c = main_reading["versus_simple_rule"]
    print(f"AUC {fmt(c['auc_papagei'])} contre {fmt(c['auc_comparator'])} ; écart {c['difference']:+.3f}")
    print("IC 95 % :", [round(v, 3) for v in c["difference_ci95"]], ";", report["conclusion"])


if __name__ == "__main__":
    main()
