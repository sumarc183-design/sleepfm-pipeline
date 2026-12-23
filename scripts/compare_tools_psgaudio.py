"""Valeur ajoutée face aux outils existants : stadification sur PSG-Audio (Athènes), un seul passage.

Notre méthode (OSF + sonde BiGRU) est adaptée avec 10 à 184 nuits du centre, puis comparée sur 100 patients
de test à U-Sleep, à l'ensemble SLEEPYLAND et à YASA utilisés tels quels. Deux témoins sont réappris sur les
mêmes nuits : YASA (ses caractéristiques, son classifieur) et SLEEPYLAND (ses sorties, notre sonde).
Plan : docs/plans/Plan valeur ajoutée stadification outils existants 17-12.md.

    python scripts/compare_tools_psgaudio.py --precheck-only   # aucun score
    python scripts/compare_tools_psgaudio.py                   # passage unique, après le gel du plan
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_osf_sleepfm import SEED, scores
from scripts.compare_staging_mesa import night_labels
from scripts.staging_learning_curve_mesa import draw_nights
from src.data.cache_contract import file_sha256, write_json_atomic
from src.data.nsrr_cache import check_cache
from src.data.psg_audio_annotations import _child, _tag, parse_rml
from src.data.tool_predictions import SLEEPYLAND_MODELS, TOOLS, night_probabilities, window_index
from src.models.linear_probe import predict_labels, train_probe
from src.models.paired_draws import paired_draws_diff
from src.models.probe_export import run_environment
from src.single_pass import MARKER_DIR, single_pass, uncommitted

PLAN = ROOT / "docs/plans/Plan valeur ajoutée stadification outils existants 17-12.md"
FREEZE_HEADING = "\n## Gel du plan"
MARKER = MARKER_DIR / "outils_psgaudio_17-12.json"
OUT = ROOT / "results/tools_comparison_psgaudio.json"
PRIVATE = ROOT / "prive/resultats/tools_comparison_psgaudio.npz"
TEST_NIGHTS = 100
SIZES = {10: (1, 2, 3, 4, 5), 25: (1, 2, 3, 4, 5), 50: (1, 2, 3, 4, 5), 100: (1, 2, 3, 4, 5), 184: (1,)}
PRIMARY_SIZE = 100
MARGIN = 0.02
N_BOOT = 1000
CANDIDATE = "osf"
CONTROLS = ("yasa_readapte", "sleepyland_readapte")
ADAPTED_FROM = {"yasa_readapte": "yasa", "sleepyland_readapte": "sleepyland_ensemble"}  # témoin -> outil d'origine
# Réglages du classifieur publié avec YASA 0.8.1 (clf_eeg+eog+emg_lgb_0.5.0), stades W N1 N2 N3 REM.
YASA_CLASSIFIER = {"n_estimators": 400, "max_depth": 5, "num_leaves": 90, "colsample_bytree": 0.5}
YASA_CLASS_WEIGHT = {0: 1.0, 1: 2.2, 2: 1.0, 3: 1.2, 4: 1.4}


def split_subjects(subjects: list[str], n_test: int = TEST_NIGHTS, seed: int = SEED) -> dict[str, list[str]]:
    """Découpage par patient (une nuit chacun), sur les identifiants triés : ne dépend d'aucun signal ni stade."""
    if len(set(subjects)) != len(subjects) or not 0 < n_test < len(subjects):
        raise ValueError("Liste de patients invalide")
    test = set(draw_nights(subjects, n_test, seed))
    return {"test": sorted(test), "adaptation": sorted(set(subjects) - test)}


def split_sha256(split: dict[str, list[str]]) -> str:
    return hashlib.sha256(json.dumps(split, sort_keys=True).encode("utf-8")).hexdigest()


def read_stages(source) -> dict:
    """Stades des médecins ; la dernière époque, coupée par la fin de la session, est retirée (ajout du 23-12).

    Seul le dernier stade, s'il finit avec la session, est raccourci à l'époque entière ; tout autre décalage
    reste refusé par la lecture par époque.
    """
    parsed = parse_rml(source)
    stages = list(parsed["stages"])
    if stages:
        start, duration, stage = stages[-1]
        if abs(start + duration - parsed["recording_end_s"]) < 1e-6:
            whole = np.floor(duration / 30.0 + 1e-6) * 30.0
            stages[-1:] = [(start, float(whole), stage)] if whole > 0 else []
    return parsed | {"stages": stages}


def machine_rml(raw: bytes) -> bytes:
    """Même fichier, la notation automatique à la place de celle des médecins (description seulement)."""
    root = ET.fromstring(raw.decode("utf-8-sig").encode())
    staging = _child(root, "ScoringData", "StagingData")
    user, machine = _child(staging, "UserStaging"), _child(staging, "MachineStaging")
    if not any(_tag(e) == "Stage" for e in machine.iter()):
        raise ValueError("Notation automatique vide")
    machine.tag = user.tag
    staging.remove(user)
    return ET.tostring(root)


def load_night(args, subject: str) -> dict:
    """Entrées d'une nuit, sans stade : représentations OSF, sorties des outils, caractéristiques de YASA."""
    with np.load(args.embeddings / f"{subject}.npz") as stored:
        onsets, epochs, osf = stored["onset_s"], stored["epoch_idx"], stored["X_osf"].astype(np.float32)
    probabilities = night_probabilities(args.tools, subject)
    index = window_index(onsets, len(probabilities["yasa"]))
    with np.load(args.tools / "sleepyland" / f"{subject}.npz") as stored:
        outputs = np.concatenate([stored[m][index] for m in SLEEPYLAND_MODELS], axis=1)
    with np.load(args.tools / "yasa" / f"{subject}.npz") as stored:
        features, names = stored["features"][index], stored["feature_names"].tolist()
    return {
        "onset": onsets,
        "epoch": epochs,
        "feature_names": names,
        "tools": {tool: p[index].argmax(axis=1) for tool, p in probabilities.items()},
        "inputs": {
            CANDIDATE: osf,
            "yasa_readapte": features.astype(np.float32),
            "sleepyland_readapte": np.log(np.clip(outputs, 1e-6, 1.0)).astype(np.float32),
        },
    }


def assemble(nights: dict[str, dict], labels: dict[str, np.ndarray], subjects: list[str], method: str) -> tuple:
    """Fenêtres stadifiées des nuits demandées : entrées, stades, (patient, époque, début)."""
    kept = [(s, labels[s] >= 0) for s in subjects if (labels[s] >= 0).any()]
    X = np.concatenate([nights[s]["inputs"][method][keep] for s, keep in kept])
    y = np.concatenate([labels[s][keep] for s, keep in kept]).astype(np.int64)
    groups = (
        np.concatenate([np.full(int(keep.sum()), s) for s, keep in kept]),
        np.concatenate([nights[s]["epoch"][keep] for s, keep in kept]),
        np.concatenate([nights[s]["onset"][keep] for s, keep in kept]).astype(float),
    )
    return X, y, groups


def fit_yasa_classifier(X: np.ndarray, y: np.ndarray):
    from lightgbm import LGBMClassifier  # import paresseux : sert seulement à ce témoin

    weights = {c: w for c, w in YASA_CLASS_WEIGHT.items() if (y == c).any()}
    return LGBMClassifier(**YASA_CLASSIFIER, class_weight=weights, random_state=SEED, verbose=-1).fit(X, y)


def private_output_blocker(private: Path, public: list[Path]) -> str | None:
    """Stades, sujets et prédictions par époque : seulement dans `prive/`, ignoré par Git, jamais écrasés."""
    path = Path(private).resolve()
    if path.suffix != ".npz":
        return f"sortie privée sans suffixe .npz : {private}"
    if not path.is_relative_to((ROOT / "prive").resolve()):
        return f"sortie privée hors de prive/ : {private}"
    if path in {Path(p).resolve() for p in public}:
        return "sortie privée confondue avec le rapport ou le marqueur"
    if path.exists():
        return f"sortie privée déjà présente : {private}"
    try:
        ignored = (
            subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=ROOT, capture_output=True).returncode == 0
        )
    except OSError:
        ignored = False
    return None if ignored else f"sortie privée non ignorée par Git : {private}"


def yasa_control_blocker() -> str | None:
    """Apprentissage fictif du témoin YASA, à faire au précontrôle : rien ne doit manquer après le marqueur."""
    rng = np.random.default_rng(0)
    y = np.repeat(np.arange(5), 20)
    try:
        fit_yasa_classifier(rng.standard_normal((y.size, 3)) + y[:, None], y).predict(np.zeros((1, 3)))
    except Exception as error:  # noqa: BLE001 : toute erreur bloque le passage
        return f"témoin YASA inutilisable : {type(error).__name__} {error}"
    return None


def fit_predict(method: str, train: tuple, test: tuple) -> np.ndarray:
    X, y, groups = train
    if method == "yasa_readapte":
        return np.asarray(fit_yasa_classifier(X, y).predict(test[0]), dtype=np.int64)
    return predict_labels(train_probe("sequence", X, y, seed=SEED, groups=groups), test[0], test[2])


def verdict(gaps: dict[str, dict]) -> str:
    """Lecture fixée dans le plan, sur les écarts de κ à 100 nuits face aux trois outils non adaptés."""
    if set(gaps) != set(TOOLS):
        raise ValueError("Les trois outils sont nécessaires au verdict")
    lows = [g["ci95"][0] for g in gaps.values()]
    if min(lows) > 0:
        if min(g["diff"] for g in gaps.values()) >= MARGIN:
            return "supérieur aux outils ouverts testés, après adaptation, dans ce centre"
        return "supérieur, mais gain trop faible pour compter en pratique"
    # « Meilleur outil » : celui qui laisse le plus petit écart.
    best = min(gaps.values(), key=lambda g: g["diff"])
    return "aussi précis, à 0,02 près" if best["ci95"][0] >= -MARGIN else "aucune supériorité démontrée"


def sleep_minutes_error(y: np.ndarray, predicted: np.ndarray, subjects: np.ndarray) -> float:
    """Erreur absolue moyenne par nuit sur la durée de sommeil des fenêtres notées, en minutes."""
    errors = [abs(int((y[r] > 0).sum()) - int((predicted[r] > 0).sum())) / 2 for r in _rows(subjects)]
    return float(np.mean(errors))


def _rows(subjects: np.ndarray) -> list[np.ndarray]:
    return [np.flatnonzero(subjects == s) for s in np.unique(subjects)]


def evaluate(y: np.ndarray, subjects: np.ndarray, tools: dict, fitted: dict, n_boot: int = N_BOOT) -> dict:
    """`fitted[méthode][taille]` : une prédiction par tirage, mêmes nuits d'adaptation pour toutes les méthodes."""

    def describe(predictions: list[np.ndarray]) -> dict:
        measured = [scores(y, p) for p in predictions]
        return {
            "cohen_kappa": [m["cohen_kappa"] for m in measured],
            "macro_f1": [m["macro_f1"] for m in measured],
            "f1_by_stage": {
                s: float(np.mean([m["f1_by_stage"][s] for m in measured])) for s in measured[0]["f1_by_stage"]
            },
            "sleep_minutes_error": float(np.mean([sleep_minutes_error(y, p, subjects) for p in predictions])),
        }

    def gap(a: list[np.ndarray], b: list[np.ndarray]) -> dict:
        return paired_draws_diff(y, a, b, subjects, n_boot=n_boot, seed=SEED)

    by_size = {}
    for size, draws in fitted[CANDIDATE].items():
        by_size[str(size)] = {
            "methods": {method: describe(fitted[method][size]) for method in fitted},
            "osf_minus_tools": {tool: gap(draws, [p]) for tool, p in tools.items()},
            "osf_minus_controls": {c: gap(draws, fitted[c][size]) for c in fitted if c != CANDIDATE},
            # Gain de l'adaptation seule : même outil réappris avec les nuits du centre, contre lui-même tel quel.
            "adaptation_gain": {
                c: gap(fitted[c][size], [tools[ADAPTED_FROM[c]]]) for c in fitted if ADAPTED_FROM.get(c) in tools
            },
        }
    primary = {t: g["cohen_kappa"] for t, g in by_size[str(PRIMARY_SIZE)]["osf_minus_tools"].items()}
    best_gap = {
        size: min(g["cohen_kappa"]["diff"] for g in r["osf_minus_tools"].values()) for size, r in by_size.items()
    }
    return {
        "tools": {tool: describe([p]) for tool, p in tools.items()},
        "by_size": by_size,
        "primary": {"nights": PRIMARY_SIZE, "kappa_gap": primary, "reading": verdict(primary)},
        "annotation_cost": {  # descriptif : écart moyen, sans intervalle
            "equal_within_margin": next((int(s) for s in by_size if best_gap[s] >= -MARGIN), None),
            "above_best_tool": next((int(s) for s in by_size if best_gap[s] > 0), None),
        },
    }


def seconds_summary(values) -> dict | None:
    """Médiane et étendue en secondes ; None si rien n'a été mesuré."""
    values = np.asarray(list(values), float)
    if not values.size:
        return None
    return {
        "median": round(float(np.median(values)), 1),
        "min": round(float(values.min()), 1),
        "max": round(float(values.max()), 1),
    }


def tool_seconds(tools_dir: Path, subjects: list[str]) -> dict:
    """Temps de calcul par nuit de YASA et de SLEEPYLAND (9 modèles), enregistrés par leurs scripts sur ce PC."""
    out = {}
    for tool in ("yasa", "sleepyland"):
        values = []
        for subject in subjects:
            with np.load(tools_dir / tool / f"{subject}.npz") as stored:
                if "seconds" in stored.files:
                    values.append(float(stored["seconds"]))
        out[tool] = seconds_summary(values)
    return out


def night_counts(tools_dir: Path, embedded: list[str], used: list[str]) -> dict:
    """Nuits à chaque étape et motifs de refus, publiés même s'il n'y en a aucun."""
    manifest = json.loads((tools_dir / "nuits.json").read_text(encoding="utf-8"))
    return {
        "exported": len(manifest["nuits"]),
        "refused_at_export": dict(sorted(manifest.get("refus", {}).items())),
        "with_representations": len(embedded),
        "used": len(used),
    }


def compute_report(tools_dir: Path, subjects: list[str], fit_seconds: dict) -> dict:
    """Temps sur ce PC sans carte graphique : outils par nuit, sonde par apprentissage (adaptation et prédiction)."""
    return {
        "per_night": tool_seconds(tools_dir, subjects),
        "probe_per_fit": {m: {str(n): seconds_summary(v) for n, v in d.items()} for m, d in fit_seconds.items()},
        "osf_representations": "calculées avant le passage ; durée par nuit non enregistrée",
    }


def freeze_blocker(text: str, sha: str) -> str | None:
    """Section « ## Gel du plan » exacte et unique, qui contient l'empreinte une seule fois, et nulle part ailleurs."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == FREEZE_HEADING.strip()]
    if len(starts) != 1:
        return "plan non gelé (section « Gel du plan » absente ou en double)"
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    if "\n".join(lines[starts[0] : end]).count(sha) != 1 or text.count(sha) != 1:
        return f"empreinte du découpage absente de la section « Gel du plan », ou présente ailleurs : {sha}"
    return None


def precheck(args) -> dict:
    """Vérifie tout ce qui peut l'être sans calculer un score ; les stades ne sont lus qu'une fois le gel vérifié."""
    text = PLAN.read_text(encoding="utf-8") if PLAN.exists() else ""
    subjects = sorted(p.stem for p in args.embeddings.glob("*.npz"))
    split = split_subjects(subjects)
    sha = split_sha256(split)
    frozen = freeze_blocker(text, sha)
    names, problems = None, []
    for subject in subjects:
        try:
            check_cache(args.embeddings, subject, ("sleepfm", "osf"))
            night = load_night(args, subject)
            if frozen is None:  # avant le gel, aucune annotation n'est ouverte
                labels = night_labels(night["onset"], read_stages(args.annotations / f"{subject}.rml"))
                if not (labels >= 0).any():
                    raise ValueError("aucune fenêtre stadifiée")
            names = names or night["feature_names"]
            if names != night["feature_names"]:
                raise ValueError("caractéristiques de YASA différentes d'une nuit à l'autre")
        except (OSError, ValueError, KeyError) as error:
            problems.append(f"{subject} : {type(error).__name__} {error}")
    if problems:
        raise SystemExit(f"{len(problems)} nuit(s) inutilisable(s) :\n" + "\n".join(problems[:5]))
    blockers = [frozen] if frozen else []
    if uncommitted([PLAN]):
        blockers.append("plan non commité")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        blockers.append("code non commité")
    if MARKER.exists() or args.out.exists():
        blockers.append("passage déjà fait ou commencé")
    for blocker in (yasa_control_blocker(), private_output_blocker(args.private, [args.out, MARKER])):
        if blocker:
            blockers.append(blocker)
    return {"split": split, "split_sha256": sha, "environment": environment, "blockers": blockers}


def machine_summary(args, subjects: list[str], nights: dict, labels: dict) -> dict:
    """Notation automatique du logiciel d'acquisition : description à part, jamais dans le verdict."""
    y, predicted, identical, read = [], [], 0, 0
    for subject in subjects:
        try:
            machine = night_labels(
                nights[subject]["onset"], read_stages(machine_rml((args.annotations / f"{subject}.rml").read_bytes()))
            )
        except ValueError:
            continue
        both = (labels[subject] >= 0) & (machine >= 0)
        if both.any():
            read += 1
            identical += bool((labels[subject][both] == machine[both]).all())
            y.append(labels[subject][both])
            predicted.append(machine[both])
    share = identical / read if read else None
    usable = read > 0 and share <= 0.10
    summary = {"nights": read, "identical_share": share, "kept": usable}
    return summary | (scores(np.concatenate(y).astype(int), np.concatenate(predicted).astype(int)) if usable else {})


def run(args, checked: dict) -> dict:
    split = checked["split"]
    subjects = split["adaptation"] + split["test"]
    nights = {s: load_night(args, s) for s in subjects}
    labels = {s: night_labels(nights[s]["onset"], read_stages(args.annotations / f"{s}.rml")) for s in subjects}
    tests = {method: assemble(nights, labels, split["test"], method) for method in (CANDIDATE, *CONTROLS)}
    _, y, groups = tests[CANDIDATE]
    keep = {s: labels[s] >= 0 for s in split["test"]}
    tools = {t: np.concatenate([nights[s]["tools"][t][keep[s]] for s in split["test"]]) for t in TOOLS}
    fitted = {method: {size: [] for size in SIZES} for method in (CANDIDATE, *CONTROLS)}
    fit_seconds = {method: {size: [] for size in SIZES} for method in fitted}
    began = time.perf_counter()
    for size, seeds in SIZES.items():
        for seed in seeds:
            drawn = draw_nights(split["adaptation"], size, seed)
            for method in fitted:
                start = time.perf_counter()
                fitted[method][size].append(fit_predict(method, assemble(nights, labels, drawn, method), tests[method]))
                fit_seconds[method][size].append(time.perf_counter() - start)
        print(f"{size} nuits : terminé ({(time.perf_counter() - began) / 60:.0f} min)", flush=True)
    args.private.parent.mkdir(parents=True, exist_ok=True)
    flat = {f"{m}_{size}_{i}": p for m, d in fitted.items() for size, ps in d.items() for i, p in enumerate(ps, 1)}
    np.savez_compressed(args.private, y=y, subject=groups[0], epoch=groups[1], **tools, **flat)
    report = {
        "kind": "tools_comparison_psgaudio",
        "plan_sha256": file_sha256(PLAN),
        "split_sha256": checked["split_sha256"],
        "nights": {"adaptation": len(split["adaptation"]), "test": len(split["test"])},
        "night_counts": night_counts(args.tools, sorted(p.stem for p in args.embeddings.glob("*.npz")), subjects),
        "compute_seconds": compute_report(args.tools, subjects, fit_seconds),
        "test_windows": int(len(y)),
        "draws": {str(size): len(seeds) for size, seeds in SIZES.items()},
        "margin": MARGIN,
        **evaluate(y, groups[0], tools, fitted),
        "machine_staging": machine_summary(args, split["test"], nights, labels),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/psgaudio_v2")
    parser.add_argument("--annotations", type=Path, default=ROOT / "data/raw/psg_audio")
    parser.add_argument("--tools", type=Path, default=ROOT / "data/outils/psgaudio")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--private", type=Path, default=PRIVATE)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    print(f"Découpage : {len(checked['split']['adaptation'])} + {len(checked['split']['test'])} patients,")
    print(f"empreinte {checked['split_sha256']}")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun score calculé.")
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(PLAN),
        "split_sha256": checked["split_sha256"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, args.out):
        report = run(args, checked)
    print(report["primary"]["reading"])


if __name__ == "__main__":
    main()
