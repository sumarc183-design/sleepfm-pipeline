"""Stadification SleepFM contre OSF sur MESA (plan du 25 novembre 2026, validé par le tuteur).

Mêmes sondes et mêmes réglages que la comparaison PhysioNet 2018 (`compare_osf_sleepfm.py`) ;
seule la représentation change. Les deux embeddings viennent des mêmes fichiers MESA, donc des
mêmes fenêtres de 30 s.

- Critère principal : écart de κ OSF moins SleepFM, BiGRU, 5 classes, sur les 500 nuits de test de
  `configs/mesa_staging_split.json` ; IC à 95 % par bootstrap apparié par nuit (1 000 tirages,
  graine 42).
- Secondaires : logistique, 4 classes, F1 par stade, transfert des sondes apprises sur PhysioNet
  2018 sans réapprentissage, κ par catégorie d'IAH officiel `ahi_a0h3` (descriptif).

Un seul passage : un marqueur est écrit dans `results/nsrr_runs/` avant tout apprentissage, et un
second lancement est refusé. Les prédictions par fenêtre, dérivées de NSRR, vont dans `prive/`.

    python scripts/compare_staging_mesa.py --precheck-only
    python scripts/compare_staging_mesa.py
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from compare_osf_sleepfm import N_BOOT, PROBES, SEED, TO_FOUR, aligned, load_osf, scores  # noqa: E402

from run_baseline import load_cached_embeddings  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import epoch_stages, parse_nsrr_xml  # noqa: E402
from src.data.nsrr_cache import check_cache  # noqa: E402
from src.models.linear_probe import paired_bootstrap_diff, predict_labels, train_probe  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

PLAN = ROOT / "docs/plans/Plan stadification SleepFM OSF MESA 25-11.md"
SPLIT = ROOT / "configs/mesa_staging_split.json"
SPLIT_SHA256 = "74c9df5a6f0d115e48ad97682072996a7ff40a10d860e1a1a49ac1d02a296c14"
TEST_SIZE, TRAIN_SIZE = 500, 1556
MARKER = ROOT / "results/nsrr_runs/staging_mesa_25-11.json"
# Manifeste relu par le passage IAH MESA du 24-11 (prive/resultats/nsrr_ahi_mesa.json), audit du 27-11.
MANIFEST_SHA256 = "90dadc047016327beeff9c7639789fb361fad4d2e83d1b1af2535d1689d5fd4c"
OUT = ROOT / "results/staging_mesa.json"
PRIVATE = ROOT / "prive/resultats/staging_mesa_predictions.npz"
STAGE_INDEX = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}
MODELS = {"sleepfm": ("X_sleepfm", 1536), "osf": ("X_osf", 768)}
AHI_COLUMN = "ahi_a0h3"
AHI_EDGES = (5.0, 15.0, 30.0)
AHI_NAMES = ("<5", "5-15", "15-30", ">=30")


def load_split(path: Path = SPLIT, expected_sha: str = SPLIT_SHA256) -> dict:
    """Découpage préenregistré : empreinte, tailles et disjonction vérifiées."""
    if file_sha256(path) != expected_sha:
        raise SystemExit(f"{path} : empreinte différente du découpage préenregistré")
    split = json.loads(path.read_text(encoding="utf-8"))
    train, test = split["train"], split["test"]
    if len(test) != TEST_SIZE or len(train) != TRAIN_SIZE or set(train) & set(test):
        raise SystemExit("Découpage MESA : tailles inattendues ou nuits communes")
    if len(set(train)) != len(train) or len(set(test)) != len(test):
        raise SystemExit("Découpage MESA : nuit en double")
    return split


def night_labels(onsets: np.ndarray, parsed: dict) -> np.ndarray:
    """Stade de chaque fenêtre (0 à 4), -1 si l'époque n'est pas stadifiée."""
    position = onsets / 30.0
    index = np.rint(position).astype(int)
    if len(onsets) == 0 or np.abs(position - index).max() > 1e-6 or index.min() < 0:
        raise ValueError("Fenêtres hors de la grille de 30 s")
    stages = epoch_stages(parsed, int(index.max()) + 1)[index]
    return np.array([STAGE_INDEX.get(s, -1) for s in stages], dtype=np.int8)


def reading(ci95: list[float]) -> str:
    low, high = ci95
    return "OSF au-dessus" if low > 0 else "SleepFM au-dessus" if high < 0 else "aucune différence démontrée"


def ahi_category(values: np.ndarray) -> np.ndarray:
    """Catégorie d'IAH (0 à 3), -1 si la valeur manque."""
    category = np.digitize(values, AHI_EDGES)
    return np.where(np.isfinite(values), category, -1)


def mesa_labels(subjects: list[str], embeddings: Path, annotations: Path, pattern: str) -> tuple[dict, dict]:
    """Par nuit : masque des fenêtres stadifiées, stades, époques et débuts ; exclusions par motif."""
    labels, excluded = {}, {"no_scored_window": [], "unscored_windows": 0}
    for i, subject in enumerate(subjects, 1):
        with np.load(embeddings / f"{subject}.npz") as data:
            onsets, epochs = data["onset_s"], data["epoch_idx"]
        y = night_labels(onsets, parse_nsrr_xml(annotations / pattern.format(subject=subject)))
        keep = y >= 0
        excluded["unscored_windows"] += int((~keep).sum())
        if not keep.any():
            excluded["no_scored_window"].append(subject)
            continue
        labels[subject] = {"keep": keep, "y": y[keep], "epoch": epochs[keep], "onset": onsets[keep]}
        if i % 250 == 0:
            print(f"Stades : {i}/{len(subjects)} nuits", flush=True)
    return labels, excluded


def mesa_part(subjects: list[str], labels: dict, embeddings: Path, model: str) -> tuple:
    """Embeddings d'un modèle (float32, une seule copie) et groupes (sujet, époque, début)."""
    key, dim = MODELS[model]
    kept = [s for s in subjects if s in labels]
    total = sum(len(labels[s]["y"]) for s in kept)
    X = np.empty((total, dim), dtype=np.float32)
    offset = 0
    for subject in kept:
        with np.load(embeddings / f"{subject}.npz") as data:
            rows = data[key][labels[subject]["keep"]]
        if rows.shape[1] != dim or not np.isfinite(rows).all():
            raise SystemExit(f"{subject} : embeddings {model} invalides")
        X[offset : offset + len(rows)] = rows
        offset += len(rows)
    y = np.concatenate([labels[s]["y"] for s in kept]).astype(np.int64)
    groups = (
        np.concatenate([np.full(len(labels[s]["y"]), s) for s in kept]),
        np.concatenate([labels[s]["epoch"] for s in kept]),
        np.concatenate([labels[s]["onset"] for s in kept]).astype(float),
    )
    return X, y, groups


def physionet_train(sleepfm_dir: Path, osf_dir: Path, split_file: Path) -> dict:
    """Nuits d'apprentissage PhysioNet 2018, alignées entre les deux modèles comme le 10 novembre."""
    subjects = json.loads(split_file.read_text(encoding="utf-8"))["train"]
    Xs, ys, gs = load_cached_embeddings(sleepfm_dir, subjects)
    Xo, yo, go = load_osf(osf_dir, subjects)
    rows_s, rows_o = aligned(gs, go, ys, yo)
    pick = lambda g, r: tuple(part[r] for part in g)  # noqa: E731
    return {
        "sleepfm": (Xs[rows_s], ys[rows_s], pick(gs, rows_s)),
        "osf": (Xo[rows_o], yo[rows_o], pick(go, rows_o)),
    }


def official_ahi(csv_path: Path, subjects: np.ndarray) -> np.ndarray:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = {int(r["mesaid"]): r for r in csv.DictReader(handle)}
    values = []
    for subject in subjects:
        text = rows.get(int(str(subject).rsplit("-", 1)[1]), {}).get(AHI_COLUMN, "").strip()
        values.append(float(text) if text else np.nan)
    return np.asarray(values)


def kappa_by_category(y: np.ndarray, predictions: dict, subjects: np.ndarray, category_by_night: dict) -> dict:
    window_category = np.array([category_by_night[s] for s in subjects])
    out = {}
    for code, name in enumerate(AHI_NAMES):
        rows = window_category == code
        out[name] = {"nights": int(sum(1 for c in category_by_night.values() if c == code))}
        if rows.any():
            for label, pred in predictions.items():
                out[name][label] = float(cohen_kappa_score(y[rows], pred[rows]))
    out["missing_ahi_nights"] = int(sum(1 for c in category_by_night.values() if c < 0))
    return out


def precheck(args) -> dict:
    split = load_split()
    if not PLAN.exists():
        raise SystemExit("Plan absent")
    subjects = split["train"] + split["test"]
    missing = [
        s
        for s in subjects
        if not (args.embeddings / f"{s}.npz").exists()
        or not (args.annotations_dir / args.xml_pattern.format(subject=s)).exists()
    ]
    if missing:
        raise SystemExit(f"{len(missing)} nuit(s) sans embeddings ou sans XML, ex. {missing[:3]}")
    # Audit du 27-11 : la présence ne suffit pas, chaque entrée est relue avant le marqueur.
    manifest = args.embeddings / "manifest.json"
    if not manifest.exists() or file_sha256(manifest) != MANIFEST_SHA256:
        raise SystemExit("Manifeste des embeddings absent ou différent de celui du passage IAH MESA")
    unreadable = []
    for i, subject in enumerate(subjects, 1):
        try:
            check_cache(args.embeddings, subject, tuple(MODELS))  # fiche, empreinte et matrices
            parse_nsrr_xml(args.annotations_dir / args.xml_pattern.format(subject=subject))
        except Exception:  # NPZ, fiche ou XML illisible : le motif détaillé se retrouve en relisant la nuit
            unreadable.append(subject)
        if i % 250 == 0:
            print(f"Précontrôle : {i}/{len(subjects)} nuits relues", flush=True)
    if unreadable:
        raise SystemExit(f"{len(unreadable)} nuit(s) illisibles (NPZ, fiche ou XML), ex. {unreadable[:3]}")
    with args.official_csv.open(newline="", encoding="utf-8") as handle:
        if AHI_COLUMN not in (csv.DictReader(handle).fieldnames or []):
            raise SystemExit(f"Colonne {AHI_COLUMN} absente du CSV officiel")
    try:
        test_ahi = official_ahi(args.official_csv, np.asarray(split["test"]))
    except (KeyError, ValueError) as exc:
        raise SystemExit(f"CSV officiel illisible : {type(exc).__name__}") from exc
    if not np.isfinite(test_ahi).any():
        raise SystemExit(f"Aucune valeur {AHI_COLUMN} pour les nuits de test")
    try:
        physionet = json.loads(args.physionet_split.read_text(encoding="utf-8"))["train"]
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"Découpage PhysioNet illisible : {args.physionet_split}") from exc
    for directory in (args.physionet_sleepfm_dir, args.physionet_osf_dir):
        absent = [s for s in physionet if not (directory / f"{s}.npz").exists()]
        if not directory.is_dir() or absent:
            raise SystemExit(f"{directory} : {len(absent)} nuit(s) d'apprentissage PhysioNet absentes")
    if MARKER.exists():
        raise SystemExit(f"Passage déjà fait ou commencé : {MARKER}")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        raise SystemExit("Code non commité : le passage unique doit tourner sur un commit")
    return {"split": split, "environment": environment}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/nsrr_mesa")
    parser.add_argument("--annotations-dir", type=Path, default=ROOT / "data/nsrr/mesa/annotations-events-nsrr")
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument(
        "--official-csv", type=Path, default=ROOT / "data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv"
    )
    parser.add_argument("--physionet-sleepfm-dir", type=Path, default=ROOT / "embeddings/physionet2018_v2")
    parser.add_argument("--physionet-osf-dir", type=Path, default=ROOT / "embeddings/physionet2018_osf")
    parser.add_argument("--physionet-split", type=Path, default=ROOT / "configs/split_physionet2018.json")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()

    checked = precheck(args)
    print("Précontrôle réussi : découpage, fichiers, CSV, code commité, aucun passage antérieur.")
    if args.precheck_only:
        return
    split = checked["split"]
    marker = {
        "state": "started",
        "plan_sha256": file_sha256(PLAN),
        "split_sha256": SPLIT_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    # Création exclusive : deux lancements simultanés ne peuvent pas tous deux franchir le marqueur.
    MARKER.parent.mkdir(parents=True, exist_ok=True)
    with MARKER.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(marker, handle)
    try:
        run(args, split, marker, checked["environment"])
    except BaseException as error:
        # Le registre ne garde que le type d'erreur, jamais un identifiant de nuit.
        write_json_atomic(MARKER, {**marker, "state": "failed", "error_type": type(error).__name__})
        raise


def run(args, split: dict, marker: dict, environment: dict) -> None:
    labels, excluded = mesa_labels(
        split["train"] + split["test"], args.embeddings, args.annotations_dir, args.xml_pattern
    )
    predictions, models, y_test, g_test = {}, {}, None, None
    for model in MODELS:
        # Mémoire : un seul bloc d'embeddings à la fois (SleepFM, apprentissage MESA : environ 11 Go).
        X_train, y_train, g_train = mesa_part(split["train"], labels, args.embeddings, model)
        fitted = {probe: train_probe(probe, X_train, y_train, seed=SEED, groups=g_train) for probe in PROBES}
        del X_train, y_train, g_train
        gc.collect()
        X_test, y_model, g_model = mesa_part(split["test"], labels, args.embeddings, model)
        if y_test is None:
            y_test, g_test = y_model, g_model
        elif not (np.array_equal(y_test, y_model) and np.array_equal(g_test[1], g_model[1])):
            raise SystemExit("Fenêtres de test différentes entre les deux modèles")
        for probe in PROBES:
            predictions[f"{model}/{probe}"] = predict_labels(fitted[probe], X_test, g_test)
        del fitted
        Xp, yp, gp = physionet_train(args.physionet_sleepfm_dir, args.physionet_osf_dir, args.physionet_split)[model]
        for probe in PROBES:
            transferred = train_probe(probe, Xp, yp, seed=SEED, groups=gp)
            predictions[f"{model}/{probe}/physionet"] = predict_labels(transferred, X_test, g_test)
            del transferred
        del Xp, yp, gp, X_test
        gc.collect()
        for probe in PROBES:
            for label in (f"{model}/{probe}", f"{model}/{probe}/physionet"):
                models[label] = scores(y_test, predictions[label])
                print(f"{label:28s} κ {models[label]['cohen_kappa']:.3f}", flush=True)

    subjects_test = g_test[0]
    differences = {}
    for suffix in ("", "/physionet"):
        for probe in PROBES:
            a, b = predictions[f"sleepfm/{probe}{suffix}"], predictions[f"osf/{probe}{suffix}"]
            differences[f"{probe}{suffix}"] = {
                "five_classes": paired_bootstrap_diff(y_test, a, b, subjects_test, n_boot=N_BOOT, seed=SEED),
                "four_classes": paired_bootstrap_diff(
                    TO_FOUR[y_test], TO_FOUR[a], TO_FOUR[b], subjects_test, n_boot=N_BOOT, seed=SEED
                ),
            }
    primary = differences["sequence"]["five_classes"]["cohen_kappa"]

    test_nights = sorted(set(subjects_test.tolist()))
    ahi = official_ahi(args.official_csv, np.array(test_nights))
    categories = dict(zip(test_nights, ahi_category(ahi).tolist(), strict=True))
    subgroups = kappa_by_category(
        y_test, {k: v for k, v in predictions.items() if k.endswith("sequence")}, subjects_test, categories
    )

    report = {
        "kind": "comparaison SleepFM / OSF, stadification, MESA (plan du 25-11, passage unique)",
        "plan_sha256": marker["plan_sha256"],
        "split_sha256": SPLIT_SHA256,
        "nights": {
            "train": len(split["train"]) - sum(s in split["train"] for s in excluded["no_scored_window"]),
            "test": len(test_nights),
        },
        "test_windows": int(len(y_test)),
        "excluded": {
            "nights_without_scored_window": len(excluded["no_scored_window"]),
            "unscored_windows": excluded["unscored_windows"],
        },
        "caveat": "fenêtres non stadifiées retirées avant les sondes ; stades R&K, 3 et 4 regroupés en N3",
        "models": models,
        "difference_osf_minus_sleepfm": differences,
        "primary": {"kappa_osf_minus_sleepfm_bigru_5_classes": primary, "reading": reading(primary["ci95"])},
        "kappa_by_ahi_a0h3_bigru": subgroups,
        "mesa_manifest": json.loads((args.embeddings / "manifest.json").read_text(encoding="utf-8")),
        "environment": environment,
    }
    write_json_atomic(OUT, report)
    PRIVATE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        PRIVATE,
        y=y_test,
        subjects=subjects_test,
        epochs=g_test[1],
        **{k.replace("/", "__"): v for k, v in predictions.items()},
    )
    write_json_atomic(MARKER, {**marker, "state": "completed", "report_sha256": file_sha256(OUT)})
    low, high = primary["ci95"]
    print(f"Critère principal, BiGRU 5 classes, κ OSF − SleepFM : {primary['diff']:+.3f} [{low:+.3f} ; {high:+.3f}]")
    print(f"Lecture : {reading(primary['ci95'])}")
    print(f"Résultats : {OUT}")


if __name__ == "__main__":
    main()
