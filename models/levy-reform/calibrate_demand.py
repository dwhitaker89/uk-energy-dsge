"""Calibrate 2035 energy demand: NESO's Holistic Transition pathway.

Sets energy demand to 2035 in NESO's Future Energy Scenarios 2025,
Holistic Transition, at 2025 real prices. Volumes grow from 2024 to 2035 by FES's ratios; GDP grows
at the fiscal real growth rate from 2025 to 2035; so each kind of energy spending changes, as a
share of GDP, by its volume ratio over the GDP ratio:

- business electricity: industry plus commercial (general uses and data centres);
- household electricity: consumer demand less business (homes, heat pumps, car charging);
- household gas: residential gas (heating in 2035);
- business gas: industrial gas (no commercial gas figure for 2035);
- household road fuel: an assumption, about half the car fleet electric by 2035;
- business oil: no 2035 figure, so a constant share of GDP.

Writes ``outputs/demand_2035.csv`` (the ratios and factors) and
``outputs/electricity_sales_2035.csv``: the 2025 electricity sales file with domestic and business
volumes (and the EII and BICS exemptions, in proportion to business volumes) scaled to their 2035
shares of GDP, so that ``calibrate_households.py``, ``calibrate_sectors.py`` and
``calibrate_finance.py`` calibrate retail revenue, levy shares and bill savings to 2035 demand.

Run:  python models/levy-reform/calibrate_demand.py   (before calibrate_households.py)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
FES = RAW / "fes-2035" / "fes_2035.csv"
SALES = RAW / "levy-costs-2026" / "electricity_sales.csv"
FISCAL = RAW / "levy-costs-2026" / "fiscal_parameters.csv"
OUT = HERE / "outputs"
DEMAND = OUT / "demand_2035.csv"
SALES_2035 = OUT / "electricity_sales_2035.csv"
BASE_YEAR, TARGET_YEAR = 2025, 2035  # spending is calibrated to 2025; demand moves to 2035


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    return dict(zip(frame["name"], frame["value"].astype(float), strict=True))


def demand_factors(fes: dict[str, float], fiscal: dict[str, float]) -> pd.DataFrame:
    """Volume ratios (2035 over 2024) and spending factors (2035 share of GDP over 2025's)."""
    gdp = (1 + fiscal["real_growth"]) ** (TARGET_YEAR - BASE_YEAR)
    business_2024 = fes["industrial_electricity_2024"] + fes["commercial_electricity_2024"] + fes["data_centres_2024"]
    business_2035 = fes["industrial_electricity_2035"] + fes["commercial_electricity_2035"] + fes["data_centres_2035"]
    households_2024 = fes["consumer_electricity_2024"] - business_2024
    households_2035 = fes["consumer_electricity_2035"] - business_2035
    volumes = {
        "household_electricity": households_2035 / households_2024,
        "business_electricity": business_2035 / business_2024,
        "household_gas": fes["residential_gas_2035"] / fes["residential_gas_2024"],
        "business_gas": fes["industrial_gas_2035"] / fes["industrial_gas_2024"],
        "household_road_fuel": fes["car_fuel_ratio_2035"],
        "business_oil": gdp,  # no 2035 figure: a constant share of GDP
        "total_electricity": fes["consumer_electricity_2035"] / fes["consumer_electricity_2024"],
        "gdp": gdp,
    }
    frame = pd.DataFrame({"volume_ratio": volumes})
    frame["gdp_share_factor"] = frame["volume_ratio"] / gdp
    frame.index.name = "name"
    return frame


def sales_2035(sales: pd.DataFrame, factors: pd.DataFrame) -> pd.DataFrame:
    """The sales file with volumes scaled to 2035 shares of GDP (prices unchanged)."""
    s = sales.set_index("name")
    fh = float(factors.loc["household_electricity", "gdp_share_factor"])
    fb = float(factors.loc["business_electricity", "gdp_share_factor"])
    domestic = float(s.loc["domestic_consumption_2025", "value"])
    business = float(s.loc["final_consumption_2025", "value"]) - domestic
    scaled = {
        "domestic_consumption_2025": domestic * fh,
        "final_consumption_2025": domestic * fh + business * fb,
        "eii_exempt_supply_2026_27": float(s.loc["eii_exempt_supply_2026_27", "value"]) * fb,
        "bics_value_m": float(s.loc["bics_value_m", "value"]) * fb,
    }
    out = s.copy()
    for name, value in scaled.items():
        out.loc[name, "value"] = value
        out.loc[name, "source"] = f"{s.loc[name, 'source']}; scaled to 2035 demand as a share of GDP"
    return out.reset_index()


def main() -> None:
    factors = demand_factors(named(FES), named(FISCAL))
    OUT.mkdir(exist_ok=True)
    factors.to_csv(DEMAND, float_format="%.10g")
    sales_2035(pd.read_csv(SALES), factors).to_csv(SALES_2035, index=False, float_format="%.10g")
    print(factors.round(4).to_string())


if __name__ == "__main__":
    main()
