"""The results tables in README.md, docs/interventions.md and docs/evidence-note.md are what
write_cbp_tables.py builds from the outputs."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [ROOT / "models" / "levy-reform" / "write_cbp_tables.py"]


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.stem)
def test_document_tables_match_the_outputs(script: Path) -> None:
    spec = importlib.util.spec_from_file_location(script.stem, script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path, tables in module.TABLES.items():
        text = path.read_text()
        assert module.render(text, tables) == text, f"{path.name} tables are stale: run {script.name}"


def test_charts_match_the_outputs() -> None:
    script = ROOT / "models" / "levy-reform" / "write_cbp_charts.py"
    spec = importlib.util.spec_from_file_location(script.stem, script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path, svg in module.charts().items():
        assert path.read_text() == svg, f"{path.name} is stale: run {script.name}"
