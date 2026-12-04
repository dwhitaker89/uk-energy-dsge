"""Tests for the 2022 back-cast (backcast_2022.py), the run the energy-intensive calibration uses.

The checks are chosen so that a wrong back-cast fails them even when it runs:

- the inputs: the model's wholesale gas price equals the SAP path, and the cap's wholesale costs
  equal Ofgem's allowances, in every quarter they are fed; once the surprises stop the world price
  fades at the model's persistence;
- the cap regimes and shares: Ofgem's six-monthly weights until 2022 Q3, quarterly from 2022 Q4;
  2018-19 wholesale shares in the back-cast economy; 2021's electricity mix;
- the outturns: Ofgem's components and the published caps are read as published, and the EPG
  discounts agree with the gap between CPI gas and the cap, which they are not fitted to;
- direction: higher gas prices raise prices and inflation and cut gas use and GDP; the EPG lowers
  the prices households pay and costs government money.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "models" / "levy-reform"
RAW = ROOT / "data" / "raw"
NEEDED = (
    RAW / "ons-sap-gas-2026" / "systemaveragepriceofgasdataset261126.xlsx",
    RAW / "ons-mm23-2026" / "mm23.csv",
    RAW / "desnz-dukes-2026" / "DUKES_5.6.xlsx",
    RAW / "ofgem-cap-2026" / "default-tariff-cap-level.xlsx",
)
pytestmark = pytest.mark.skipif(
    not all(p.exists() for p in NEEDED), reason="raw downloads missing: run `python cli.py fetch`"
)


def _load(name: str) -> ModuleType:
    key = f"test_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, FOLDER / f"{name}.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        spec.loader.exec_module(module)
    return sys.modules[key]


@pytest.fixture(scope="module")
def bc() -> ModuleType:
    return _load("backcast_2022")


@pytest.fixture(scope="module")
def data(bc: ModuleType) -> dict:
    caps = bc.cap_table()
    bench = bc.benchmarks()
    return {"prices": {"sap": bc.sap_quarterly(), "brent": bc.brent_quarterly()}, "caps": caps, "bench": bench,
            "epg": bc.epg_discounts(caps, bench)}  # fmt: skip


@pytest.fixture(scope="module")
def central(bc: ModuleType, data: dict) -> tuple[pd.DataFrame, dict[str, float]]:
    return bc.run("central", data["prices"], data["caps"], data["epg"])


def test_inputs_are_followed_then_fade(bc: ModuleType, data: dict, central: tuple) -> None:
    frame, p = central
    start = bc.q(bc.START)
    sap = bc.log_path(data["prices"]["sap"], start)
    assert np.allclose(frame.loc[sap.index, "pg"].to_numpy(), sap.to_numpy(), atol=1e-10)
    assert sap.max() == pytest.approx(np.log(9.96 / 1.639), abs=0.01)  # 2022 Q3, against the 2018-19 average
    for v, fuel in (("pgc", "gas"), ("pgenh", "electricity")):
        target = bc.log_path(bc.cap_series(data["caps"], fuel, "wholesale"), start)
        assert np.allclose(frame.loc[target.index, v].to_numpy(), target.to_numpy(), atol=1e-9), v
    after = frame.loc[bc.END :, "pgw"].to_numpy()
    assert np.allclose(after[1:], p["rhopgw"] * after[:-1], atol=1e-12)
    premia = frame.loc[bc.END :, "premg"].to_numpy()
    assert np.allclose(premia[1:], p["rhoprem"] * premia[:-1], atol=1e-12)


def test_cap_regimes_and_shares(bc: ModuleType) -> None:
    schedule = bc.regimes(bc.VARIANTS["central"])
    assert [first for first, _, _ in schedule] == [bc.q("2020Q1"), bc.q("2022Q4")]
    assert [schedule[0][1][f"clw{k}"] for k in range(5)] == pytest.approx([0, 1 / 12, 4 / 12, 5 / 12, 2 / 12])
    assert [schedule[1][1][f"clw{k}"] for k in range(5)] == pytest.approx([0, 0.5, 0.5, 0, 0])
    p = schedule[1][1]
    assert p["fwd"] == 1 and p["wgh"] == pytest.approx(0.483, abs=0.002) and p["weh"] == pytest.approx(0.376, abs=0.002)
    mix = bc.mix_2021()
    assert mix["mgen"] == pytest.approx(0.399, abs=0.001) and mix["omegag"] == 0.98
    assert 0.05 < mix["cfdt"] < 0.1


def test_outturns_are_read_as_published(bc: ModuleType, data: dict) -> None:
    caps = data["caps"]
    whole = bc.cap_series(caps, "gas", "wholesale")
    assert whole[bc.q("2023Q1")] / whole[bc.q("2021Q1")] == pytest.approx(11.2, abs=0.1)
    power = bc.cap_series(caps, "electricity", "wholesale")
    assert power[bc.q("2023Q1")] / power[bc.q("2021Q1")] == pytest.approx(8.57, abs=0.1)  # direct fuel only
    for fuel in ("gas", "electricity"):
        rows = caps[caps["fuel"] == fuel]
        parts = rows["wholesale"] + rows["non_wholesale"] + rows["ebit_headroom"]
        assert np.allclose(parts.to_numpy(), rows["total"].to_numpy())
    assert bc.retail.typical_consumption() == {"electricity": 3100.0, "gas": 12000.0}
    # the EPG discounts are computed from the published discounts, not CPI: CPI gas over the cap agrees
    cpi = bc.cpi_quarterly()
    gas_bill = bc.cap_series(caps, "gas", "total_inc_vat")
    for quarter in ("2022Q4", "2023Q1", "2023Q2"):
        d = bc.q(quarter)
        ratio = (cpi.loc[d, "D7DU"] / cpi.loc[bc.q("2021Q1"), "D7DU"]) / (gas_bill[d] / gas_bill[bc.q("2021Q1")])
        assert math.exp(-data["epg"]["gas"][d]) == pytest.approx(ratio, abs=0.03), quarter


def test_direction_of_every_response(bc: ModuleType, data: dict, central: tuple) -> None:
    frame, p = central
    paths = bc.outturn_paths(data["caps"], bc.cpi_quarterly())
    values = bc.model_values(frame, p, bc.energy_weights(), bc.log_path(data["prices"]["sap"], bc.q("2020Q1")), paths)
    assert values["household_bill"] > 0 and values["business_gas"] > 0
    assert values["household_gas_demand_2022"] < 0 and values["industrial_gas_demand_2022"] < 0
    assert values["eii_output"] < 0 and values["gdp_2022_23"] < 0 and values["consumption_2022_23"] < 0
    assert values["cpi_peak_excess"] > 0 and values["bank_rate_rise"] > 0
    assert values["decile_1_2022_23"] < values["decile_10_2022_23"] < 0
    assert values["cpi_measured_peak"] > values["cpi_peak_excess"]  # levels and ONS weights add to the peak
    epg = [bc.q(x) for x in ("2022Q4", "2023Q1", "2023Q2")]
    assert (frame.loc[epg, "pghp"] < frame.loc[epg, "pgh"]).all() and (frame.loc[epg, "epgcost"] > 0).all()
    other = frame.index.difference(pd.DatetimeIndex(epg))
    assert np.allclose(frame.loc[other, "pghp"], frame.loc[other, "pgh"]) and np.allclose(
        frame.loc[other, "epgcost"], 0
    )
