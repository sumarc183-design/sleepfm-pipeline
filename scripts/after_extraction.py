"""Après l'extraction : une seule commande, du dossier d'embeddings complet jusqu'au rapport.

Étapes, arrêt à la première erreur :
1. couverture de la liste figée : refus s'il reste des nuits ni faites ni rejetées
   (`merge_embedding_parts.py --rattrapage-parts` donne la liste à relancer) ;
2. recalcul de `run_status.json` (`embed_nsrr.py` sans EDF : rien n'est extrait) ;
3. précontrôle de l'évaluation (`evaluate_nsrr_ahi.py --precheck-only`, aucune écriture) ;
4. avec `--evaluate` seulement : l'évaluation, qui ne se fait **qu'une fois** par cohorte (plan figé),
   puis le rapport Markdown (`report_ahi.py`).

Sans `--evaluate`, on s'arrête après le précontrôle : l'évaluation reste une décision explicite.
Les sorties vont dans `prive/resultats/` (valeurs par nuit, jamais dans Git).

    python scripts/after_extraction.py --cohort mesa              # contrôles seuls
    python scripts/after_extraction.py --cohort mesa --evaluate   # puis évaluation et rapport
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.merge_embedding_parts import coverage  # noqa: E402

SLEEPFM = "third_party/sleepfm/sleepfm/checkpoint/best.pt"
OSF = "third_party/osf/osf_backbone.pth"
RULE = "physionet_median_v2"
COHORTS = {
    "mesa": {
        "embeddings": "embeddings/nsrr_mesa",
        "subjects": "configs/nsrr_mesa_subjects.json",
        "annotations": "data/nsrr/mesa/annotations-events-nsrr",
        "official_csv": "data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv",
        "edf_dir": "data/nsrr/mesa/vide",
    },
    "shhs1": {
        "embeddings": "embeddings/nsrr_shhs1",
        "subjects": "configs/nsrr_shhs1_subjects.json",
        "annotations": "data/nsrr/shhs1/annotations-events-nsrr",
        "official_csv": "data/nsrr/shhs1/datasets/shhs1-dataset-0.21.0.csv",
        "edf_dir": "data/nsrr/shhs1/vide",
    },
    # PSG-Audio : EDF et RML dans le même dossier ; les EDF y sont, donc pas de « dossier vide ».
    # Avant : `reject_psg_audio_nights.py --apply` (l'évaluateur refuse des exclusions non appliquées).
    "psgaudio": {
        # Réextraction du 25-11 (contrat des caches changé le 24-11) : l'ancien dossier est refusé.
        "embeddings": "embeddings/psgaudio_v2",
        "subjects": "configs/psgaudio_subjects.json",
        "annotations": "data/raw/psg_audio",
        "official_csv": None,
        "edf_dir": "data/raw/psg_audio",
    },
}


def commands(cohort: str, out: Path) -> dict[str, list[str]]:
    c, py = COHORTS[cohort], sys.executable
    status = [py, "scripts/embed_nsrr.py", "--cohort", cohort, "--edf-dir", c["edf_dir"],
              "--subjects", c["subjects"], "--out", c["embeddings"], "--checkpoint", SLEEPFM,
              "--osf-checkpoint", OSF, "--respiratory-rule", RULE]  # fmt: skip
    evaluate = [py, "scripts/evaluate_nsrr_ahi.py", "--cohort", cohort, "--embeddings", c["embeddings"],
                "--annotations-dir", c["annotations"], "--out", str(out)]  # fmt: skip
    if c["official_csv"]:
        evaluate += ["--official-csv", c["official_csv"]]
    return {
        "status": status,
        "precheck": [*evaluate, "--precheck-only"],
        "evaluate": evaluate,
        "report": [py, "scripts/report_ahi.py", f"{out}.json"],
    }


def run(step: str, command: list[str]) -> None:
    print(f"\n=== {step} ===", flush=True)
    code = subprocess.call(command, cwd=ROOT)
    if code != 0:
        raise SystemExit(f"Étape « {step} » en échec (code {code}) : arrêt, rien d'autre n'est lancé.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cohort", choices=sorted(COHORTS), required=True)
    parser.add_argument("--out", type=Path, default=None, help="préfixe des sorties (défaut : prive/resultats/...)")
    parser.add_argument("--evaluate", action="store_true", help="lancer l'évaluation (une seule fois) et le rapport")
    args = parser.parse_args()
    name = "psgaudio_ahi" if args.cohort == "psgaudio" else f"nsrr_ahi_{args.cohort}"
    out = args.out or Path("prive/resultats") / name
    steps = commands(args.cohort, out)

    done, rejected, missing = coverage(args.cohort, ROOT / COHORTS[args.cohort]["embeddings"])
    print(f"{args.cohort} : {len(done)} faites, {len(rejected)} rejetées, {len(missing)} manquantes")
    if missing:
        raise SystemExit(f"Extraction incomplète ({missing[:5]}…) : fusionner les parties restantes ou rattraper.")

    (ROOT / COHORTS[args.cohort]["edf_dir"]).mkdir(parents=True, exist_ok=True)
    run("recalcul de run_status.json", steps["status"])
    run("précontrôle", steps["precheck"])
    if not args.evaluate:
        print("\nPrécontrôle réussi. Évaluation non lancée : relancer avec --evaluate (une seule fois).")
        return
    run("évaluation", steps["evaluate"])
    run("rapport", steps["report"])


if __name__ == "__main__":
    main()
