from __future__ import annotations

import importlib.util
from types import ModuleType

import pandas as pd
import pytest

from climate_dsge.calibration import CALIBRATED, SupplyUseTable, calibrate, firm_shares, non_energy_firms
from climate_dsge.modfile import read_parameters
from tests.conftest import BASE, PROCESSED, REPO

RECALIBRATED = ("alphaku", "alphahu", "Govbar")  # replaced by the electricity step


def inputs() -> dict[str, pd.DataFrame]:
    names = ("sut_2024", "dukes_gas", "dukes_oil", "capital_stocks", "dwellings_gfcf")
    return {n: pd.read_csv(PROCESSED / f"{n}.csv") for n in names}


def test_reproduces_every_data_based_parameter_in_the_base() -> None:
    data = inputs()
    base = read_parameters(BASE)
    cal = calibrate(
        SupplyUseTable(data["sut_2024"]),
        data["dukes_gas"],
        data["dukes_oil"],
        data["capital_stocks"],
        data["dwellings_gfcf"],
        {k: base[k] for k in ("beta", "delta", "eta")},
    )
    kept = [k for k in CALIBRATED if k not in RECALIBRATED]
    assert {k: cal.parameters[k] for k in kept} == {k: base[k] for k in kept}
    assert cal.depreciation.mean() == pytest.approx(0.104, abs=0.001)


def test_without_the_markup_the_shares_are_pure_cost_shares() -> None:
    shares = firm_shares(non_energy_firms(SupplyUseTable(inputs()["sut_2024"])), eta=float("inf"))
    # the values with no markup
    assert {k: round(shares[k], 4) for k in ("alphaq", "alphab", "alphakq")} == {
        "alphaq": 0.0295,
        "alphab": 0.2680,
        "alphakq": 0.2817,
    }


def load_build_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_inputs", REPO / "data" / "build_calibration_inputs.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_raw_files_give_the_committed_inputs() -> None:
    build = load_build_script()
    if not build.SUT_FILE.exists():
        pytest.skip("raw files not downloaded: run `python cli.py fetch`")
    pd.testing.assert_frame_equal(build.sut_values(), inputs()["sut_2024"], check_dtype=False)
    pd.testing.assert_frame_equal(build.capital_stocks(), inputs()["capital_stocks"], check_dtype=False)
    for name, extract in (
        ("electricity_generation", build.electricity_generation),
        ("power_gas_price", build.power_gas_price),
    ):
        pd.testing.assert_frame_equal(extract(), pd.read_csv(PROCESSED / f"{name}.csv"), check_dtype=False)
