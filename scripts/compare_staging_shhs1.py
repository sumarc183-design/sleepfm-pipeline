"""Stadification SleepFM contre OSF sur SHHS-1 (plan du 3 décembre 2026).

Mêmes sondes, mêmes réglages et même lecture que sur MESA (`compare_staging_mesa.py`, dont les
fonctions sont reprises) ; seule la cohorte change. Les deux embeddings viennent des mêmes fichiers
SHHS-1, donc des mêmes fenêtres de 30 s.

- Découpage : les deux listes déjà figées, sans nouveau tirage. Apprentissage = nuits extraites de
  `configs/nsrr_shhs1_sample1600.json` (1 350) ; test = nuits extraites de
  `configs/nsrr_shhs1_eval800.json` (679).
- Critère principal : écart de κ OSF moins SleepFM, BiGRU, 5 classes, sur les 679 nuits de test ;
  IC à 95 % par bootstrap apparié par nuit (1 000 tirages, graine 42).
- Secondaires : logistique, 4 classes, F1 par stade ; transfert MESA → SHHS-1 (BiGRU réappris sur les
  1 556 nuits MESA, contrôle de reproduction sur le test MESA, perte lue sous 0,02) ; transfert
  PhysioNet → SHHS-1 ; κ par catégorie d'IAH officiel `ahi_a0h3` (descriptif).

Un seul passage : un marqueur est écrit dans `results/nsrr_runs/` avant tout apprentissage, et un
second lancement est refusé. Les prédictions par fenêtre, dérivées de NSRR, vont dans `prive/`.

    python scripts/compare_staging_shhs1.py --precheck-only
    python scripts/compare_staging_shhs1.py
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import compare_staging_mesa as cs  # noqa: E402
from compare_osf_sleepfm import N_BOOT, PROBES, SEED, TO_FOUR, scores  # noqa: E402

from scripts.embed_nsrr import subject_list  # noqa: E402
from scripts.evaluate_nsrr_ahi import constant_channels  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.data.nsrr_annotations import parse_nsrr_xml  # noqa: E402
from src.data.nsrr_cache import check_cache  # noqa: E402
from src.models.linear_probe import paired_bootstrap_diff, predict_labels, train_probe  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402

PLAN = ROOT / "docs/plans/Plan stadification SleepFM OSF SHHS-1 03-12.md"
TRAIN_LIST = ROOT / "configs/nsrr_shhs1_sample1600.json"
TRAIN_LIST_SHA256 = "869822fd7566b04a67f910d9036eef5e78183c715e3fc6ec684c12dab2cc5aa4"
TEST_LIST = ROOT / "configs/nsrr_shhs1_eval800.json"
TEST_LIST_SHA256 = "b2338711ff609c14df0aeb00698dd3c1b3f8732fb085e51fd63d8d39b94abcbf"
TRAIN_SIZE, TEST_SIZE = 1350, 679
# Manifeste après la dernière fusion des parties (2 décembre) ; aucune extraction SHHS-1 n'est prévue.
MANIFEST_SHA256 = "ed2640657ab51ff044d0ce9d5a626610e4137eff85b9279be365fb5e957d83f9"
MESA_RESULT = ROOT / "results/staging_mesa.json"
REPRODUCTION_TOLERANCE = 0.001  # κ du test MESA à retrouver avant de lire le transfert
TRANSFER_LOSS = 0.02  # seuil de la courbe d'apprentissage du 27 novembre
MARKER = ROOT / "results/nsrr_runs/staging_shhs1_03-12.json"
OUT = ROOT / "results/staging_shhs1.json"
PRIVATE = ROOT / "prive/resultats/staging_shhs1_predictions.npz"
MODELS = cs.MODELS
BIGRU = "sequence"


def extracted(path: Path, expected_sha: str, embeddings: Path) -> list[str]:
    """Nuits d'une liste figée qui ont des embeddings, dans l'ordre de la liste."""
    if file_sha256(path) != expected_sha:
        raise SystemExit(f"{path} : empreinte différente de la liste figée")
    subjects, _ = subject_list(path, "shhs1")
    return [s for s in subjects if (embeddings / f"{s}.npz").exists() and (embeddings / f"{s}.json").exists()]


def load_split(embeddings: Path) -> dict:
    """Découpage tiré des listes figées : tailles attendues et disjonction vérifiées."""
    train = extracted(TRAIN_LIST, TRAIN_LIST_SHA256, embeddings)
    test = extracted(TEST_LIST, TEST_LIST_SHA256, embeddings)
    if len(train) != TRAIN_SIZE or len(test) != TEST_SIZE:
        raise SystemExit(f"Découpage SHHS-1 : {len(train)} + {len(test)} nuits, {TRAIN_SIZE} + {TEST_SIZE} attendues")
    if set(train) & set(test):
        raise SystemExit("Découpage SHHS-1 : nuits communes à l'apprentissage et au test")
    return {"train": train, "test": test}


def official_ahi(csv_path: Path, subjects: np.ndarray) -> np.ndarray:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = {int(r["nsrrid"]): r for r in csv.DictReader(handle)}
    values = []
    for subject in subjects:
        text = rows.get(int(str(subject).rsplit("-", 1)[1]), {}).get(cs.AHI_COLUMN, "").strip()
        values.append(float(text) if text else np.nan)
    return np.asarray(values)


def mesa_reference() -> dict:
    """κ BiGRU du test MESA publié le 26 novembre, par modèle."""
    models = json.loads(MESA_RESULT.read_text(encoding="utf-8"))["models"]
    return {model: float(models[f"{model}/{BIGRU}"]["cohen_kappa"]) for model in MODELS}


def transfer_reading(loss: dict, reproduced: bool) -> str:
    """Lecture fixée avant : perte (κ SHHS-1 − κ MESA appliquée) inférieure à 0,02."""
    if not reproduced:
        return "non lue : κ MESA non retrouvé"
    return "transférable" if -loss["diff"] < TRANSFER_LOSS else "non transférable"


def precheck(args) -> dict:
    if not PLAN.exists():
        raise SystemExit("Plan absent")
    split = load_split(args.embeddings)
    manifest = args.embeddings / "manifest.json"
    if not manifest.exists() or file_sha256(manifest) != MANIFEST_SHA256:
        raise SystemExit("Manifeste des embeddings SHHS-1 absent ou différent de celui du 2 décembre")
    subjects = split["train"] + split["test"]
    missing = [s for s in subjects if not (args.annotations_dir / args.xml_pattern.format(subject=s)).exists()]
    if missing:
        raise SystemExit(f"{len(missing)} nuit(s) sans XML, ex. {missing[:3]}")
    records, unreadable = {}, []
    for i, subject in enumerate(subjects, 1):
        try:
            records[subject] = check_cache(args.embeddings, subject, tuple(MODELS))
            parse_nsrr_xml(args.annotations_dir / args.xml_pattern.format(subject=subject))
        except Exception:  # NPZ, fiche ou XML illisible : le motif se retrouve en relisant la nuit
            unreadable.append(subject)
        if i % 250 == 0:
            print(f"Précontrôle : {i}/{len(subjects)} nuits relues", flush=True)
    if unreadable:
        raise SystemExit(f"{len(unreadable)} nuit(s) illisibles (NPZ, fiche ou XML), ex. {unreadable[:3]}")
    exposed = constant_channels(records)
    if exposed:
        raise SystemExit(f"{len(exposed)} nuit(s) avec une voie constante en entrée OSF")
    with args.official_csv.open(newline="", encoding="utf-8") as handle:
        if not {"nsrrid", cs.AHI_COLUMN} <= set(csv.DictReader(handle).fieldnames or []):
            raise SystemExit(f"Colonnes nsrrid ou {cs.AHI_COLUMN} absentes du CSV officiel")
    try:
        test_ahi = official_ahi(args.official_csv, np.asarray(split["test"]))
    except (KeyError, ValueError) as exc:
        raise SystemExit(f"CSV officiel illisible : {type(exc).__name__}") from exc
    if not np.isfinite(test_ahi).any():
        raise SystemExit(f"Aucune valeur {cs.AHI_COLUMN} pour les nuits de test")
    # Transfert MESA : découpage du 25-11, manifeste et résultat publié.
    mesa = cs.load_split()
    mesa_manifest = args.mesa_embeddings / "manifest.json"
    if not mesa_manifest.exists() or file_sha256(mesa_manifest) != cs.MANIFEST_SHA256:
        raise SystemExit("Manifeste des embeddings MESA absent ou différent")
    absent = [
        s
        for s in mesa["train"] + mesa["test"]
        if not (args.mesa_embeddings / f"{s}.npz").exists()
        or not (args.mesa_annotations_dir / args.xml_pattern.format(subject=s)).exists()
    ]
    if absent:
        raise SystemExit(f"{len(absent)} nuit(s) MESA sans embeddings ou sans XML, ex. {absent[:3]}")
    try:
        reference = mesa_reference()
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"Résultat MESA du 26 novembre illisible : {MESA_RESULT}") from exc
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
    return {"split": split, "mesa_split": mesa, "mesa_reference": reference, "environment": environment}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--embeddings", type=Path, default=ROOT / "embeddings/nsrr_shhs1")
    parser.add_argument("--annotations-dir", type=Path, default=ROOT / "data/nsrr/shhs1/annotations-events-nsrr")
    parser.add_argument("--xml-pattern", default="{subject}-nsrr.xml")
    parser.add_argument("--official-csv", type=Path, default=ROOT / "data/nsrr/shhs1/datasets/shhs1-dataset-0.21.0.csv")
    parser.add_argument("--mesa-embeddings", type=Path, default=ROOT / "embeddings/nsrr_mesa")
    parser.add_argument("--mesa-annotations-dir", type=Path, default=ROOT / "data/nsrr/mesa/annotations-events-nsrr")
    parser.add_argument("--physionet-sleepfm-dir", type=Path, default=ROOT / "embeddings/physionet2018_v2")
    parser.add_argument("--physionet-osf-dir", type=Path, default=ROOT / "embeddings/physionet2018_osf")
    parser.add_argument("--physionet-split", type=Path, default=ROOT / "configs/split_physionet2018.json")
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()

    checked = precheck(args)
    print("Précontrôle réussi : listes, fichiers, voies, CSV, MESA, code commité, aucun passage antérieur.")
    if args.precheck_only:
        return
    marker = {
        "state": "started",
        "plan_sha256": file_sha256(PLAN),
        "train_list_sha256": TRAIN_LIST_SHA256,
        "test_list_sha256": TEST_LIST_SHA256,
        "code_commit": checked["environment"]["code_commit"],
    }
    # Création exclusive : deux lancements simultanés ne peuvent pas tous deux franchir le marqueur.
    MARKER.parent.mkdir(parents=True, exist_ok=True)
    with MARKER.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(marker, handle)
    try:
        run(args, checked, marker)
    except BaseException as error:
        # Le registre ne garde que le type d'erreur, jamais un identifiant de nuit.
        write_json_atomic(MARKER, {**marker, "state": "failed", "error_type": type(error).__name__})
        raise


def run(args, checked: dict, marker: dict) -> None:
    split, mesa = checked["split"], checked["mesa_split"]
    labels, excluded = cs.mesa_labels(
        split["train"] + split["test"], args.embeddings, args.annotations_dir, args.xml_pattern
    )
    mesa_labels, _ = cs.mesa_labels(
        mesa["train"] + mesa["test"], args.mesa_embeddings, args.mesa_annotations_dir, args.xml_pattern
    )
    predictions, models, reproduction = {}, {}, {}
    y_test = g_test = None
    for model in MODELS:
        # Mémoire : un seul bloc d'embeddings à la fois ; le test SHHS-1 est relu après les sondes MESA.
        X, y, g = cs.mesa_part(split["train"], labels, args.embeddings, model)
        fitted = {probe: train_probe(probe, X, y, seed=SEED, groups=g) for probe in PROBES}
        del X, y, g
        gc.collect()
        X_test, y_model, g_model = cs.mesa_part(split["test"], labels, args.embeddings, model)
        if y_test is None:
            y_test, g_test = y_model, g_model
        elif not (np.array_equal(y_test, y_model) and np.array_equal(g_test[1], g_model[1])):
            raise SystemExit("Fenêtres de test différentes entre les deux modèles")
        for probe in PROBES:
            predictions[f"{model}/{probe}"] = predict_labels(fitted[probe], X_test, g_test)
        del fitted, X_test
        gc.collect()

        X, y, g = cs.mesa_part(mesa["train"], mesa_labels, args.mesa_embeddings, model)
        from_mesa = train_probe(BIGRU, X, y, seed=SEED, groups=g)
        del X, y, g
        gc.collect()
        X, y, g = cs.mesa_part(mesa["test"], mesa_labels, args.mesa_embeddings, model)
        kappa = scores(y, predict_labels(from_mesa, X, g))["cohen_kappa"]
        reference = checked["mesa_reference"][model]
        reproduction[model] = {
            "kappa_mesa_test": kappa,
            "reference_26_11": reference,
            "reproduced": abs(kappa - reference) <= REPRODUCTION_TOLERANCE,
        }
        del X, y, g
        gc.collect()

        X_test, _, _ = cs.mesa_part(split["test"], labels, args.embeddings, model)
        predictions[f"{model}/{BIGRU}/mesa"] = predict_labels(from_mesa, X_test, g_test)
        del from_mesa
        Xp, yp, gp = cs.physionet_train(args.physionet_sleepfm_dir, args.physionet_osf_dir, args.physionet_split)[model]
        for probe in PROBES:
            transferred = train_probe(probe, Xp, yp, seed=SEED, groups=gp)
            predictions[f"{model}/{probe}/physionet"] = predict_labels(transferred, X_test, g_test)
            del transferred
        del Xp, yp, gp, X_test
        gc.collect()
        for label in [k for k in predictions if k.startswith(f"{model}/")]:
            models[label] = scores(y_test, predictions[label])
            print(f"{label:28s} κ {models[label]['cohen_kappa']:.3f}", flush=True)

    subjects_test = g_test[0]
    differences = {}
    for key in [f"{p}{s}" for s in ("", "/physionet") for p in PROBES] + [f"{BIGRU}/mesa"]:
        a, b = predictions[f"sleepfm/{key}"], predictions[f"osf/{key}"]
        differences[key] = {
            "five_classes": paired_bootstrap_diff(y_test, a, b, subjects_test, n_boot=N_BOOT, seed=SEED),
            "four_classes": paired_bootstrap_diff(
                TO_FOUR[y_test], TO_FOUR[a], TO_FOUR[b], subjects_test, n_boot=N_BOOT, seed=SEED
            ),
        }
    primary = differences[BIGRU]["five_classes"]["cohen_kappa"]

    transfer = {}
    for model in MODELS:
        own, moved = predictions[f"{model}/{BIGRU}"], predictions[f"{model}/{BIGRU}/mesa"]
        # diff = κ de la sonde MESA − κ de la sonde SHHS-1 : négatif quand le transfert perd.
        loss = paired_bootstrap_diff(y_test, own, moved, subjects_test, n_boot=N_BOOT, seed=SEED)["cohen_kappa"]
        transfer[model] = {
            "mesa_minus_shhs1_kappa": loss,
            "reproduction": reproduction[model],
            "reading": transfer_reading(loss, reproduction[model]["reproduced"]),
        }

    test_nights = sorted(set(subjects_test.tolist()))
    ahi = official_ahi(args.official_csv, np.array(test_nights))
    categories = dict(zip(test_nights, cs.ahi_category(ahi).tolist(), strict=True))
    subgroups = cs.kappa_by_category(
        y_test, {k: v for k, v in predictions.items() if k.endswith(BIGRU)}, subjects_test, categories
    )

    report = {
        "kind": "comparaison SleepFM / OSF, stadification, SHHS-1 (plan du 03-12, passage unique)",
        "plan_sha256": marker["plan_sha256"],
        "train_list_sha256": TRAIN_LIST_SHA256,
        "test_list_sha256": TEST_LIST_SHA256,
        "nights": {
            "train": len(split["train"]) - sum(s in split["train"] for s in excluded["no_scored_window"]),
            "test": len(test_nights),
        },
        "test_windows": int(len(y_test)),
        "excluded": {
            "nights_without_scored_window": len(excluded["no_scored_window"]),
            "unscored_windows": excluded["unscored_windows"],
        },
        "caveat": (
            "fenêtres non stadifiées retirées avant les sondes ; stades R&K, 3 et 4 regroupés en N3 ; nuits "
            "refusées à l'extraction (voies respiratoires plates) absentes"
        ),
        "models": models,
        "difference_osf_minus_sleepfm": differences,
        "primary": {"kappa_osf_minus_sleepfm_bigru_5_classes": primary, "reading": cs.reading(primary["ci95"])},
        "transfer_mesa_to_shhs1_bigru": transfer,
        "kappa_by_ahi_a0h3_bigru": subgroups,
        "shhs1_manifest_sha256": MANIFEST_SHA256,
        "environment": checked["environment"],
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
    print(f"Lecture : {cs.reading(primary['ci95'])}")
    for model, item in transfer.items():
        print(f"Transfert MESA → SHHS-1, {model} : {item['reading']}")
    print(f"Résultats : {OUT}")


if __name__ == "__main__":
    main()
