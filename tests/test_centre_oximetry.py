"""Estimation par l'oxymètre seul dans l'application : section du rapport PDF, échelle du centre."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import oximeter_calibration as cal  # noqa: E402
from tests.test_oximeter_estimate import cycles, night, write_spo2_edf  # noqa: E402


def write_edf(path: Path, channels: list[tuple[str, str, np.ndarray]]) -> None:
    """EDF à 1 Hz, enregistrements de 1 s, plusieurs voies (libellé, unité, valeurs entre 0 et 100)."""
    n, k = channels[0][2].size, len(channels)
    head = b"0".ljust(8) + b"".ljust(160) + b"01.01.01".ljust(8) + b"00.00.00".ljust(8)
    head += str(256 * (k + 1)).encode().ljust(8) + b"".ljust(44) + str(n).encode().ljust(8) + b"1".ljust(8)
    head += str(k).encode().ljust(4)
    fields = [
        [c[0].encode().ljust(16) for c in channels],
        [b"".ljust(80)] * k,
        [c[1].encode().ljust(8) for c in channels],
        [b"0".ljust(8)] * k,
        [b"100".ljust(8)] * k,
        [b"-32768".ljust(8)] * k,
        [b"32767".ljust(8)] * k,
        [b"".ljust(80)] * k,
        [b"1".ljust(8)] * k,
        [b"".ljust(32)] * k,
    ]
    head += b"".join(b"".join(f) for f in fields)
    digital = np.stack([np.round(c[2] * 65535 / 100 - 32768) for c in channels], axis=1).astype("<i2")
    path.write_bytes(head + digital.tobytes())


def review(path: Path, profile: dict | None = None, tmp: Path | None = None):
    from src import centre_session

    config = None
    if profile is not None:
        config = (tmp or path.parent) / "profil.json"
        config.write_text(__import__("json").dumps(profile), encoding="utf-8")
    return centre_session.check(path, config)


def test_the_app_adds_the_oximeter_estimate_when_spo2_is_present(tmp_path):
    from src import centre_session
    from src.centre_report import render

    write_spo2_edf(tmp_path / "avec.edf", night(6, 20))
    write_spo2_edf(tmp_path / "sans.edf", night(6, 20), label="ECG")
    missing = tmp_path / "absente.json"
    absent = centre_session.oximetry(tmp_path / "sans.edf", review(tmp_path / "sans.edf"), missing)
    assert absent["status"] == "absente" and absent["severity"] is None and "odi" not in absent
    with_spo2 = review(tmp_path / "avec.edf")
    default = centre_session.oximetry(tmp_path / "avec.edf", with_spo2, missing)
    assert default["status"] == "ok" and default["interpretable"] and default["centre_nights"] is None
    odi_values = np.linspace(1, 40, 12)
    cal.write_scale(tmp_path / "echelle.json", cal.scale_record([0.0, 1.0], odi_values, odi_values, "Centre A"))
    local = centre_session.oximetry(tmp_path / "avec.edf", with_spo2, tmp_path / "echelle.json")
    assert local["centre_nights"] == 12 and local["estimated_ahi"] == pytest.approx(local["odi"])
    assert local["scale_centre"] == "Centre A" and local["scale_sha256"] == cal.fingerprint(tmp_path / "echelle.json")
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=local).texts]
    assert any("Échelle « Centre A » (12 nuits, " + local["scale_sha256"][:8] + ")" in t for t in texts)
    assert any(f"ODI {local['odi']:.1f}" in t for t in texts)
    (tmp_path / "echelle.json").write_text("{}", encoding="utf-8")
    with pytest.raises(centre_session.UserError):
        centre_session.oximetry(tmp_path / "avec.edf", with_spo2, tmp_path / "echelle.json")


def test_a_short_night_is_reported_not_interpretable_in_the_pdf(tmp_path):
    from src import centre_session
    from src.centre_report import render

    write_spo2_edf(tmp_path / "courte.edf", night(2, 20))
    result = centre_session.oximetry(
        tmp_path / "courte.edf", review(tmp_path / "courte.edf"), tmp_path / "absente.json"
    )
    assert result["status"] == "non_interpretable" and result["odi"] is None and result["severity"] is None
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=result).texts]
    assert any("non interprétable" in t for t in texts) and not any("IAH estimé" in t for t in texts)


def refused(tmp_path, channels, profile=None):
    from src import centre_session

    path = tmp_path / "nuit.edf"
    write_edf(path, channels)
    return centre_session.oximetry(path, review(path, profile), tmp_path / "absente.json")


@pytest.mark.parametrize(
    ("channels", "status", "words"),
    [
        ([("SpO2", "%", np.full(5 * 3600, 96.0))], "refusee", "signal constant"),
        ([("SpO2", "mV", night(6, 20))], "unite", "unité autre que %"),
        ([("SaO2", "mV", night(6, 20))], "unite", "% attendue"),
        ([("SpO2", "%", night(6, 20)), ("SaO2", "%", night(6, 20))], "ambigue", "plusieurs voies"),
        ([("ECG", "%", night(6, 20))], "absente", "aucune voie"),
    ],
    ids=["constante", "unite-profil", "unite-nom-usuel", "ambigue", "absente"],
)
def test_an_unusable_spo2_gives_a_reason_and_never_a_number(tmp_path, channels, status, words):
    from src.centre_report import render

    result = refused(tmp_path, channels)
    assert result["status"] == status and words in result["reason"]
    assert result["severity"] is None and "estimated_ahi" not in result and "odi" not in result
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=result).texts]
    assert any("Pas d'estimation par l'oxymètre" in t for t in texts)
    assert not any("IAH estimé" in t or "classe" in t for t in texts)


def test_a_spo2_without_unit_is_read_as_percent_only_if_it_is_one(tmp_path):
    """Unité vide, fréquente dans les EDF : lue en %, sauf des valeurs de 0 à 1 (fraction), refusées sans chiffre."""
    fraction = refused(tmp_path, [("SpO2", "", night(6, 20) / 100)])
    assert fraction["status"] == "refusee" and "fraction" in fraction["reason"] and fraction["severity"] is None
    percent = refused(tmp_path, [("SpO2", "", night(6, 20))])
    assert percent["status"] == "ok" and percent["interpretable"]


def test_the_spo2_channel_of_the_centre_profile_is_used(tmp_path):
    result = refused(tmp_path, [("Pulse Ox", "%", night(6, 20))], {"SpO2": "Pulse Ox"})
    assert result["status"] == "ok" and result["interpretable"]
    by_number = refused(tmp_path, [("SpO2", "%", night(6, 20)), ("SpO2", "%", night(6, 5))], {"SpO2": 2})
    assert by_number["status"] == "ok" and by_number["odi"] < result["odi"]


def test_a_hashed_night_is_not_interpretable_in_the_app(tmp_path):
    gaps = cycles(4, [(1, 96.0), (1, 30.0), (1, 95.0), (1, 30.0)])  # 30 % : hors plage, seconde manquante
    hashed = np.concatenate([night(4.1, 20), gaps])
    result = refused(tmp_path, [("SpO2", "%", hashed)])
    assert result["status"] == "non_interpretable" and result["severity"] is None
    assert "trop hachée" in result["reason"]


def test_the_longest_refusal_fits_in_the_page():
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from src import centre_session
    from src.centre_report import render

    reason = "voie SpO2 refusée : " + ", ".join(centre_session.QC_REASONS.values())
    figure = render(np.zeros(20, int), 0, False, oximetry=centre_session.refusal("refusee", reason))
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    assert max(t.get_window_extent(renderer).x1 for t in figure.texts) < 0.95 * figure.bbox.width


def test_a_long_centre_name_fits_in_the_page():
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from src.centre_report import render

    result = {
        "status": "ok",
        "interpretable": True,
        "centre_nights": 120,
        "scale_centre": "W" * 60,
        "scale_sha256": "a" * 64,
        "odi": 35.2,
        "estimated_ahi": 41.3,
        "severity": "≥ 30",
        "evaluable_hours": 7.9,
        "valid_hours": 8.0,
    }
    figure = render(np.zeros(20, int), 0, False, oximetry=result)
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    assert max(t.get_window_extent(renderer).x1 for t in figure.texts) < 0.95 * figure.bbox.width


def overlapping(figure):
    """Paires de textes du rapport qui se chevauchent."""
    renderer = figure.canvas.get_renderer()
    boxes = [(t.get_text(), t.get_window_extent(renderer)) for t in figure.texts if t.get_text().strip()]
    return [(a, b) for i, (a, x) in enumerate(boxes) for b, y in boxes[i + 1 :] if x.overlaps(y)]


def test_an_odi_outside_the_recalibration_range_is_shown_in_the_pdf_and_the_summary(tmp_path):
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from src import centre_session
    from src.centre_report import oximetry_lines, render, version_line

    write_spo2_edf(tmp_path / "nuit.edf", night(6, 40))
    odi_values = np.linspace(1, 10, 12)  # recalage sur des ODI de 1 à 10 seulement
    record = cal.scale_record([0.0, 1.0], odi_values, odi_values, "Centre A")
    record["cross_validation"]["gap"] = 0.05  # recalage meilleur que SHHS-1 : seule l'extrapolation est signalée
    cal.write_scale(tmp_path / "echelle.json", record)
    result = centre_session.oximetry(tmp_path / "nuit.edf", review(tmp_path / "nuit.edf"), tmp_path / "echelle.json")
    assert result["status"] == "ok" and result["odi"] > 10
    lines = oximetry_lines(result)
    assert len(lines) == 3 and "hors de l'étendue du recalage (1 à 10) : extrapolation" in lines[2]
    figure = render(np.zeros(900, int), 0, False, oximetry=result, versions=version_line("a" * 64, "b" * 64))
    FigureCanvasAgg(figure)
    assert any("extrapolation" in t.get_text() for t in figure.texts)
    assert overlapping(figure) == []
    inside = dict(result, warnings=[w for w in result["warnings"] if "extrapolation" not in w])
    assert len(oximetry_lines(inside)) == 2
    for oxygen in (None, inside):
        page = render(np.zeros(900, int), 0, False, oximetry=oxygen, versions=version_line("a" * 64, "b" * 64))
        FigureCanvasAgg(page)
        assert overlapping(page) == []


def test_a_scale_no_better_than_shhs1_in_cross_validation_is_flagged_in_the_report(tmp_path):
    """Le recalage a averti qu'il ne fait pas mieux que l'échelle de SHHS-1 : le rapport le redit à chaque examen."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from src import centre_session
    from src.centre_report import oximetry_lines, render, version_line
    from src.oximeter_estimate import COEFFICIENTS, learned_ahi

    write_spo2_edf(tmp_path / "nuit.edf", night(6, 40))
    odi_values = np.linspace(1, 10, 12)  # IAH notés = ceux de l'échelle de SHHS-1 : recalage sans gain
    ahi = [learned_ahi(v, COEFFICIENTS) for v in odi_values]
    record = cal.scale_record(cal.fit_scale(odi_values, ahi), odi_values, ahi, "Centre A")
    assert record["cross_validation"]["gap"] <= 0 and any("ne fait pas mieux" in w for w in record["warnings"])
    cal.write_scale(tmp_path / "echelle.json", record)
    result = centre_session.oximetry(tmp_path / "nuit.edf", review(tmp_path / "nuit.edf"), tmp_path / "echelle.json")
    lines = oximetry_lines(result)
    assert len(lines) == 4 and "extrapolation" in lines[2] and lines[3].startswith("Recalage sans gain")
    figure = render(np.zeros(900, int), 0, False, oximetry=result, versions=version_line("a" * 64, "b" * 64))
    FigureCanvasAgg(figure)
    assert any(t.get_text().startswith("Recalage sans gain") for t in figure.texts)
    assert overlapping(figure) == []
    better = dict(record, cross_validation=dict(record["cross_validation"], gap=0.05))
    cal.write_scale(tmp_path / "autre.json", better)
    clean = centre_session.oximetry(tmp_path / "nuit.edf", review(tmp_path / "nuit.edf"), tmp_path / "autre.json")
    assert not any(w.startswith("Recalage sans gain") for w in clean["warnings"])
    bare = dict(record, cross_validation={"gap": -0.01})  # écart sans ses deux κ : alerte sans chiffres
    cal.write_scale(tmp_path / "nue.json", bare)
    plain = centre_session.oximetry(tmp_path / "nuit.edf", review(tmp_path / "nuit.edf"), tmp_path / "nue.json")
    assert "Recalage sans gain sur l'échelle de SHHS-1 en validation croisée : à vérifier." in plain["warnings"]


def test_a_scale_learned_with_another_channel_profile_is_not_applied(tmp_path):
    from src import centre_session
    from src.centre_report import render
    from src.data.centre_edf import mapping_sha256

    write_spo2_edf(tmp_path / "nuit.edf", night(6, 20), label="Pulse Ox")
    odi_values = np.linspace(1, 40, 12)
    other = mapping_sha256({"SpO2": "SaO2"})  # échelle d'un autre profil de voies
    cal.write_scale(
        tmp_path / "echelle.json", cal.scale_record([0.0, 1.0], odi_values, odi_values, "Centre B", None, other)
    )
    result = centre_session.oximetry(
        tmp_path / "nuit.edf", review(tmp_path / "nuit.edf", {"SpO2": "Pulse Ox"}), tmp_path / "echelle.json"
    )
    assert result["status"] == "ok" and result["centre_nights"] is None and result["scale_skipped"] == "Centre B"
    assert result["scale_sha256"] is None and any("SHHS-1" in w for w in result["warnings"])
    texts = [t.get_text() for t in render(np.zeros(20, int), 0, False, oximetry=result).texts]
    assert any("Échelle de SHHS-1 (« Centre B » : autre profil de voies)" in t for t in texts)
    same = mapping_sha256({"SpO2": "Pulse Ox"})
    (tmp_path / "echelle.json").unlink()
    cal.write_scale(
        tmp_path / "echelle.json", cal.scale_record([0.0, 1.0], odi_values, odi_values, "Centre B", None, same)
    )
    applied = centre_session.oximetry(
        tmp_path / "nuit.edf", review(tmp_path / "nuit.edf", {"SpO2": "Pulse Ox"}), tmp_path / "echelle.json"
    )
    assert applied["centre_nights"] == 12 and applied["scale_centre"] == "Centre B" and applied["scale_skipped"] is None


def test_two_spo2_channels_with_the_same_label_are_ambiguous_not_absent(tmp_path):
    """Deux voies « SpO2 » : refus « ambiguë » avec leurs numéros, pas « aucune voie reconnue » ; le numéro tranche."""
    channels = [("ECG", "uV", night(5, 20)), ("SpO2", "%", night(5, 20)), ("SpO2", "%", night(5, 20))]
    double = refused(tmp_path, channels)
    assert double["status"] == "ambigue" and "voies 2, 3" in double["reason"] and double["severity"] is None
    chosen = refused(tmp_path, channels, {"SpO2": 3})
    assert chosen["status"] == "ok" and chosen["interpretable"]


def test_the_commands_take_a_channel_number_when_two_spo2_channels_share_a_label(tmp_path, capsys):
    """`--channel 3` désigne la voie par son numéro ; le nom seul reste ambigu et la commande s'arrête sans chiffre."""
    import scripts.estimate_ahi_oximeter as cli

    path = tmp_path / "nuit.edf"
    write_edf(path, [("ECG", "uV", night(5, 20)), ("SpO2", "%", night(5, 20)), ("SpO2", "%", night(5, 20))])
    with pytest.raises(SystemExit, match="voies 2, 3"):
        cli.main([str(path)])
    assert cli.main([str(path), "--channel", "3"])["status"] == "ok"


def test_a_channel_number_beyond_the_edf_is_named_in_the_refusal(tmp_path):
    from src.oximetry_check import measure

    write_spo2_edf(tmp_path / "nuit.edf", night(6, 40))
    result = measure(tmp_path / "nuit.edf", {"SpO2": 9})
    assert result["status"] == "absente" and "voie 9 inexistante" in result["reason"]
