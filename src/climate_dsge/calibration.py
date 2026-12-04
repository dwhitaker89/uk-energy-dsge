"""Calibrate the energy shares, import shares and government spending of the 2025 base calibration
(models/levy-reform/base_2025.mod) to UK data.

Inputs are the tidy tables written by ``data/build_calibration_inputs.py``:

* ``sut``: 2024 supply and use table values with columns ``table, row, column, value``.
  ``table`` is ``intermediate``, ``final_demand`` or ``supply``.
* ``gas``: DUKES Table 4.1.1 by year (``imports_gwh``, ``exports_gwh``, ``total_consumption_gwh``).
* ``oil``: DUKES Table 3.1.1 by year (``total_net_exports_kt``, ``inland_deliveries_kt``).
* ``capital``: ONS capital stocks by year (net stock in £ billion; consumption of fixed capital in
  £ million; totals and dwellings).
* ``dwellings``: ONS series DFDK, dwellings investment by year (£ million).
* For the electricity step also ``generation`` (DUKES 5.6: gas burned, gas-fired and total generation, GWh),
  ``power_gas_price`` (QEP 3.2.1, pence per kWh) and ``market`` (hand-compiled figures by name).

The rules (which industries count as energy, the markup, rounding) follow
``models/calibration/methodology.md``. Every function returns unrounded values; rounding to the
precision used in the .mod file happens once, in :func:`calibrate`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import pandas as pd

from climate_dsge.steady_state import govbar_for_government_share

# Industries outside the model's non-energy sector: oil and gas extraction (B05 & B06), refining
# (C19), electricity (D351), gas distribution (D352_3) and owner-occupied housing (L68A).
EXCLUDED_INDUSTRIES = ("B05 & B06", "C19", "D351", "D352_3", "L68A")
PETROLEUM, ELECTRICITY, GAS, EXTRACTION = "CPA_C19", "CPA_D351", "CPA_D352_3", "CPA_B05 & B06"
IMPORT_SHARE_YEARS = (2023, 2024, 2025)
DEPRECIATION_YEARS = tuple(range(2015, 2025))
SHARE_DECIMALS = 4
IMPORT_SHARE_DECIMALS = 2

CALIBRATED = (
    "psie",
    "psip",
    "psig",
    "psinp",
    "psing",
    "alphaq",
    "alphakq",
    "alphab",
    "alphaku",
    "alphahu",
    "mg_share",
    "mo_share",
    "Govbar",
)


class SupplyUseTable:
    """Lookup of the 2024 supply and use values (£ million)."""

    def __init__(self, frame: pd.DataFrame) -> None:
        required = {"table", "row", "column", "value"}
        if not required <= set(frame.columns):
            raise ValueError(f"supply and use input needs columns {sorted(required)}")
        if frame.duplicated(["table", "row", "column"]).any():
            raise ValueError("supply and use input has duplicated cells")
        self._values = {
            (str(t), str(r), str(c)): float(v)
            for t, r, c, v in frame[["table", "row", "column", "value"]].itertuples(index=False)
        }

    def value(self, table: str, row: str, column: str) -> float:
        try:
            return self._values[(table, row, column)]
        except KeyError as err:
            raise KeyError(f"supply and use input has no {table} / {row} / {column}") from err

    def non_energy(self, row: str) -> float:
        """Intermediate use of ``row`` by the model's non-energy industries."""
        total = self.value("intermediate", row, "total")
        return total - sum(self.value("intermediate", row, c) for c in EXCLUDED_INDUSTRIES)


@dataclass(frozen=True)
class NonEnergyFirms:
    """Costs and income of the non-energy industries, 2024 (£ million)."""

    petroleum: float
    electricity: float
    gas: float
    compensation: float
    operating_surplus: float
    production_taxes: float
    imports: float

    @property
    def energy(self) -> float:
        return self.petroleum + self.electricity + self.gas

    @property
    def revenue(self) -> float:
        """Value added plus energy plus non-energy imports."""
        return self.energy + self.compensation + self.operating_surplus + self.production_taxes + self.imports


def non_energy_firms(sut: SupplyUseTable) -> NonEnergyFirms:
    """Non-energy industries' energy purchases, value added and the economy's non-energy imports."""
    imports = sut.value("supply", "total", "imports") - sum(
        sut.value("supply", r, "imports") for r in (EXTRACTION, PETROLEUM, GAS)
    )
    return NonEnergyFirms(
        petroleum=sut.non_energy(PETROLEUM),
        electricity=sut.non_energy(ELECTRICITY),
        gas=sut.non_energy(GAS),
        compensation=sut.non_energy("compensation_of_employees"),
        operating_surplus=sut.non_energy("gross_operating_surplus"),
        production_taxes=sut.non_energy("taxes_less_subsidies_on_production"),
        imports=imports,
    )


def firm_shares(firms: NonEnergyFirms, eta: float) -> dict[str, float]:
    """Production shares of non-energy firms, net of the pure profit implied by the markup.

    Firms set price at ``eta / (eta - 1)`` times marginal cost, so ``revenue / eta`` is profit,
    not a payment to capital. Shares are of costs (revenue less profit).
    """
    profit = firms.revenue / eta
    cost = firms.revenue - profit
    bundle = cost - firms.energy
    return {
        "alphaq": firms.energy / cost,
        "psinp": firms.petroleum / firms.energy,
        "psing": firms.gas / firms.energy,
        "alphab": firms.imports / bundle,
        "alphakq": (firms.operating_surplus + firms.production_taxes - profit) / bundle,
        "labour_share": firms.compensation / bundle,
        "profit": profit,
    }


def electricity_shares(sut: SupplyUseTable) -> dict[str, float]:
    """Labour and gas shares of electricity output; capital is the residual."""
    output = sut.value("intermediate", "output", "D351") - sut.value("intermediate", ELECTRICITY, "D351")
    gas = sut.value("intermediate", GAS, "D351") + sut.value("intermediate", EXTRACTION, "D351")
    labour = sut.value("intermediate", "compensation_of_employees", "D351") / output
    return {"alphahu": labour, "gas_share": gas / output, "alphaku": 1 - labour - gas / output}


def household_shares(sut: SupplyUseTable) -> dict[str, float]:
    """Energy share of household spending (excluding imputed rent) and its split."""
    spend = {r: sut.value("final_demand", r, "households") for r in (PETROLEUM, ELECTRICITY, GAS)}
    energy = sum(spend.values())
    total = sut.value("final_demand", "total", "households") - sut.value("final_demand", "CPA_L68A", "households")
    return {"psie": energy / total, "psip": spend[PETROLEUM] / energy, "psig": spend[GAS] / energy}


def _years(frame: pd.DataFrame, years: Iterable[int], name: str) -> pd.DataFrame:
    years = list(years)
    indexed = frame.set_index("year")
    missing = [y for y in years if y not in indexed.index]
    if missing:
        raise ValueError(f"{name}: no data for {missing}")
    return indexed.loc[years]


def import_shares(gas: pd.DataFrame, oil: pd.DataFrame, years: Iterable[int] = IMPORT_SHARE_YEARS) -> dict[str, float]:
    """Net imports as a share of use, averaged over ``years``.

    Gas: (imports - exports) / total consumption (DUKES 4.1.1, GWh).
    Oil: minus total net exports / inland deliveries (DUKES 3.1.1, thousand tonnes).
    """
    g = _years(gas, years, "DUKES 4.1.1")
    o = _years(oil, years, "DUKES 3.1.1")
    gas_share = (g["imports_gwh"] - g["exports_gwh"]) / g["total_consumption_gwh"]
    oil_share = -o["total_net_exports_kt"] / o["inland_deliveries_kt"]
    return {"mg_share": float(gas_share.mean()), "mo_share": float(oil_share.mean())}


def depreciation_rates(capital: pd.DataFrame, years: Iterable[int] = DEPRECIATION_YEARS) -> pd.Series:
    """Annual depreciation rate excluding dwellings.

    Consumption of fixed capital in the year over the net capital stock at the end of the year before.
    """
    k = capital.set_index("year")
    stock = k["net_stock_total_bn"] - k["net_stock_dwellings_bn"]
    cfc = (k["cfc_total_m"] - k["cfc_dwellings_m"]) / 1000
    rates = {y: float(cfc[y] / stock[y - 1]) for y in years}
    return pd.Series(rates, name="depreciation_rate")


def gdp_shares(sut: SupplyUseTable, dwellings_investment: float) -> dict[str, float]:
    """2024 expenditure shares of GDP, excluding owner-occupied housing (the model has none)."""
    fd = {
        c: sut.value("final_demand", "total", c)
        for c in (
            "households",
            "npish",
            "central_government",
            "local_government",
            "gfcf",
            "valuables",
            "inventories",
            "exports",
        )
    }
    government = fd["central_government"] + fd["local_government"]
    gdp = (
        fd["households"]
        + fd["npish"]
        + government
        + fd["gfcf"]
        + fd["valuables"]
        + fd["inventories"]
        + fd["exports"]
        - sut.value("supply", "total", "imports")
    )
    gdp_ex_housing = gdp - sut.value("intermediate", "gross_value_added", "L68A")
    imputed_rent = sut.value("final_demand", "CPA_L68A", "households")
    return {
        "consumption": (fd["households"] - imputed_rent) / gdp_ex_housing,
        "investment": (fd["gfcf"] - dwellings_investment) / gdp_ex_housing,
        "government": government / gdp_ex_housing,
        "exports": fd["exports"] / gdp_ex_housing,
        "gdp_ex_housing": gdp_ex_housing,
    }


CALIBRATED_ELECTRICITY = ("alphaku", "alphahu", "mgen", "sgen", "cfdt", "omegag", "Govbar")


def electricity_from_fuel_bill(
    sut: SupplyUseTable,
    generation: pd.DataFrame,
    power_gas_price: pd.DataFrame,
    market: pd.DataFrame,
    year: int = 2024,
) -> dict[str, float]:
    """Electricity sector shares, with the fuel cost taken from energy statistics.

    The supply and use tables show the electricity industry (D351) buying far more gas than power
    stations burn: the rest is taken to be gas resold by dual-fuel suppliers classed as electricity,
    so it is removed from both the industry's gas purchases and its output.

    Returns:
        Unrounded ``fuel_share``, ``alphahu``, ``alphaku``, ``mgen`` and the inputs behind them (£ million),
        plus ``sgen``, ``cfdt`` and ``omegag`` from the hand-compiled market figures.
    """
    g = generation.set_index("year").loc[year]
    price = float(power_gas_price.set_index("year").loc[year, "gas_price_p_per_kwh"])
    fuel = float(g["gas_fuel_used_gwh"]) * price / 100  # GWh x pence per kWh / 100 = £ million
    bought = sut.value("intermediate", GAS, "D351") + sut.value("intermediate", EXTRACTION, "D351")
    resale = bought - fuel
    if resale < 0:
        raise ValueError("power stations' fuel bill exceeds the electricity industry's gas purchases")
    output = sut.value("intermediate", "output", "D351") - sut.value("intermediate", ELECTRICITY, "D351") - resale
    labour = sut.value("intermediate", "compensation_of_employees", "D351")
    figures = market.set_index("name")["value"]
    return {
        "fuel_share": fuel / output,
        "alphahu": labour / output,
        "alphaku": 1 - labour / output - fuel / output,
        "mgen": float(g["gas_generation_gwh"] / g["total_generation_gwh"]),
        "sgen": float(figures["wholesale_share_of_electricity_bill"]),
        "cfdt": float(figures["cfd_share_of_generation"]),
        "omegag": float(figures["gas_sets_price_central"]),
        "fuel_bill_gbp_m": fuel,
        "gas_resold_gbp_m": resale,
        "adjusted_output_gbp_m": output,
    }


def calibrate_electricity(
    sut: SupplyUseTable,
    generation: pd.DataFrame,
    power_gas_price: pd.DataFrame,
    market: pd.DataFrame,
    first_step_parameters: Mapping[str, float],
    government_share: float,
) -> tuple[dict[str, float], dict[str, float]]:
    """The electricity step's values that replace the first step's, rounded as in base_2025.mod, and the workings.

    alphahu and the fuel share are rounded to 4 places and alphaku is what remains, so the three sum
    to one exactly. Govbar is re-matched to the same government share of GDP with the new shares.
    """
    e = electricity_from_fuel_bill(sut, generation, power_gas_price, market)
    alphahu, fuel = round(e["alphahu"], SHARE_DECIMALS), round(e["fuel_share"], SHARE_DECIMALS)
    params = {
        "alphaku": round(1 - alphahu - fuel, SHARE_DECIMALS),
        "alphahu": alphahu,
        "mgen": round(e["mgen"], SHARE_DECIMALS),
        "sgen": e["sgen"],
        "cfdt": e["cfdt"],
        "omegag": e["omegag"],
    }
    steady = {**first_step_parameters, **params}
    params["Govbar"] = round(govbar_for_government_share(steady, government_share), SHARE_DECIMALS)
    return params, e


@dataclass(frozen=True)
class Calibration:
    """Calibrated parameters (rounded as in the .mod file) and the workings behind them."""

    parameters: dict[str, float]
    unrounded: dict[str, float]
    targets: dict[str, float]
    depreciation: pd.Series
    profit_share_of_gdp: float


def calibrate(
    sut: SupplyUseTable,
    gas: pd.DataFrame,
    oil: pd.DataFrame,
    capital: pd.DataFrame,
    dwellings: pd.DataFrame,
    model: Mapping[str, float],
) -> Calibration:
    """Compute the first step of the calibration.

    Args:
        sut, gas, oil, capital, dwellings: the tidy inputs described in the module docstring.
        model: values kept from the .mod file: ``beta``, ``delta`` and ``eta``.

    Returns:
        The calibration. ``parameters`` holds the 13 values in :data:`CALIBRATED`, rounded to
        4 decimal places (import shares to 2), as written in base_2025.mod (except the three
        the electricity step replaces).
    """
    firms = non_energy_firms(sut)
    shares = {
        **household_shares(sut),
        **firm_shares(firms, model["eta"]),
        **electricity_shares(sut),
        **import_shares(gas, oil),
    }
    rounded = {
        k: round(shares[k], IMPORT_SHARE_DECIMALS if k in ("mg_share", "mo_share") else SHARE_DECIMALS)
        for k in CALIBRATED
        if k != "Govbar"
    }
    dwell = dwellings.set_index("year").loc[2024, "gfcf_dwellings_m"]
    targets = gdp_shares(sut, float(dwell))
    mcbar = (model["eta"] - 1) / model["eta"]
    steady = {**rounded, "beta": model["beta"], "delta": model["delta"], "mcbar": mcbar}
    govbar = govbar_for_government_share(steady, targets["government"])
    return Calibration(
        parameters={**rounded, "Govbar": round(govbar, SHARE_DECIMALS)},
        unrounded={**{k: shares[k] for k in rounded}, "Govbar": govbar},
        targets=targets,
        depreciation=depreciation_rates(capital),
        profit_share_of_gdp=shares["profit"] / targets["gdp_ex_housing"],
    )
