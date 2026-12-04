from __future__ import annotations

from pathlib import Path

import pytest

from climate_dsge.__main__ import main
from tests.conftest import MODEL


def test_info(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["info", str(MODEL)]) == 0
    assert "Blanchard-Kahn satisfied: 382 stable roots" in capsys.readouterr().out


AR1 = """
var y;
varexo e;
parameters rho;
rho = 0.8;
model(linear);
y = rho*y(-1) + e;
end;
shocks;
var e = 0.01;
end;
"""


def test_irf_then_compare(tmp_path: Path) -> None:
    model = tmp_path / "ar1.mod"
    model.write_text(AR1)
    first, second = tmp_path / "a.csv", tmp_path / "b.csv"
    assert main(["irf", str(model), "--out", str(first)]) == 0
    assert main(["irf", str(model), "--set", "rho=0.5", "--out", str(second)]) == 0
    assert main(["compare", str(first), str(first)]) == 0
    assert main(["compare", str(first), str(second)]) == 1


def test_bad_model_returns_an_error_code(tmp_path: Path) -> None:
    bad = tmp_path / "bad.mod"
    bad.write_text("var y; varexo e; model; y = e; end;")
    assert main(["info", str(bad)]) == 2
