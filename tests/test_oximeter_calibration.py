"""Recalage de l'échelle de l'oxymètre sur les nuits notées d'un centre."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import estimate_ahi_oximeter as estimate_cli  # noqa: E402
from scripts import recalibrate_oximeter as cli  # noqa: E402
from scripts.evaluate_odi_calibration import fit  # noqa: E402
from src import oximeter_calibration as cal  # noqa: E402
from src.errors import InputError
from tests.test_oximeter_estimate import night, write_spo2_edf  # noqa: E402


def test_the_fit_is_the_one_of_the_single_pass():
    rng = np.random.default_rng(0)
    odi_values = rng.gamma(2, 8, 60)
    ahi = np.expm1(0.3 + 0.9 * np.log1p(odi_values) + rng.normal(0, 0.3, 60)).clip(0)
    assert cal.fit_scale(odi_values, ahi) == fit(odi_values, ahi)


def test_an_exact_relation_is_recovered():
    odi_values = np.linspace(1, 60, 20)
    coefficients = cal.fit_scale(odi_values, np.expm1(0.2 + 1.1 * np.log1p(odi_values)))
    assert coefficients == pytest.approx([0.2, 1.1])


@pytest.mark.parametrize(
    ("odi_values", "ahi", "message"),
    [
        (np.arange(9.0), np.arange(9.0), "Au moins 10"),
        (np.full(12, 5.0), np.arange(12.0), "identique"),
        (np.arange(12.0), np.full(12, 15.0), "IAH noté identique"),  # dix IAH de référence à 15 : pente nulle
        (np.arange(12.0) - 1, np.arange(12.0), "positifs"),
        (np.arange(12.0), np.arange(11.0), "par nuit"),
    ],
)
def test_unusable_tables_are_refused(odi_values, ahi, message):
    with pytest.raises(ValueError, match=message):
        cal.fit_scale(odi_values, ahi)


def test_scale_file_round_trip_and_refusals(tmp_path):
    odi_values = np.linspace(1, 40, 12)
    record = cal.scale_record(cal.fit_scale(odi_values, 2 * odi_values), odi_values, 2 * odi_values, "Centre A")
    assert record["nights"] == 12 and "moins que les 50" in record["warnings"][0]
    assert record["centre"] == "Centre A" and record["patients"] is None and "Patients" in record["warnings"][1]
    path = tmp_path / "echelle.json"
    cal.write_scale(path, record)
    assert cal.load_scale(path) == record
    for bad in (
        [],
        {"schema": 2, "coefficients": [1.0], "nights": 12},
        {**record, "nights": 3},
        {**record, "schema": 1},
        {**record, "schema": 2},  # sans profil de voies
        {**record, "profile_sha256": "profil"},
        {**record, "coefficients": [0.0, -1.87]},
        {**record, "coefficients": [0.0, float("nan")]},
        {**record, "centre": "../autre"},
    ):
        path.write_text(json.dumps(bad), encoding="utf-8")
        cal.seal_path(path).write_text(cal.fingerprint(path), encoding="ascii")  # sceau valide : seul le contenu fautif
        with pytest.raises(ValueError, match="format|antérieure|Coefficients|Pente|centre"):
            cal.load_scale(path)


def test_a_scale_changed_or_copied_outside_the_tool_is_refused(tmp_path):
    odi_values = np.linspace(1, 40, 12)
    path = tmp_path / "echelle.json"
    cal.write_scale(path, cal.scale_record([0.0, 1.0], odi_values, odi_values, "Centre A"))
    assert cal.load_scale(path)["centre"] == "Centre A"
    path.write_text(path.read_text(encoding="utf-8").replace("Centre A", "Centre B"), encoding="utf-8")
    with pytest.raises(ValueError, match="modifiée"):
        cal.load_scale(path)
    copy = tmp_path / "copie.json"
    copy.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="Sceau"):
        cal.load_scale(copy)


def test_a_centre_recalibrates_then_estimates(tmp_path, capsys):
    rows = ["edf,iah"]
    for i, rate in enumerate((2, 4, 6, 8, 10, 14, 18, 22, 26, 30, 36, 42)):
        write_spo2_edf(tmp_path / f"n{i}.edf", night(5, rate))
        rows.append(f"n{i}.edf,{2 * rate}")
    write_spo2_edf(tmp_path / "courte.edf", night(2, 10))  # moins de 4 h : écartée
    rows.append("courte.edf,20")
    write_spo2_edf(tmp_path / "plate.edf", np.full(5 * 3600, 96.0))  # capteur figé : refusée au contrôle
    rows.append("plate.edf,10")
    (tmp_path / "nuits.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    out = tmp_path / "echelle.json"
    summary = cli.main([str(tmp_path / "nuits.csv"), "--centre", "Centre A", "--out", str(out)])
    assert summary["nights"] == 12 and summary["excluded_not_interpretable"] == 1 and summary["unreadable"] == 0
    assert summary["refused_reasons"] == {"voie SpO2 refusée : signal constant": 1}
    assert str(tmp_path) not in out.read_text(encoding="utf-8") and "n0" not in out.read_text(encoding="utf-8")
    capsys.readouterr()
    write_spo2_edf(tmp_path / "nouvelle.edf", night(6, 20))
    result = estimate_cli.main([str(tmp_path / "nouvelle.edf"), "--scale", str(out)])
    assert result["estimated_ahi"] == pytest.approx(2 * result["odi"], rel=0.1)
    assert "Échelle recalée sur 12 nuits notées du centre." in result["warnings"]
    with pytest.raises(SystemExit):
        cli.main([str(tmp_path / "nuits.csv"), "--centre", "Centre A", "--out", str(out)])  # pas d'écrasement


def test_a_bad_table_is_refused(tmp_path):
    (tmp_path / "nuits.csv").write_text("edf,iah\nn0.edf,abc\n", encoding="utf-8")
    with pytest.raises(InputError, match="ligne 2"):
        cli.read_nights(tmp_path / "nuits.csv")
    (tmp_path / "nuits.csv").write_text("fichier,iah\n", encoding="utf-8")
    with pytest.raises(InputError, match="Colonnes"):
        cli.read_nights(tmp_path / "nuits.csv")


def table(tmp_path, rows, header="edf,iah"):
    (tmp_path / "nuits.csv").write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return tmp_path / "nuits.csv"


def test_an_inverted_relation_is_refused():
    odi_values = np.linspace(1, 40, 12)
    with pytest.raises(ValueError, match="Pente"):
        cal.fit_scale(odi_values, 50 - odi_values)
    with pytest.raises(ValueError, match="Pente"):
        cal.scale_record([0.0, -1.87], odi_values, odi_values, "Centre A")
    with pytest.raises(ValueError, match="Pente"):
        cal.scale_record([2.77, 2.7e-15], odi_values, odi_values, "Centre A")  # nulle aux arrondis près


def test_two_nights_copied_ten_times_stay_two_nights(tmp_path):
    """Cas de l'audit du 28 : deux EDF répétés cinq fois chacun, IAH inversés."""
    write_spo2_edf(tmp_path / "a.edf", night(5, 10))
    write_spo2_edf(tmp_path / "b.edf", night(5, 30))
    with pytest.raises(InputError, match="cité deux fois"):
        cli.read_nights(table(tmp_path, ["a.edf,40", "b.edf,5", "a.edf,40"]))
    with pytest.raises(InputError, match="cité deux fois"):
        cli.read_nights(table(tmp_path, ["a.edf,40", "./a.edf,40"]))
    (tmp_path / "copie.edf").write_bytes((tmp_path / "a.edf").read_bytes())
    with pytest.raises(InputError, match="Même EDF sous deux noms"):
        cli.read_nights(table(tmp_path, ["a.edf,40", "copie.edf,40"]))


def test_distinct_patients_are_counted_when_given(tmp_path):
    rows = []
    for i, rate in enumerate((2, 4, 6, 8, 10, 14, 18, 22, 26, 30, 36, 42)):
        write_spo2_edf(tmp_path / f"n{i}.edf", night(5, rate))
        rows.append(f"n{i}.edf,{2 * rate},P{i % 6}")
    with pytest.raises(SystemExit):
        cli.main([str(table(tmp_path, rows, "edf,iah,patient")), "--centre", "A", "--out", str(tmp_path / "e.json")])
    rows = [f"n{i}.edf,{r.split(',')[1]},P{i}" for i, r in enumerate(rows)]
    summary = cli.main(
        [str(table(tmp_path, rows, "edf,iah,patient")), "--centre", "A", "--out", str(tmp_path / "e.json")]
    )
    assert summary["patients"] == 12 and summary["nights"] == 12
    assert summary["cross_validation"]["method"].startswith("un patient")
    with pytest.raises(InputError, match="Patient manquant"):
        cli.read_nights(table(tmp_path, ["n0.edf,4,"], "edf,iah,patient"))


def test_a_centre_name_is_required_and_has_no_path(tmp_path):
    with pytest.raises(SystemExit):
        cli.main([str(table(tmp_path, [])), "--out", str(tmp_path / "e.json")])
    with pytest.raises(ValueError):
        cal.centre_name("C:/prive/centre")


def test_an_odi_outside_the_calibrated_range_is_flagged():
    from src import oximeter_estimate as ox

    result = ox.estimate(night(6, 40), 1.0, (0.0, 1.0), 12, (1.0, 20.0))
    assert any("hors de l'étendue du recalage" in w for w in result.warnings)
    inside = ox.estimate(night(6, 10), 1.0, (0.0, 1.0), 12, (1.0, 20.0))
    assert not any("hors de l'étendue" in w for w in inside.warnings)


def test_a_bad_table_stops_the_command_with_its_message(tmp_path, capsys):
    (tmp_path / "nuits.csv").write_text("fichier,iah\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cli.main([str(tmp_path / "nuits.csv"), "--centre", "A", "--out", str(tmp_path / "e.json")])
    assert "Colonnes attendues" in capsys.readouterr().err


def test_nights_refused_by_the_application_are_refused_by_the_recalibration_and_the_command(tmp_path, capsys):
    """Dix nuits avec 20 % des valeurs à la borne haute : l'application, la commande et le recalage les refusent."""
    from src.oximetry_check import measure

    rows = []
    for i, rate in enumerate((2, 4, 6, 8, 10, 14, 18, 22, 26, 30)):
        spo2 = night(5, rate)
        spo2[: spo2.size // 5] = 100.0  # borne haute de l'EDF
        write_spo2_edf(tmp_path / f"n{i}.edf", spo2)
        rows.append(f"n{i}.edf,{2 * rate}")
    assert measure(tmp_path / "n0.edf")["reason"] == "voie SpO2 refusée : valeurs aux bornes"
    with pytest.raises(SystemExit):
        cli.main([str(table(tmp_path, rows)), "--centre", "A", "--out", str(tmp_path / "e.json")])
    err = capsys.readouterr().err
    assert "10 refusées au contrôle" in err and "10 × voie SpO2 refusée : valeurs aux bornes" in err
    assert not (tmp_path / "e.json").exists()
    with pytest.raises(SystemExit, match="valeurs aux bornes"):
        estimate_cli.main([str(tmp_path / "n0.edf")])


def test_the_scale_keeps_the_channel_profile_of_the_recalibration(tmp_path):
    from src.data.centre_edf import mapping_sha256

    rows = []
    for i, rate in enumerate((2, 4, 6, 8, 10, 14, 18, 22, 26, 30, 36, 42)):
        write_spo2_edf(tmp_path / f"n{i}.edf", night(5, rate), label="Pulse Ox")
        rows.append(f"n{i}.edf,{2 * rate}")
    (tmp_path / "profil.json").write_text('{"SpO2": "Pulse Ox"}', encoding="utf-8")
    nights = table(tmp_path, rows)
    out = tmp_path / "echelle.json"
    summary = cli.main([str(nights), "--centre", "A", "--profil", str(tmp_path / "profil.json"), "--out", str(out)])
    assert summary["nights"] == 12 and summary["profile_sha256"] == mapping_sha256({"SpO2": "Pulse Ox"})
    assert cal.load_scale(out)["profile_sha256"] == mapping_sha256({"SpO2": "Pulse Ox"})
    by_channel = cli.main([str(nights), "--centre", "A", "--channel", "Pulse Ox", "--out", str(tmp_path / "b.json")])
    assert by_channel["profile_sha256"] == summary["profile_sha256"]  # --channel vaut le profil {"SpO2": voie}
    with pytest.raises(SystemExit):
        cli.main([str(nights), "--centre", "A", "--profil", "p.json", "--channel", "X", "--out", str(tmp_path / "c")])


def test_the_installed_commands_exit_with_zero_after_a_successful_run(tmp_path, capsys):
    """Une commande installée sort avec le code que rend sa fonction : un dictionnaire y donnerait 1."""
    import subprocess
    import tomllib

    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert scripts["sleepfm-oximeter"] == "scripts.estimate_ahi_oximeter:command"
    assert scripts["sleepfm-recalibrate"] == "scripts.recalibrate_oximeter:command"
    rows = []
    for i, rate in enumerate((2, 4, 6, 8, 10, 14, 18, 22, 26, 30, 36, 42)):
        write_spo2_edf(tmp_path / f"n{i}.edf", night(5, rate))
        rows.append(f"n{i}.edf,{2 * rate}")
    out = tmp_path / "echelle.json"
    assert cli.command([str(table(tmp_path, rows)), "--centre", "A", "--out", str(out)]) == 0
    assert estimate_cli.command([str(tmp_path / "n3.edf"), "--scale", str(out)]) == 0
    capsys.readouterr()
    for target, args in (
        (scripts["sleepfm-oximeter"], [str(tmp_path / "n3.edf")]),
        (scripts["sleepfm-recalibrate"], [str(tmp_path / "nuits.csv"), "--centre", "A", "--out", str(tmp_path / "b")]),
    ):
        module, function = target.split(":")
        code = f"import sys; from {module} import {function}; sys.exit({function}(sys.argv[1:]))"
        done = subprocess.run([sys.executable, "-c", code, *args], cwd=ROOT, capture_output=True)
        assert done.returncode == 0, done.stderr.decode(errors="replace")[-400:]


def test_quadratic_kappa_matches_scikit_learn():
    from sklearn.metrics import cohen_kappa_score

    from src.data.ahi import severity

    rng = np.random.default_rng(0)
    ahi, estimate = rng.uniform(0, 60, 80), rng.uniform(0, 60, 80)
    expected = cohen_kappa_score(severity(ahi), severity(estimate), labels=[0, 1, 2, 3], weights="quadratic")
    assert cal.quadratic_kappa(ahi, estimate) == pytest.approx(expected)
    assert cal.quadratic_kappa([1, 2, 3], [1, 2, 3]) is None  # une seule classe


def test_cross_validation_says_when_the_centre_scale_does_not_beat_shhs1():
    from src.oximeter_estimate import COEFFICIENTS, learned_ahi

    odi_values = np.linspace(1, 40, 30)
    doubled = 2.5 * odi_values  # centre qui note bien plus d'événements que SHHS-1
    record = cal.scale_record(cal.fit_scale(odi_values, doubled), odi_values, doubled, "A", 30)
    check = record["cross_validation"]
    assert check["gap"] > 0 and not any("validation croisée" in w for w in record["warnings"])
    same = np.array([learned_ahi(v) for v in odi_values])  # centre noté exactement comme SHHS-1
    record = cal.scale_record(cal.fit_scale(odi_values, same), odi_values, same, "A", 30)
    assert record["cross_validation"]["kappa_shhs1_scale"] == pytest.approx(1)
    assert any("ne fait pas mieux que celle de SHHS-1" in w for w in record["warnings"])
    assert cal.cross_validation(odi_values, same, COEFFICIENTS)["gap"] <= 0


def test_cross_validation_leaves_a_whole_patient_out():
    """Une autre nuit du même patient ne sert jamais à estimer la sienne : avec des nuits jumelles, laisser une nuit de
    côté garde sa jumelle dans l'apprentissage, laisser le patient de côté non."""
    from src.oximeter_estimate import COEFFICIENTS

    odi_values = np.linspace(1, 40, 30)
    ahi = 2.5 * odi_values
    unique = cal.cross_validation(odi_values, ahi, COEFFICIENTS, [f"P{i}" for i in range(30)])
    assert unique == {**cal.cross_validation(odi_values, ahi, COEFFICIENTS), "method": unique["method"]}
    assert unique["method"].startswith("un patient")
    twins_odi = np.repeat([2.0, 6.0, 12.0, 20.0, 35.0], 2)
    twins_ahi = np.repeat([30.0, 2.0, 40.0, 4.0, 10.0], 2)  # aucune relation d'un patient à l'autre
    by_night = cal.cross_validation(twins_odi, twins_ahi, COEFFICIENTS)
    by_patient = cal.cross_validation(twins_odi, twins_ahi, COEFFICIENTS, np.repeat(list("ABCDE"), 2))
    assert by_patient["kappa_centre_scale"] < by_night["kappa_centre_scale"]
    with pytest.raises(ValueError, match="par nuit"):
        cal.cross_validation(odi_values, ahi, COEFFICIENTS, ["P0"])
