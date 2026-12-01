"""Copies des archives `results/*.json` lisibles par un lecteur JSON strict.

Trois archives historiques contiennent une valeur non finie (`NaN` ou `Infinity`), que Python écrit
par défaut mais que la norme JSON refuse. Les originaux sont empreintés et ne changent pas. Ce script
écrit à côté une copie dans `results/strict/`, avec `null` à la place de chaque valeur non finie et la
liste de ces valeurs, avec l'empreinte de l'original.

    python scripts/export_strict_json.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.cache_contract import file_sha256, write_json_atomic  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = RESULTS / "strict"


def strict(value, path: str = "$") -> tuple[object, list[dict]]:
    """(valeur avec `null` à la place des flottants non finis, liste des remplacements)."""
    if isinstance(value, float) and not math.isfinite(value):
        return None, [{"path": path, "original": repr(value)}]
    if isinstance(value, dict):
        out, found = {}, []
        for key, item in value.items():
            out[key], sub = strict(item, f"{path}.{key}")
            found += sub
        return out, found
    if isinstance(value, list):
        out, found = [], []
        for index, item in enumerate(value):
            converted, sub = strict(item, f"{path}[{index}]")
            out.append(converted)
            found += sub
        return out, found
    return value, []


def export(source: Path, out_dir: Path = OUT) -> Path | None:
    """Écrit la copie stricte si `source` contient une valeur non finie ; sinon rien."""
    converted, found = strict(json.loads(source.read_text(encoding="utf-8")))
    if not found:
        return None
    target = out_dir / source.name
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json_atomic(
        target,
        {
            "source": source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else source.name,
            "source_sha256": file_sha256(source),
            "non_finite_replaced_by_null": found,
            "data": converted,
        },
    )
    return target


def main() -> None:
    for source in sorted(RESULTS.glob("*.json")):
        target = export(source)
        if target:
            print(f"{source.name} -> {target.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
