"""Les notebooks NSRR archivés s'arrêtent avant tout accès au réseau ou à un secret."""

import json
from pathlib import Path

import pytest

NOTEBOOKS = Path(__file__).resolve().parents[1] / "notebooks"


@pytest.mark.parametrize("name", ["sleepfm_nsrr_embeddings.ipynb", "sleepfm_nsrr_shhs1_embeddings.ipynb"])
def test_first_code_cell_stops_the_notebook(name):
    cells = json.loads((NOTEBOOKS / name).read_text(encoding="utf-8"))["cells"]
    first = next("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    with pytest.raises(RuntimeError, match="archivé"):
        exec(compile(first, name, "exec"), {})
