from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from climate_dsge.irf import compare, model_irfs, read_irf_csv, write_irf_csv
from climate_dsge.modfile import read_mod
from climate_dsge.solver import solve_mod
from tests.conftest import MODEL
from validation.check_dynare import ATOL, DYNARE, IRF_RUNS, check


@pytest.mark.parametrize("csv_name", IRF_RUNS)
def test_python_reproduces_dynare(csv_name: str) -> None:
    if not (DYNARE / csv_name).exists():
        pytest.skip(f"{csv_name} not saved yet: run the matching .m script in Octave")
    result = check(csv_name)
    mod = read_mod(MODEL, defines=IRF_RUNS[csv_name])
    assert not result.only_in_first and not result.only_in_second
    assert result.n_values == len(mod.shock_variances) * len(mod.irf_variables) * mod.irf_periods
    assert result.max_abs_diff <= ATOL


def test_csv_round_trip(tmp_path: Path) -> None:
    mod = read_mod(MODEL)
    frame = model_irfs(mod, solve_mod(mod)).drop_duplicates(["shock", "variable", "quarter"])  # one is listed twice
    write_irf_csv(frame, tmp_path / "irfs.csv")
    back = read_irf_csv(tmp_path / "irfs.csv")
    assert compare(frame, back).matches(1e-12)


def test_compare_reports_missing_series() -> None:
    first = pd.DataFrame({"shock": ["e", "e"], "variable": ["y", "x"], "quarter": [1, 1], "value": [0.1, 0.2]})
    second = first.iloc[:1]
    result = compare(first, second)
    assert result.only_in_first == [("e", "x")]
    assert not result.matches()
