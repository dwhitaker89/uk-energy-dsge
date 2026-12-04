"""World price shock paths (models/levy-reform/price_shocks.py)."""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "models" / "levy-reform" / "price_shocks.py"


@pytest.fixture(scope="module")
def shocks() -> ModuleType:
    spec = importlib.util.spec_from_file_location("price_shocks_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def level_of(eps: np.ndarray, rho: float) -> np.ndarray:
    """The world price path an AR(1) with persistence rho gives from the shock series."""
    level = np.zeros_like(eps)
    for t, e in enumerate(eps):
        level[t] = (rho * level[t - 1] if t else 0.0) + e
    return level


def test_ten_percent_is_one_shock_that_fades(shocks: ModuleType) -> None:
    eps = shocks.world_path("ten_percent", 0.9)
    assert eps[0] == pytest.approx(0.1)
    assert not eps[1:].any()


def test_doubling_holds_for_a_year_then_fades(shocks: ModuleType) -> None:
    level = level_of(shocks.world_path("doubling", 0.9), 0.9)
    assert level[:4] == pytest.approx([math.log(2)] * 4)
    assert level[4] == pytest.approx(math.log(2) * 0.9)
    assert level[-1] < 1e-4


def test_fear_is_a_gas_scenario_only(shocks: ModuleType) -> None:
    assert ("oil", "doubling_fear") not in shocks.RUNS
    assert {("gas", "doubling_fear"), ("oil", "doubling"), ("gas", "ten_percent")} <= set(shocks.RUNS)
