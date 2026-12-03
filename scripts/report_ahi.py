"""Rapport Markdown d'une évaluation de l'IAH, prêt à relire avant d'aller dans `docs/RESULTATS.md`.

Schéma accepté : rapports `kind = "nsrr_ahi_confirmation"` écrits par `evaluate_nsrr_ahi.py` (MESA,
SHHS-1, PSG-Audio, UCDDB) et `kind = "shhs1_mesa_rule_confirmation"` écrit par
`evaluate_shhs1_rule.py` (confirmation de la règle réapprise sur MESA), puis
`kind = "shhs1_recalibrated_confirmation"` écrit par `evaluate_shhs1_recalibrated.py` (seuil recalé et
ODI sur 800 nuits, plan du 1er décembre). Les autres schémas (rapport
exploratoire PhysioNet 2018, par exemple) sont refusés avec un message clair.

Partageable par construction (audit indépendant du 23-11, constats 2 et 5) :
- seuls des champs agrégés choisis un par un sont lus : effectifs, métriques, intervalles, verdicts ;
  aucune liste d'identifiants, aucun motif d'exclusion ni message d'erreur en texte libre ;
- la seconde lecture intégrée au rapport est prioritaire ; un fichier `<nom>.secondary.json` n'est
  utilisé que si son empreinte source et son effectif concordent avec l'archive des nuits du rapport,
  sinon il est écarté et le rapport le signale.

Ce script ne recalcule rien : il met en forme.

    python scripts/report_ahi.py prive/resultats/nsrr_ahi_mesa.json
    python scripts/report_ahi.py results/ucddb_ahi_v2.json --out prive/resultats/ucddb.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

NAMES = {"osf": "OSF", "sleepfm": "SleepFM"}
ACCEPTED_KIND = "nsrr_ahi_confirmation"
SHHS1_KIND = "shhs1_mesa_rule_confirmation"
RECALIBRATED_KIND = "shhs1_recalibrated_confirmation"
NOT_COMPUTED = "n.d."


def pct(value) -> str:
    return NOT_COMPUTED if not isinstance(value, (int, float)) else f"{100 * value:.0f} %"


def num(value, digits: int = 2) -> str:
    return NOT_COMPUTED if not isinstance(value, (int, float)) else f"{value:.{digits}f}"


def count(value) -> str:
    return str(int(value)) if isinstance(value, (int, float)) else NOT_COMPUTED


def ci(bounds, percent: bool = True) -> str:
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
        return ""
    if not all(isinstance(b, (int, float)) for b in bounds):
        return ""
    low, high = bounds
    # « ; » et non « - » : une borne négative reste lisible (« [-0.01 ; 0.01] »)
    return f" [{100 * low:.0f} ; {100 * high:.0f}]" if percent else f" [{low:.2f} ; {high:.2f}]"


def model_name(model: str) -> str:
    return NAMES.get(model, "autre modèle")


def secondary_of(report_path: Path, report: dict) -> tuple[dict | None, str]:
    """(seconde lecture retenue, note). Intégrée d'abord ; fichier compagnon seulement s'il concorde."""
    if "secondary_reading" in report:
        return report["secondary_reading"], "intégrée au rapport"
    sidecar = report_path.with_name(report_path.name.removesuffix(".json") + ".secondary.json")
    if not sidecar.exists():
        return None, "absente"
    secondary = json.loads(sidecar.read_text(encoding="utf-8"))
    expected = ((report.get("artifacts") or {}).get("nights.npz") or {}).get("sha256")
    source = (secondary.get("source") or {}).get("sha256")
    if not expected or source != expected or secondary.get("nights") != report["nights"].get("evaluated"):
        return None, "fichier compagnon écarté : empreinte ou effectif différent de l'archive des nuits"
    return secondary, "fichier compagnon, empreinte de l'archive des nuits vérifiée"


def primary_table(report: dict) -> list[str]:
    boot = (report.get("bootstrap") or {}).get("ci95", {})
    exact = report.get("clopper_pearson_ci95") or {}
    criterion = report.get("success_criterion") or {}
    verdicts = criterion.get("models", {})
    rows = [
        "| Modèle | Sensibilité (IC 95 %) | Spécificité (IC 95 %) | AUC | Erreur absolue moyenne | Verdict |",
        "|---|---|---|---|---|---|",
    ]
    for model, res in report["results"].items():
        prim, b, e = res.get("primary") or {}, boot.get(model, {}), exact.get(model, {})
        verdict = verdicts.get(model, {})
        if not criterion.get("applies", True):
            shown = "descriptif, sans verdict"
        elif isinstance(verdict.get("verdict"), str):
            shown = verdict["verdict"]
        else:
            shown = "réussi" if verdict.get("success") else "non atteint"
        rows.append(
            f"| {model_name(model)} "
            f"| {pct(prim.get('sensitivity'))}{ci(e.get('sensitivity') or b.get('sensitivity'))} "
            f"| {pct(prim.get('specificity'))}{ci(e.get('specificity') or b.get('specificity'))} "
            f"| {num(res.get('auc_rate'))}{ci(b.get('auc_rate'), False)} | {num(res.get('mae'), 1)} | {shown} |"
        )
    return rows


def secondary_table(secondary: dict | None, note: str) -> list[str]:
    if not isinstance(secondary, dict) or not isinstance(secondary.get("models"), dict):
        failed = isinstance(secondary, dict) and "error" in secondary
        return [f"Seconde lecture : {'en échec (détail dans le rapport JSON)' if failed else note}."]
    rows = [
        f"Source : {note}.",
        "",
        "| Modèle | VPP | VPN | F1 | AUPRC | Pente de calibration |",
        "|---|---|---|---|---|---|",
    ]
    for model, m in secondary["models"].items():
        at = m.get("at_15") or {}
        calibration = m.get("calibration") or {}
        rows.append(
            f"| {model_name(model)} | {pct(at.get('ppv'))}{ci(at.get('ppv_ci95'))} "
            f"| {pct(at.get('npv'))}{ci(at.get('npv_ci95'))} | {num(at.get('f1'))}{ci(at.get('f1_ci95'), False)} "
            f"| {num(m.get('auprc_rate'))}{ci(m.get('auprc_rate_ci95'), False)} "
            f"| {num((calibration.get('line') or {}).get('slope'))}{ci(calibration.get('slope_ci95'), False)} |"
        )
    rows += ["", "Compromis selon le seuil appliqué à l'IAH estimé (cible : IAH de référence ≥ 15) :", ""]
    rows += ["| Modèle | Seuil | Sensibilité | Spécificité | VPP | VPN |", "|---|---|---|---|---|---|"]
    for model, m in secondary["models"].items():
        for point in m.get("tradeoff_target_15") or []:
            rows.append(
                f"| {model_name(model)} | {num(point.get('estimated_cutoff'), 0)} | {pct(point.get('sensitivity'))} "
                f"| {pct(point.get('specificity'))} | {pct(point.get('ppv'))} | {pct(point.get('npv'))} |"
            )
    return rows


def official_lines(report: dict) -> list[str]:
    """IAH officiel NSRR : effectifs, sensibilité, spécificité et accord ; jamais la liste `missing`."""
    official = report.get("official_reference")
    if not isinstance(official, dict):
        return []
    lines = ["", "## Accord avec l'IAH officiel NSRR (référence secondaire)", ""]
    lines += ["| Colonne | Modèle | Nuits | Positives | Sensibilité | Spécificité | Accord avec la référence |"]
    lines += ["|---|---|---|---|---|---|---|"]
    for column in ("ahi_a0h3", "ahi_a0h4"):
        block = official.get(column)
        if not isinstance(block, dict):
            continue
        results = block.get("results") if isinstance(block.get("results"), dict) else {}
        if not results:
            lines.append(f"| {column} | — | {count(block.get('nights'))} | {count(block.get('positive_15'))} "
                         f"| {NOT_COMPUTED} | {NOT_COMPUTED} | {NOT_COMPUTED} |")  # fmt: skip
        for model, res in results.items():
            prim = res.get("primary") or {}
            lines.append(
                f"| {column} | {model_name(model)} | {count(block.get('nights'))} | {count(block.get('positive_15'))} "
                f"| {pct(prim.get('sensitivity'))} | {pct(prim.get('specificity'))} "
                f"| {pct(block.get('agreement_with_primary_15'))} |"
            )
    return lines


def shhs1_reference_lines(report: dict) -> list[str]:
    """Références secondaires et comparaisons de référence ; jamais le texte d'une erreur."""
    lines = ["| Référence | Nuits | Sensibilité | Spécificité |", "|---|---|---|---|"]
    labels = {"ahi_a0h4": "IAH officiel à 4 % (`ahi_a0h4`)", "reference_13_novembre": "Référence du plan du 13-11"}
    secondary = report.get("secondary_references") if isinstance(report.get("secondary_references"), dict) else {}
    for key, label in labels.items():
        block = secondary.get(key)
        if isinstance(block, dict):
            lines.append(
                f"| {label} | {count(block.get('nights'))} | {pct(block.get('sensitivity'))} "
                f"| {pct(block.get('specificity'))} |"
            )
    lines += ["", "## Comparaisons de référence (hors verdict)", ""]
    references = report.get("reference_comparisons")
    if not isinstance(references, dict) or "error" in references:
        return [*lines, "Comparaisons en échec (détail dans le rapport JSON)."]
    lines += [
        "| Comparateur | Nuits | AUC du comparateur | AUC de la règle, mêmes nuits | Écart règle − comparateur |",
        "|---|---|---|---|---|",
    ]
    for key, label in (("demography", "Démographie (âge, sexe, IMC), ajustée sur MESA"), ("odi", "ODI à 3 %")):
        block = references.get(key)
        if not isinstance(block, dict):
            continue
        if not isinstance(block.get("auc"), (int, float)):
            lines.append(f"| {label} | {count(block.get('nights'))} | couverture insuffisante | — | — |")
            continue
        diff = block.get("auc_difference_rule_minus_reference_ci95")
        lines.append(
            f"| {label} | {count(block.get('nights'))} | {num(block.get('auc'))} "
            f"| {num(block.get('auc_rule_same_nights'))} | {ci(diff, False).strip() or NOT_COMPUTED} |"
        )
    return lines


def render_shhs1(report: dict) -> str:
    """Rapport du passage unique SHHS-1 (règle réapprise sur MESA, plan du 24-11)."""
    nights = report.get("nights") or {}
    prim = report.get("primary") or {}
    boot = prim.get("bootstrap_ci95") or {}
    exact = report.get("clopper_pearson_ci95") or {}
    criterion = report.get("success_criterion") or {}
    by_class = criterion.get("by_class") or {}
    rule = report.get("rule") or {}
    evaluated, positives = nights.get("evaluated"), nights.get("positive_15")
    negatives = evaluated - positives if isinstance(evaluated, int) and isinstance(positives, int) else None
    reference = prim.get("reference") if prim.get("reference") in ("ahi_a0h3", "ahi_a0h4") else "référence"
    verdict = criterion.get("verdict") if isinstance(criterion.get("verdict"), str) else NOT_COMPUTED
    lower = criterion.get("lower_bound")
    lines = [
        "# Confirmation sur SHHS-1 de la règle d'IAH réapprise sur MESA",
        "",
        f"Passage unique, plan du 24 novembre 2026. Référence principale : IAH officiel `{reference}`, seuil 15.",
        "",
        f"- Échantillon : {count(nights.get('sample'))} nuits ; évaluées : {count(evaluated)} ; "
        f"exclues : {count(nights.get('excluded'))}.",
        f"- Nuits positives (IAH ≥ 15) : {count(positives)} ; négatives : {count(negatives)}.",
        f"- Règle figée sur MESA : seuil de fenêtre {num(rule.get('threshold'), 4)}, "
        f"IAH estimé = {num(rule.get('a'), 3)} + {num(rule.get('b'), 3)} × taux de fenêtres positives.",
        "",
        "## Critère du plan",
        "",
        f"Les deux bornes basses de l'IC 95 % doivent dépasser {pct(lower)}, avec au moins "
        f"{count(criterion.get('min_nights_per_class'))} nuits par classe.",
        "",
        "| Mesure | Valeur | IC 95 % exact | IC 95 % bootstrap | Verdict |",
        "|---|---|---|---|---|",
        f"| Sensibilité | {pct(prim.get('sensitivity'))} | {ci(exact.get('sensitivity')).strip()} "
        f"| {ci(boot.get('sensitivity')).strip()} | {by_class.get('sensitivity', NOT_COMPUTED)} |",
        f"| Spécificité | {pct(prim.get('specificity'))} | {ci(exact.get('specificity')).strip()} "
        f"| {ci(boot.get('specificity')).strip()} | {by_class.get('specificity', NOT_COMPUTED)} |",
        f"| AUC de l'IAH estimé | {num(prim.get('auc'))} | — | {ci(boot.get('auc'), False).strip()} | — |",
        "",
        f"**Verdict** : {verdict}",
        "",
        "## Autres références (hors verdict)",
        "",
        *shhs1_reference_lines(report),
        "",
        "## Seconde lecture (hors plan, n'entre dans aucun verdict)",
        "",
        *secondary_table(
            report.get("secondary_reading"), "intégrée au rapport" if "secondary_reading" in report else "absente"
        ),
        "",
    ]
    return "\n".join(lines)


def candidate_row(label: str, block: dict) -> str:
    """Une ligne du tableau des verdicts : effectifs, sensibilité et spécificité avec IC, verdict."""
    block = block if isinstance(block, dict) else {}
    boot = block.get("bootstrap_ci95") or {}
    exact = block.get("clopper_pearson_ci95") or {}
    criterion = block.get("success_criterion") or {}
    verdict = criterion.get("verdict") if isinstance(criterion.get("verdict"), str) else NOT_COMPUTED
    exact_sens = ci(exact.get("sensitivity")).strip() or NOT_COMPUTED
    exact_spec = ci(exact.get("specificity")).strip() or NOT_COMPUTED
    return (
        f"| {label} | {count(block.get('nights'))} ({count(block.get('positive_15'))} positives) "
        f"| {pct(block.get('sensitivity'))}{ci(boot.get('sensitivity'))} "
        f"| {pct(block.get('specificity'))}{ci(boot.get('specificity'))} "
        f"| {exact_sens} / {exact_spec} | {verdict} |"
    )


def render_recalibrated(report: dict) -> str:
    """Rapport du passage unique sur 800 nuits SHHS-1 (seuil recalé et ODI, plan du 1er décembre)."""
    nights = report.get("nights") or {}
    thresholds = report.get("thresholds") or {}
    gain = report.get("B_versus_A") or {}
    second = report.get("secondary_reading") or {}
    lower = (report.get("C_recalibrated_threshold") or {}).get("success_criterion", {}).get("lower_bound")
    if gain.get("computable"):
        added = "démontré" if gain.get("embeddings_add_value") is True else "aucun gain démontré"
        gain_lines = [
            f"- Moyenne sensibilité-spécificité : B {num(gain.get('balanced_b'), 3)}, "
            f"A {num(gain.get('balanced_a'), 3)} ; écart B − A {num(gain.get('difference_b_minus_a'), 3)}"
            f"{ci(gain.get('difference_ci95'), False)} sur {count(gain.get('nights'))} nuits.",
            f"- **Apport des embeddings** : {added}.",
        ]
    else:
        gain_lines = ["- **Apport des embeddings** : non calculable (sous-ensemble à une seule classe)."]
    lines = [
        "# Seuil recalé et ODI, confirmés sur 800 nuits SHHS-1 jamais vues",
        "",
        "Passage unique, plan du 1er décembre 2026. Référence : IAH officiel `ahi_a0h3`, seuil 15.",
        "",
        f"- Échantillon : {count(nights.get('sample'))} nuits ; évaluées : {count(nights.get('evaluated'))} "
        f"(dont {count(nights.get('with_odi'))} avec ODI) ; exclues : {count(nights.get('excluded'))}.",
        f"- Nuits positives (IAH ≥ 15) : {count(nights.get('positive_15'))}.",
        f"- Seuils figés sur la calibration : C, IAH estimé ≥ {num(thresholds.get('C'), 2)} ; "
        f"A, ODI ≥ {num(thresholds.get('A'), 2)} ; B, probabilité ≥ {num(thresholds.get('B'), 3)}.",
        "",
        "## Verdicts",
        "",
        f"Bornes basses de l'IC 95 % (bootstrap) de la sensibilité et de la spécificité au-dessus de {pct(lower)}.",
        "",
        "| Candidat | Nuits | Sensibilité [IC bootstrap] | Spécificité [IC bootstrap] | IC exacts | Verdict |",
        "|---|---|---|---|---|---|",
        candidate_row("C : seuil recalé", report.get("C_recalibrated_threshold")),
        candidate_row("B : embeddings et ODI", report.get("B_embeddings_and_odi")),
        candidate_row("A : ODI seul (référence, sans verdict propre)", report.get("A_odi_alone")),
        "",
        "## B contre A",
        "",
        *gain_lines,
        "",
        "## Seconde lecture (hors plan, n'entre dans aucun verdict)",
        "",
        f"- AUC : IAH estimé (C) {num(second.get('auc_C_estimated_ahi'))}, ODI (A) {num(second.get('auc_A_odi'))}, "
        f"probabilité de B {num(second.get('auc_B_probability'))}.",
        "",
    ]
    return "\n".join(lines)


def render(report_path: Path) -> str:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("kind") == SHHS1_KIND:
        return render_shhs1(report)
    if report.get("kind") == RECALIBRATED_KIND:
        return render_recalibrated(report)
    if report.get("kind") != ACCEPTED_KIND:
        raise ValueError(f"{report_path.name} : schéma non pris en charge (attendu kind = {ACCEPTED_KIND})")
    nights = report["nights"]
    excluded = nights.get("excluded")
    cohort = report.get("cohort")
    lines = [
        f"# IAH estimé par nuit : {cohort if isinstance(cohort, str) and cohort.isalnum() else 'cohorte'}",
        "",
        "Seuil principal : IAH ≥ 15.",
        "",
        f"- Nuits listées : {count(nights.get('listed'))} ; évaluées : {count(nights.get('evaluated'))} ; "
        f"positives (IAH ≥ 15) : {count(nights.get('positive_15'))}.",
        f"- Nuits exclues : {len(excluded) if isinstance(excluded, (dict, list)) else NOT_COMPUTED}.",
        "",
        "## Critère du plan",
        "",
        *primary_table(report),
        "",
        "## Seconde lecture (hors plan, n'entre dans aucun verdict)",
        "",
        *secondary_table(*secondary_of(report_path, report)),
        *official_lines(report),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", type=Path, default=None, help="par défaut : même nom, extension .md")
    args = parser.parse_args()
    out = args.out or args.report.with_suffix(".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(render(args.report).encode("utf-8"))
    print(out)


if __name__ == "__main__":
    main()
