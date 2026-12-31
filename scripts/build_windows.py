"""Assemblage Windows x64 depuis le Python et les distributions de l'environnement validé."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path
from uuid import uuid4

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "prive" / "windows"
BASE = Path(sys.base_prefix)
WHEELS = Path(sys.prefix) / "Lib/site-packages"
FILES = (
    "scripts/sleepfm_desktop.py",
    "scripts/check_centre_edf.py",
    "scripts/predict_centre_osf.py",
    "scripts/fit_centre_osf.py",
    "src/centre_session.py",
    "src/centre_adaptation.py",
    "src/centre_report.py",
    "src/version.py",
    "src/app_log.py",
    "src/errors.py",
    "src/data/centre_edf.py",
    "src/data/osf_input.py",
    "src/data/osf_physionet2018.py",
    "src/data/extract_physionet2018.py",
    "src/data/cache_contract.py",
    "src/models/osf_vit1d.py",
    "scripts/estimate_ahi_oximeter.py",
    "scripts/recalibrate_oximeter.py",
    "src/oximeter_estimate.py",
    "src/oximeter_calibration.py",
    "src/oximetry_check.py",
    "src/user_data.py",
    "src/data/oximetry.py",
    "src/data/ahi.py",
    "src/data/respiratory_events.py",
    "src/data/nsrr_signals.py",
    "src/data/nsrr_channels.py",
    "docs/plans/Plan adaptation locale EDF 16-12.md",
    "docs/INTERFACE.md",
    "docs/INTERFACE.en.md",
    "docs/ADAPTATION_LOCALE.md",
    "docs/PREDICTION_EDF.md",
    "docs/IMPORT_EDF.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "third_party/osf/LICENSE",
    "third_party/osf/osf_backbone.pth",
    "prive/centre_osf_v1/ridge.npz",
    "prive/centre_osf_v1/ridge.sha256",
    "docs/INSTALLATION_WINDOWS.md",
    "docs/INSTALLATION_WINDOWS.en.md",
    "docs/ERREURS.md",
    "docs/CONFIDENTIALITE.md",
    "docs/DROITS_DONNEES.md",
    "docs/ACKNOWLEDGEMENTS.md",
    "docs/images/interface_controle.png",
    "docs/images/interface_relecture.png",
)
RIDGE = "280376d39deb61a10f510c20ed1e15b2b3e154c6def7427ce6f986e23b6d6777"
OSF = "c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dependencies():
    todo = "numpy scipy torch matplotlib threadpoolctl einops h5py mne tqdm".split()
    found = {}
    while todo:
        key = canonicalize_name(todo.pop())
        if key in found:
            continue
        pkg = distribution(key)
        found[key] = pkg
        for line in pkg.requires or ():
            req = Requirement(line)
            if not req.marker or req.marker.evaluate({"extra": ""}):
                todo.append(req.name)
    return found


def lock_differences(inventory, lock_text):
    """Écarts entre les versions embarquées et `requirements-lock-windows.txt` : absente du verrou ou autre version."""
    pinned = {}
    for line in lock_text.splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, version = line.split("==", 1)
            pinned[canonicalize_name(name)] = version.strip()
    return [
        f"{name} {version} (verrou : {pinned.get(name, 'absent')})"
        for name, version in sorted(inventory.items())
        if pinned.get(name) != version
    ]


def include(path):
    return not set(path.parts).intersection(
        {"tests", "__pycache__", "test", "idlelib", "ensurepip"}
    ) and path.suffix not in {".pyc", ".pdb", ".lib", ".edf", ".rec", ".npz", ".pt", ".pth", ".joblib", ".env"}


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def install_crt(py):
    compiler = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/2022/BuildTools/VC/Redist/MSVC"
    folders = sorted(compiler.glob("*/x64/Microsoft.VC143.CRT"))
    if not folders:
        raise RuntimeError("Visual C++ 2022 x64 Redistributable requis pour la construction")
    for dll in folders[-1].glob("*.dll"):
        copy(dll, py / dll.name)


def stage(dest):
    if sys.version_info[:2] != (3, 12) or sys.platform != "win32" or sys.maxsize < 2**32:
        raise RuntimeError("Python 3.12 Windows x64 requis")
    if sha(ROOT / "prive/centre_osf_v1/ridge.npz") != RIDGE or sha(ROOT / "third_party/osf/osf_backbone.pth") != OSF:
        raise RuntimeError("Empreinte de modèle inattendue")
    if (ROOT / "prive/centre_osf_v1/ridge.sha256").read_text("ascii").strip() != RIDGE:
        raise RuntimeError("Empreinte de sonde absente")
    for item in FILES:
        copy(ROOT / item, dest / item)
    py = dest / "runtime"
    for name in (
        "python.exe",
        "pythonw.exe",
        "python3.dll",
        "python312.dll",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "LICENSE.txt",
    ):
        copy(BASE / name, py / name)
    install_crt(py)
    for folder in ("Lib", "DLLs", "tcl"):
        for src in (BASE / folder).rglob("*"):
            rel = src.relative_to(BASE)
            if "site-packages" not in rel.parts and include(rel) and src.is_file():
                copy(src, py / rel)
    pkgs = dependencies()
    for pkg in pkgs.values():
        for f in pkg.files or ():
            if "include" in f.parts or not include(f):
                continue
            src = Path(pkg.locate_file(f)).resolve()
            if src.is_relative_to(WHEELS) and src.is_file():
                rel = src.relative_to(WHEELS)
                if include(rel):
                    copy(src, py / "Lib/site-packages" / rel)
    (py / "python312._pth").write_bytes(b"Lib\nDLLs\n.\nLib/site-packages\n..\n")
    inventory = {k: v.version for k, v in sorted(pkgs.items())}
    gaps = lock_differences(inventory, (ROOT / "requirements-lock-windows.txt").read_text(encoding="utf-8"))
    if gaps:
        raise RuntimeError("Versions embarquées différentes du verrou Windows : " + " ; ".join(gaps))
    (dest / "versions.json").write_bytes((json.dumps(inventory, indent=2) + "\n").encode())
    copy(ROOT / "docs/INTERFACE.md", dest / "docs/INTERFACE.txt")


def build():
    build_dir = OUT / uuid4().hex[:10]
    payload = build_dir / "app"
    print(build_dir, flush=True)
    stage(payload)
    compile_installer(payload)


def compile_installer(payload):
    build_dir = payload.parent
    print("Runtime copié", flush=True)
    subprocess.run(
        [
            payload / "runtime/python.exe",
            "-I",
            "-B",
            "-c",
            "import tkinter,src.centre_adaptation as a,scripts.recalibrate_oximeter; assert not a.check().problems; "
            "print('Import OK')",
        ],
        cwd=payload,
        env={**os.environ, "SLEEPFM_JOURNAL": str(build_dir / "controle_import.log")},  # hors du paquet
        check=True,
    )
    write_lists(payload)
    compiler = shutil.which("makensis") or Path(os.environ["LOCALAPPDATA"]) / "tauri/NSIS/makensis.exe"
    subprocess.run(
        [compiler, "/V2", "/INPUTCHARSET", "UTF8", f"/DWORK={build_dir}", ROOT / "scripts/sleepfm.nsi"], check=True
    )
    exe = build_dir / "SleepFM-Setup-x64.exe"
    (build_dir / "SHA256.txt").write_bytes(f"{sha(exe)}  {exe.name}\n".encode())
    print(exe, exe.stat().st_size, flush=True)


def write_lists(payload):
    files = sorted(p.relative_to(payload) for p in payload.rglob("*") if "include" not in p.parts and p.is_file())
    for item in files:
        if item.parts[0] != "runtime" and item.as_posix() not in (*FILES, "versions.json", "docs/INTERFACE.txt"):
            raise RuntimeError("Fichier imprévu dans le paquet")
        if "$" in str(item) or (item.parts[0] == "runtime" and not include(item)):
            raise RuntimeError("Fichier non autorisé dans le paquet")
    dirs = sorted({d for p in files for d in p.parents}, reverse=True)
    lines = [f'Delete "$INSTDIR\\app\\{p}"' for p in files]
    lines.extend(f'RMDir "$INSTDIR\\app\\{d}"' for d in dirs if str(d) != ".")
    text = "\n".join(lines) + "\n"
    (payload.parent / "remove.nsh").write_bytes(text.encode("utf-8-sig"))


if __name__ == "__main__":
    build()
