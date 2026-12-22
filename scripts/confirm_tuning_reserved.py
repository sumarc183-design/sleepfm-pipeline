"""Confirmation unique du réglage sur les 494 nuits PhysioNet réservées (plan de réglage du 18-12, un seul regard).

Configuration retenue au tour de choix face à E0, à 50 nuits d'adaptation, trois tirages (graines 1 à 3), cinq plis
par patient, à l'identique pour OSF et pour le témoin SLEEPYLAND réappris. Même règle qu'au choix, sur ce seul jeu :
gain d'au moins 0,01 de κ sur E0, et pour E1 un κ au-dessus de SLEEPYLAND réappris. Sinon, E0 reste. Publié tel quel.

Si le choix a gardé E0, il n'y a rien à confirmer : la commande s'arrête sans ouvrir une seule nuit réservée.

    python scripts/confirm_tuning_reserved.py --precheck-only   # vérifications, aucun score
    python scripts/confirm_tuning_reserved.py                   # le passage, une seule fois
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import compare_tools_psgaudio as ct  # noqa: E402
from scripts import tune_tools_before_freeze as tune  # noqa: E402
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402
from src.models.probe_export import run_environment  # noqa: E402
from src.single_pass import MARKER_DIR, single_pass, uncommitted  # noqa: E402

CHOICE = ROOT / "results/tuning_tools_before_freeze_choix.json"
SUBJECTS = ROOT / "configs/reserved_physionet2018.json"
EMBEDDINGS = ROOT / "embeddings/physionet2018_reserved_osf"
TOOLS = ROOT / "data/outils/physionet2018_reserved"
OUT = ROOT / "results/tuning_confirmation_reserved.json"
MARKER = MARKER_DIR / "reglage_confirmation_reservees_18-12.json"
SEEDS = (1, 2, 3)


def chosen_trial(choice: dict) -> str:
    """Essai retenu au tour de choix ; refuse un rapport qui n'est pas celui du choix."""
    if choice.get("kind") != "tuning_tools_before_freeze" or choice.get("phase") != "choix":
        raise SystemExit("Rapport de choix attendu (phase « choix »)")
    if choice["choix"] not in tune.TRIALS:
        raise SystemExit(f"Essai inconnu : {choice['choix']}")
    return choice["choix"]


def confirmation(kappa: dict, trial: str) -> dict:
    """Même règle qu'au choix, sur le seul jeu réservé ; nombres Python pour un JSON valide."""
    method = tune.COMBINED if trial == "E1" else ct.CANDIDATE
    gain = float(np.mean(kappa[trial][method]) - np.mean(kappa["E0"][ct.CANDIDATE]))
    confirmed = gain >= tune.MIN_GAIN
    reading = {"trial": trial, "gain_vs_E0_osf": gain}
    if trial == "E1":
        beats = float(np.mean(kappa[trial][method]) - np.mean(kappa["E0"]["sleepyland_readapte"]))
        reading["gain_vs_sleepyland_readapte"] = beats
        confirmed = confirmed and beats > 0
    return {**reading, "confirmed": bool(confirmed), "retained": trial if confirmed else "E0"}


def precheck(args) -> dict:
    """Tout ce qui se vérifie sans score : choix commité, nuits complètes, code et plan commités, aucun passage fait."""
    if not args.choice.exists():
        raise SystemExit("Tour de choix pas encore publié")
    choice = json.loads(args.choice.read_text(encoding="utf-8"))
    trial = chosen_trial(choice)
    subjects = sorted(json.loads(SUBJECTS.read_text(encoding="utf-8"))["subjects"])
    missing = [
        s
        for s in subjects
        if not (EMBEDDINGS / f"{s}.npz").exists()
        or not (TOOLS / "yasa" / f"{s}.npz").exists()
        or not (TOOLS / "sleepyland" / f"{s}.npz").exists()
    ]
    blockers = [f"{len(missing)} nuit(s) réservée(s) incomplète(s)"] if missing else []
    if uncommitted([tune.PLAN, args.choice]):
        blockers.append("plan ou choix non commité")
    environment = run_environment(ROOT)
    if environment["code_modified"] is not False:
        blockers.append("code non commité")
    if MARKER.exists() or args.out.exists():
        blockers.append("confirmation déjà faite ou commencée")
    return {"trial": trial, "subjects": subjects, "environment": environment, "blockers": blockers}


def run(args, checked: dict) -> dict:
    trial, subjects = checked["trial"], checked["subjects"]
    nights, labels = tune.load_site("physionet2018", EMBEDDINGS, TOOLS, subjects, None)
    kept = sorted(nights)
    kappa = {}
    for name in ("E0", trial):
        methods = (ct.CANDIDATE, "sleepyland_readapte", *((tune.COMBINED,) if name == "E1" else ()))
        kappa[name] = {
            m: [tune.cross_kappa(nights, labels, kept, m, tune.TRIALS[name], seed) for seed in SEEDS] for m in methods
        }
        print(f"{name} : κ { {m: [round(k, 3) for k in v] for m, v in kappa[name].items()} }", flush=True)
    report = {
        "kind": "tuning_confirmation_reserved",
        "reading": "confirmation unique du réglage, nuits réservées PhysioNet ; publiée telle quelle",
        "plan_sha256": file_sha256(tune.PLAN),
        "choice_sha256": file_sha256(args.choice),
        "nights": len(kept),
        "adaptation_nights": tune.SIZE,
        "folds": tune.N_FOLDS,
        "seeds": list(SEEDS),
        "kappa": kappa,
        **confirmation(kappa, trial),
        "environment": checked["environment"],
    }
    write_json_atomic(args.out, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--choice", type=Path, default=CHOICE)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--precheck-only", action="store_true")
    args = parser.parse_args()
    checked = precheck(args)
    if checked["trial"] == "E0":
        print("Le choix a gardé E0 : rien à confirmer, aucune nuit réservée ouverte.")
        return
    print(f"Confirmation de {checked['trial']} sur {len(checked['subjects'])} nuits réservées")
    for blocker in checked["blockers"]:
        print(f"Bloquant : {blocker}")
    if checked["blockers"]:
        raise SystemExit(1)
    print("Précontrôle réussi, aucun score calculé.")
    if args.precheck_only:
        return
    state = {
        "plan_sha256": file_sha256(tune.PLAN),
        "trial": checked["trial"],
        "code_commit": checked["environment"]["code_commit"],
    }
    with single_pass(MARKER, state, args.out):
        report = run(args, checked)
    print(f"Retenu : {report['retained']}")


if __name__ == "__main__":
    main()
