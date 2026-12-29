"""Chiffres de synthèse : recalculés depuis les rapports publiés et cherchés tels quels dans les documents.

Un chiffre qui change dans un rapport, ou qui est mal recopié dans une note, fait échouer le test. Les documents en
français écrivent 0,056 [0,034 ; 0,077] et −12,0 ; ceux en anglais 0.056 [0.034; 0.077] et −12.0.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FR = ["README.md", "docs/NOTE_SYNTHESE_J90.md", "docs/MODEL_CARD.md"]
EN = ["docs/SUMMARY_J90.en.md", "docs/MODEL_CARD.en.md"]


def report(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))


def fr(x, digits):
    return f"{x:.{digits}f}".replace(".", ",").replace("-", "−")


def en(x, digits):
    return f"{x:.{digits}f}".replace("-", "−")


def interval(gap, digits, lang, sign="", unit=""):
    f = fr if lang == "fr" else en
    low, high = gap["ci95"]
    sep = " ; " if lang == "fr" else "; "
    return f"{sign}{f(gap.get('gap', gap.get('diff')), digits)}{unit} [{f(low, digits)}{sep}{f(high, digits)}]"


def text(path):
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


def figures():
    """(chiffre, documents qui doivent le citer) ; arrondis tels qu'écrits dans les notes."""
    mesa = report("odi_appris_shhs1_mesa")["tests"]["mesa_test"]["A0"]
    athens = report("odi_recale_grand_public")["local_recalibration_athens"]
    poly = report("staging_polygraphy_psgaudio")["primary"]
    ecg = report("staging_ecg_hmc")["primary"]
    physionet = report("osf_vs_sleepfm_physionet2018")["models"]
    tools = {c: report(f"tools_comparison_{c}")["by_size"]["100"] for c in ("psgaudio", "hmc")}
    beat = {c: min(v["diff"] for v in report(f"tools_comparison_{c}")["primary"]["kappa_gap"].values()) for c in tools}
    relearned = {c: t["osf_minus_controls"]["sleepyland_readapte"]["cohen_kappa"]["diff"] for c, t in tools.items()}
    gap_mesa = mesa["gap_learned_minus_raw"]
    yield interval(gap_mesa, 3, "fr"), FR + ["docs/NOTE_VALEUR_COMMERCIALE.md", "docs/PREDICTION_EDF.md"]
    yield interval(gap_mesa, 3, "en"), EN + ["README.md"]
    k = (mesa["learned"]["kappa_quadratic"], mesa["raw"]["kappa_quadratic"])
    yield f"{fr(k[0], 3)} contre {fr(k[1], 3)}", ["README.md", "docs/NOTE_SYNTHESE_J90.md"]
    yield f"{en(k[0], 3)} against {en(k[1], 3)}", ["docs/SUMMARY_J90.en.md"]
    yield (
        interval(athens["primary"], 3, "fr", "+"),
        ["README.md", "docs/NOTE_SYNTHESE_J90.md", "docs/PREDICTION_EDF.md"],
    )
    yield interval(athens["primary"], 3, "en", "+"), ["docs/SUMMARY_J90.en.md"]
    yield interval(athens["sizes"]["10"]["gap_vs_shhs1_scale"], 3, "fr", "+"), ["docs/PREDICTION_EDF.md"]
    shhs1_scale, local = athens["shhs1_scale"]["kappa_quadratic"], athens["sizes"]["50"]["kappa_mean"]
    yield f"{fr(shhs1_scale, 3)} à {fr(local, 3)}", ["README.md", "docs/PREDICTION_EDF.md"]
    yield f"{fr(poly['polygraphy_abs_error_min'], 1)} min", ["docs/NOTE_SYNTHESE_J90.md"]
    yield f"{fr(poly['recording_time_abs_error_min'], 1)} min", ["docs/NOTE_SYNTHESE_J90.md"]
    yield f"{fr(poly['gap_min']['diff'], 1)} min", FR
    yield f"{en(poly['gap_min']['diff'], 1)} min", EN + ["README.md"]
    yield f"{fr(ecg['ecg_abs_error_min'], 1)} min", ["docs/NOTE_SYNTHESE_J90.md"]
    yield f"{fr(ecg['recording_time_abs_error_min'], 1)} min", ["docs/NOTE_SYNTHESE_J90.md"]
    yield interval(ecg["gap_min"], 1, "fr", unit=" min"), ["docs/NOTE_SYNTHESE_J90.md", "docs/MODEL_CARD.md"]
    yield interval(ecg["gap_min"], 1, "en", unit=" min"), EN
    pk = (physionet["osf/sequence"]["cohen_kappa"], physionet["sleepfm/sequence"]["cohen_kappa"])
    yield f"{fr(pk[0], 3)} contre {fr(pk[1], 3)}", ["README.md", "docs/NOTE_SYNTHESE_J90.md"]
    yield f"{en(pk[0], 3)} vs {en(pk[1], 3)}", ["docs/SUMMARY_J90.en.md"]
    yield f"+{fr(beat['psgaudio'], 2)} à Athènes, +{fr(beat['hmc'], 2)} à La Haye", ["README.md", "docs/MODEL_CARD.md"]
    yield f"{fr(relearned['psgaudio'], 2)} et {fr(relearned['hmc'], 2)}", ["README.md", "docs/MODEL_CARD.md"]
    yield f"{en(relearned['psgaudio'], 2)} and {en(relearned['hmc'], 2)}", ["docs/MODEL_CARD.en.md"]


CASES = [(figure, doc) for figure, docs in figures() for doc in docs]


@pytest.mark.parametrize("figure, doc", CASES, ids=[f"{d}:{f}" for f, d in CASES])
def test_a_summary_figure_matches_its_report(figure, doc):
    assert figure in text(doc), f"{doc} ne cite pas « {figure} », valeur recalculée depuis results/"
