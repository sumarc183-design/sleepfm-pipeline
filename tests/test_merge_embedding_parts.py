"""Fusion des parties Kaggle : manifeste commun, doublons identiques seulement, chemins à plat."""

import json
import zipfile

import pytest

from scripts import merge_embedding_parts as merge

MANIFEST = {"cohort": "mesa", "subjects_sha256": "abc"}
# Listes d'identifiants NSRR gardées hors du dépôt (accord NSRR, section 5, relu le 9-12) : test local seulement.
if not (merge.ROOT / "configs/nsrr_mesa_subjects.json").exists():
    pytest.skip("listes NSRR privées absentes (configs/NSRR_LISTES.md)", allow_module_level=True)
SUBJECTS = json.loads((merge.ROOT / "configs/nsrr_mesa_subjects.json").read_text(encoding="utf-8"))["subjects"]


def part(tmp_path, name, files, manifest=MANIFEST):
    path = tmp_path / name
    with zipfile.ZipFile(path, "w") as archive:
        if manifest is not None:
            archive.writestr("manifest.json", json.dumps(manifest))
        for file_name, data in files.items():
            archive.writestr(file_name, data)
    return path


def night(subject, data=b"npz"):
    return {f"{subject}.npz": data, f"{subject}.json": b"{}"}


def test_parts_are_merged_and_coverage_reported(tmp_path):
    a = part(tmp_path, "p0.zip", night(SUBJECTS[0]) | {"run_status.json": b"{}"})
    b = part(tmp_path, "p1.zip", night(SUBJECTS[1]) | {f"{SUBJECTS[2]}.skipped": b"EDF tronque"})
    report = merge.merge([a, b], tmp_path / "out")
    assert report["done"] == 2 and report["rejected"] == 1
    assert len(report["missing"]) == len(SUBJECTS) - 3
    assert not (tmp_path / "out" / "run_status.json").exists()  # recalculé ensuite par embed_nsrr
    assert json.loads((tmp_path / "out" / "manifest.json").read_text()) == MANIFEST


@pytest.mark.parametrize(
    ("second", "match"),
    [
        ({"files": night(SUBJECTS[1]), "manifest": MANIFEST | {"subjects_sha256": "autre"}}, "manifeste"),
        ({"files": night(SUBJECTS[0], b"autre calcul")}, "différent entre"),
        ({"files": {"../evil.npz": b"x"}}, "chemins refusés"),
        ({"files": night(SUBJECTS[1]), "manifest": None}, "manifest.json absent"),
        ({"files": {"notes.txt": b"x"}}, "inattendu"),
    ],
)
def test_inconsistent_parts_are_refused_before_writing(tmp_path, second, match):
    a = part(tmp_path, "p0.zip", night(SUBJECTS[0]))
    b = part(tmp_path, "p1.zip", second["files"], second.get("manifest", MANIFEST))
    with pytest.raises(ValueError, match=match):
        merge.merge([a, b], tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_identical_duplicate_is_accepted_but_local_conflict_refused(tmp_path):
    a = part(tmp_path, "p0.zip", night(SUBJECTS[0]))
    b = part(tmp_path, "p1.zip", night(SUBJECTS[0]))
    assert merge.merge([a, b], tmp_path / "out")["done"] == 1
    (tmp_path / "cpu").mkdir()
    (tmp_path / "cpu" / f"{SUBJECTS[0]}.npz").write_bytes(b"calcul CPU")
    with pytest.raises(ValueError, match="déjà présents et différents"):
        merge.merge([a], tmp_path / "cpu")


def test_merge_one_part_at_a_time_equals_merge_at_once(tmp_path):
    """Audit B4 : fusion partie par partie, même résultat qu'en une fois."""
    a = part(tmp_path, "p0.zip", night(SUBJECTS[0]) | {f"{SUBJECTS[2]}.skipped": b"motif"})
    b = part(tmp_path, "p1.zip", night(SUBJECTS[1]) | night(SUBJECTS[0]))
    merge.merge([a, b], tmp_path / "once")
    merge.merge([a], tmp_path / "steps")
    report = merge.merge([b], tmp_path / "steps")
    assert report["files_written"] == 2  # la nuit déjà fusionnée n'est pas réécrite
    once = {p.name: p.read_bytes() for p in (tmp_path / "once").iterdir()}
    steps = {p.name: p.read_bytes() for p in (tmp_path / "steps").iterdir()}
    assert once == steps and not list((tmp_path / "steps").glob("*.part"))


def test_rattrapage_lists_missing_nights_of_past_parts_only(tmp_path):
    """Audit B5 : nuits ni faites ni rejetées des parties passées, dans l'ordre de la liste."""
    files = night(SUBJECTS[0]) | {f"{SUBJECTS[1]}.skipped": b"motif"} | night(SUBJECTS[400])
    merge.merge([part(tmp_path, "p.zip", files)], tmp_path / "out")
    doc = merge.rattrapage("mesa", tmp_path / "out", [0], "panne")
    assert doc["subjects"] == SUBJECTS[2:400] and doc["parts"] == [0] and doc["reason"] == "panne"
    assert merge.rattrapage("mesa", tmp_path / "out", [1], "x")["subjects"] == SUBJECTS[401:800]


def test_rattrapage_of_20_11_is_regenerated_identically():
    """La liste du 20-11 (141 nuits de la partie 0) est celle que l'outil produit."""
    frozen = json.loads((merge.ROOT / "configs/nsrr_mesa_rattrapage.json").read_text(encoding="utf-8"))
    assert frozen["parts"] == [0] and len(frozen["subjects"]) == 141
    assert set(frozen["subjects"]) <= set(SUBJECTS[:400])
    assert frozen["subjects"] == [s for s in SUBJECTS[:400] if s in set(frozen["subjects"])]  # ordre de la liste


@pytest.mark.parametrize(
    ("files", "match"),
    [
        ({f"{SUBJECTS[0]}.npz": b"npz"}, "pas tous deux présents"),
        (night(SUBJECTS[0]) | {f"{SUBJECTS[0]}.skipped": b"motif"}, "à la fois extraite et rejetée"),
    ],
)
def test_incoherent_night_is_refused(tmp_path, files, match):
    """Audit indépendant 4 : couverture jamais gonflée par une paire incomplète ou un double statut."""
    with pytest.raises(ValueError, match=match):
        merge.merge([part(tmp_path, "p.zip", files)], tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_rejection_conflicting_with_local_night_is_refused(tmp_path):
    merge.merge([part(tmp_path, "a.zip", night(SUBJECTS[0]))], tmp_path / "out")
    with pytest.raises(ValueError, match="à la fois extraite et rejetée"):
        merge.merge([part(tmp_path, "b.zip", {f"{SUBJECTS[0]}.skipped": b"motif"})], tmp_path / "out")


def test_part_order_follows_shhs1_sample_and_mesa_list():
    # SHHS-1 : parties découpées dans l'échantillon du 24-11 ; MESA : dans la liste figée (audit du 24-11).
    sample = json.loads((merge.ROOT / "configs/nsrr_shhs1_sample1600.json").read_text(encoding="utf-8"))["subjects"]
    mesa = json.loads((merge.ROOT / "configs/nsrr_mesa_subjects.json").read_text(encoding="utf-8"))["subjects"]
    assert merge.part_order("shhs1") == sample
    assert merge.part_order("mesa") == mesa


def test_shhs1_rattrapage_limited_to_sample_part(tmp_path):
    sample = merge.part_order("shhs1")
    (tmp_path / f"{sample[0]}.npz").write_bytes(b"")
    (tmp_path / f"{sample[0]}.json").write_text("{}", encoding="utf-8")
    out = merge.rattrapage("shhs1", tmp_path, [0], "essai")
    assert out["subjects"] == sample[1:400]


def test_part_order_finds_psgaudio_frozen_list():
    from scripts.merge_embedding_parts import part_order

    assert len(part_order("psgaudio")) == 287
    assert len(part_order("shhs1")) == 1600 and len(part_order("mesa")) == 2056
