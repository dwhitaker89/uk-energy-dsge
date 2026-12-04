"""Calibration: compute the data-based parameters of the 2025 base calibration and check them against it.

Run with `python cli.py run --only calibration` (spec: methodology.md).

The base calibration (models/levy-reform/base_2025.mod) is the parameter block the model's calibration
steps start from. Its data-based parameters are set in two steps: the 2024 shares (outputs/parameters.csv)
and the electricity step (outputs/parameters_electricity.csv), which replaces three of the first step's
values (alphaku, alphahu, Govbar).

Reads   data/processed/calibration/*.csv (written by `python cli.py build`)
        models/levy-reform/base_2025.mod (beta, delta and eta; values to check)
Writes  outputs/parameters.csv, outputs/parameters_electricity.csv, outputs/results.json
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = next(p for p in Path(__file__).resolve().parents if (p / "cli.py").exists())
sys.path[:0] = [str(REPO), str(REPO / "src")]

import pandas as pd  # noqa: E402

from climate_dsge.calibration import (  # noqa: E402
    CALIBRATED,
    CALIBRATED_ELECTRICITY,
    SupplyUseTable,
    calibrate,
    calibrate_electricity,
)
from climate_dsge.modfile import read_parameters  # noqa: E402
from climate_dsge.steady_state import great_ratios  # noqa: E402
from models._lib.paths import processed  # noqa: E402
from models._lib.results import write_results  # noqa: E402

HERE = REPO / "models" / "calibration"
OUT = HERE / "outputs"
BASE = REPO / "models" / "levy-reform" / "base_2025.mod"
RECALIBRATED = ("alphaku", "alphahu", "Govbar")  # first-step values replaced by the electricity recalibration

SUT = (
    "ONS supply and use tables 1997-2024, Blue Book 2026 edition (2024 tables)",
    "https://www.ons.gov.uk/economy/nationalaccounts/supplyandusetables/datasets/inputoutputsupplyandusetables",
)
DUKES_GAS = (
    "DESNZ, DUKES 2026 Table 4.1.1 (natural gas), 2023-25 average",
    "https://assets.publishing.service.gov.uk/media/6a69f47e701b2d693e5b9420/DUKES_4.1.1.xlsx",
)
DUKES_OIL = (
    "DESNZ, DUKES 2026 Table 3.1.1 (oil), 2023-25 average",
    "https://assets.publishing.service.gov.uk/media/6a69f0c74dda8076771a4340/DUKES_3.1.1.xlsx",
)
PAPER = (
    "Batten and Millard (2024), Bank of England Staff Working Paper 1,064",
    "https://www.bankofengland.co.uk/working-paper/2024/energy-and-climate-policy-in-a-dsge-model-of-the-united-kingdom",
)
DUKES_GENERATION = (
    "DESNZ, DUKES 2026 Table 5.6 (electricity fuel use and generation), 2024",
    "https://assets.publishing.service.gov.uk/media/6a6a3616862aaf18d9c629eb/DUKES_5.6.xlsx",
)
QEP = (
    "DESNZ, Quarterly Energy Prices table 3.2.1 (gas price paid by major power producers), 2024",
    "https://www.gov.uk/government/statistical-data-sets/prices-of-fuels-purchased-by-major-power-producers",
)
CAPITAL = (
    "ONS capital stocks and fixed capital consumption, 2025 edition (tables 2.1.1, 3.1.1)",
    "https://www.ons.gov.uk/economy/nationalaccounts/uksectoraccounts/datasets/capitalstocksconsumptionoffixedcapital",
)

# name: (label, units, source, how it is computed)
DESCRIPTIONS = {
    "psie": (
        "Energy share of household spending",
        "share of spending excl. imputed rent",
        SUT,
        "household spending on refined products, electricity and gas / total excl. imputed rent",
    ),
    "psip": ("Refined products' share of household energy", "share", SUT, "refined products / household energy"),
    "psig": ("Gas share of household energy", "share", SUT, "gas / household energy"),
    "psinp": (
        "Refined products' share of firms' energy",
        "share",
        SUT,
        "refined products bought by non-energy industries / their energy purchases",
    ),
    "psing": (
        "Gas share of firms' energy",
        "share",
        SUT,
        "gas bought by non-energy industries / their energy purchases",
    ),
    "alphaq": (
        "Energy share of non-energy firms' costs",
        "share of costs",
        SUT,
        "energy / (revenue - revenue/eta), non-energy industries",
    ),
    "alphakq": (
        "Capital share of the non-energy input bundle",
        "share",
        SUT,
        "(operating surplus + production taxes - revenue/eta) / (costs - energy)",
    ),
    "alphab": ("Imports' share of the non-energy input bundle", "share", SUT, "non-energy imports / (costs - energy)"),
    "alphaku": ("Capital share of electricity output", "share", SUT, "1 - alphahu - gas share of electricity output"),
    "alphahu": (
        "Labour share of electricity output",
        "share",
        SUT,
        "compensation of employees / output net of own use, industry D351",
    ),
    "mg_share": (
        "Net imports as a share of UK gas use",
        "share",
        DUKES_GAS,
        "(imports - exports) / total consumption, 2023-25 average, 2 decimal places",
    ),
    "mo_share": (
        "Net imports as a share of UK oil use",
        "share",
        DUKES_OIL,
        "-(total net exports) / inland deliveries, 2023-25 average, 2 decimal places",
    ),
    "Govbar": (
        "Government spending relative to non-energy output",
        "ratio",
        SUT,
        "solves the model's steady state for a 2024 government share of GDP (excl. owner-occupied housing)",
    ),
}


# The electricity step's parameters that come from data
# (the market figures' sources are read from electricity_market.csv)
DESCRIPTIONS_ELECTRICITY = {
    "alphaku": (
        "Capital share of electricity costs (electricity step)",
        "share",
        DUKES_GENERATION,
        "1 - alphahu - fuel share",
    ),
    "alphahu": (
        "Labour share of electricity costs (electricity step)",
        "share",
        SUT,
        "compensation of employees / D351 output net of own use and gas resold; fuel bill: DUKES 5.6 x QEP 3.2.1",
    ),
    "mgen": ("Gas share of electricity generation", "share", DUKES_GENERATION, "gas-fired / total generation, 2024"),
    "Govbar": (
        "Government spending relative to non-energy output (electricity step)",
        "ratio",
        SUT,
        "re-matched to the 2024 government share of GDP with the electricity step's shares",
    ),
}
MARKET_NAMES = {
    "sgen": "wholesale_share_of_electricity_bill",
    "cfdt": "cfd_share_of_generation",
    "omegag": "gas_sets_price_central",
}
MARKET_LABELS = {
    "sgen": "Generation (wholesale and CfD) share of the retail electricity price",
    "cfdt": "Share of generation on fixed-price CfDs",
    "omegag": "Share of the time gas sets the wholesale price",
}


def load_inputs() -> dict[str, pd.DataFrame]:
    folder = processed("calibration")
    names = (
        "sut_2024",
        "dukes_gas",
        "dukes_oil",
        "capital_stocks",
        "dwellings_gfcf",
        "electricity_generation",
        "power_gas_price",
        "electricity_market",
    )
    missing = [n for n in names if not (folder / f"{n}.csv").exists()]
    if missing:
        sys.exit(
            f"missing data/processed/calibration/{missing[0]}.csv: run `python cli.py fetch` then `python cli.py build`"
        )
    return {n: pd.read_csv(folder / f"{n}.csv") for n in names}


def main() -> None:
    inputs = load_inputs()
    base = read_parameters(BASE)
    kept = {k: base[k] for k in ("beta", "delta", "eta")}
    cal = calibrate(
        SupplyUseTable(inputs["sut_2024"]),
        inputs["dukes_gas"],
        inputs["dukes_oil"],
        inputs["capital_stocks"],
        inputs["dwellings_gfcf"],
        kept,
    )

    table = pd.DataFrame(
        [
            {
                "parameter": k,
                "value": cal.parameters[k],
                "unrounded": cal.unrounded[k],
                "value_in_mod_file": base[k],
                "checked": k not in RECALIBRATED,
                "source": DESCRIPTIONS[k][2][0],
                "calculation": DESCRIPTIONS[k][3],
            }
            for k in CALIBRATED
        ]
    )
    OUT.mkdir(exist_ok=True)
    table.to_csv(OUT / "parameters.csv", index=False, float_format="%.10g", lineterminator="\n")

    checked = [k for k in CALIBRATED if k not in RECALIBRATED]
    mismatches = [k for k in checked if abs(cal.parameters[k] - base[k]) > 1e-12]
    # The first step's parameter set: the base with its three recalibrated values put back
    first = read_parameters(BASE, {k: cal.parameters[k] for k in RECALIBRATED})

    electricity, workings = calibrate_electricity(
        SupplyUseTable(inputs["sut_2024"]),
        inputs["electricity_generation"],
        inputs["power_gas_price"],
        inputs["electricity_market"],
        first,
        cal.targets["government"],
    )
    market = inputs["electricity_market"].set_index("name")
    sources_electricity = {k: DESCRIPTIONS_ELECTRICITY[k][2] for k in DESCRIPTIONS_ELECTRICITY} | {
        k: (str(market.loc[n, "source"]), str(market.loc[n, "url"])) for k, n in MARKET_NAMES.items()
    }
    pd.DataFrame(
        [
            {
                "parameter": k,
                "value": electricity[k],
                "value_in_mod_file": base[k],
                "source": sources_electricity[k][0],
                "url": sources_electricity[k][1],
            }
            for k in CALIBRATED_ELECTRICITY
        ]
    ).to_csv(OUT / "parameters_electricity.csv", index=False, float_format="%.10g", lineterminator="\n")
    mismatches_electricity = [k for k in CALIBRATED_ELECTRICITY if abs(electricity[k] - base[k]) > 1e-12]
    dep_q = float(cal.depreciation.mean()) / 4
    model = great_ratios(first)
    gaps = {
        "consumption": model.consumption - cal.targets["consumption"],
        "investment": model.investment - cal.targets["investment"],
        "government": model.government - cal.targets["government"],
        "exports": model.exports - cal.targets["exports"],
    }
    sense_checks = [
        {
            "check": f"2024 shares equal the values in {BASE.name} (except the three the electricity step replaced)",
            "expected": f"{len(checked)} of {len(checked)} equal",
            "actual": f"{len(checked) - len(mismatches)} equal"
            + (f"; differ: {', '.join(mismatches)}" if mismatches else ""),
            "status": "fail" if mismatches else "pass",
            "critical": True,
        },
        {
            "check": f"Electricity recalibration equals the values in {BASE.name}",
            "expected": f"{len(CALIBRATED_ELECTRICITY)} of {len(CALIBRATED_ELECTRICITY)} equal",
            "actual": f"{len(CALIBRATED_ELECTRICITY) - len(mismatches_electricity)} equal"
            + (f"; differ: {', '.join(mismatches_electricity)}" if mismatches_electricity else ""),
            "status": "fail" if mismatches_electricity else "pass",
            "critical": True,
        },
        {
            "check": "Depreciation excluding dwellings (ONS, 2015-24 average) is close to the model's delta",
            "expected": f"{kept['delta']:.3f} a quarter, within 0.005",
            "actual": f"{dep_q:.4f} a quarter ({4 * dep_q:.1%} a year)",
            "status": "pass" if abs(dep_q - kept["delta"]) <= 0.005 else "warn",
            "critical": False,
        },
        {
            "check": "Model steady-state shares of GDP are within 5 percentage points of 2024 data",
            "expected": "every gap under 5pp",
            "actual": ", ".join(f"{k} {100 * v:+.1f}pp" for k, v in gaps.items()),
            "status": "pass" if max(abs(v) for v in gaps.values()) < 0.05 else "warn",
            "critical": False,
        },
    ]
    key_parameters = [
        {
            "name": k,
            "label": DESCRIPTIONS[k][0],
            "value": cal.parameters[k],
            "units": DESCRIPTIONS[k][1],
            "source": {"label": DESCRIPTIONS[k][2][0], "url": DESCRIPTIONS[k][2][1]},
            "is_assumption": False,
            "notes": DESCRIPTIONS[k][3],
        }
        for k in CALIBRATED
    ]
    key_parameters += [
        {
            "name": f"{k}_electricity",
            "label": DESCRIPTIONS_ELECTRICITY[k][0] if k in DESCRIPTIONS_ELECTRICITY else MARKET_LABELS[k],
            "value": electricity[k],
            "units": (
                DESCRIPTIONS_ELECTRICITY[k][1]
                if k in DESCRIPTIONS_ELECTRICITY
                else str(market.loc[MARKET_NAMES[k], "unit"])
            ),
            "source": {"label": sources_electricity[k][0], "url": sources_electricity[k][1]},
            "is_assumption": False,
        }
        for k in CALIBRATED_ELECTRICITY
    ]
    key_parameters += [
        {
            "name": "eta",
            "label": "Elasticity of demand for firms' products (markup eta/(eta-1))",
            "value": kept["eta"],
            "units": "elasticity",
            "source": {"label": PAPER[0], "url": PAPER[1]},
            "is_assumption": True,
        },
        {
            "name": "delta",
            "label": "Depreciation rate",
            "value": kept["delta"],
            "units": "per quarter",
            "source": {"label": CAPITAL[0], "url": CAPITAL[1]},
            "is_assumption": False,
            "notes": f"kept from the paper; ONS data excluding dwellings give {dep_q:.4f}",
        },
        {
            "name": "beta",
            "label": "Household discount factor",
            "value": kept["beta"],
            "units": "per quarter",
            "source": {"label": PAPER[0], "url": PAPER[1]},
            "is_assumption": True,
        },
    ]
    write_results(
        {
            "mechanism": "calibration",
            "label": "The 2025 base calibration, rebuilt from 2024 UK data",
            "description": "Energy, production and import shares and government spending, from the 2024 supply and use "
            "tables and DUKES 2026, checked against the values in base_2025.mod.",
            "headline": {
                "value": cal.parameters["psie"],
                "units": "share of household spending excluding imputed rent, 2024",
                "label": "Energy share of household spending (psie)",
            },
            "scenarios": {"central": {"value": cal.parameters["psie"], "params": {"year": 2024}}},
            "key_parameters": key_parameters,
            "sense_checks": sense_checks,
            "status": "draft",
            "notebook": Path(__file__).name,
            "parameters": cal.parameters,
            "unrounded": {k: round(v, 8) for k, v in cal.unrounded.items()},
            "data_shares_of_gdp_2024": {k: round(v, 6) for k, v in cal.targets.items() if k != "gdp_ex_housing"},
            "model_shares_of_gdp": {
                "consumption": round(model.consumption, 6),
                "investment": round(model.investment, 6),
                "government": round(model.government, 6),
                "exports": round(model.exports, 6),
            },
            "gdp_ex_owner_occupied_housing_2024_gbp_m": cal.targets["gdp_ex_housing"],
            "depreciation_excluding_dwellings_annual": {str(y): round(v, 6) for y, v in cal.depreciation.items()},
            "profit_share_of_gdp": round(cal.profit_share_of_gdp, 6),
            "parameters_electricity": electricity,
            "electricity_workings": {k: round(v, 6) for k, v in workings.items()},
        },
        OUT,
    )


if __name__ == "__main__":
    main()
