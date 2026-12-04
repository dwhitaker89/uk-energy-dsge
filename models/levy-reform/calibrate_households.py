"""Calibrate the households (deciles, and quintiles for -Dnq=5), electricity spending and the levy path.

Reads ETB FYE 2024, Family Spending FYE 2025, the hand-compiled levy costs, electricity sales and
fiscal figures, and the household evidence file, and writes the files the model includes (generated: do not
edit by hand, rerun this script):

- ``energy_2035.mod``: the base calibration's energy shares rescaled so
  energy spending matches its 2035 share of GDP in NESO's Holistic Transition (``calibrate_demand.py``:
  electricity up, gas and road fuel down), in the steady state of the 2030s mix
  (``calibrate_mix.py``). Run both first;
- ``decile_params.mod`` and ``quintile_params.mod``: household parameters and fiscal ratios;
- ``levy_path_shocks.mod``: the levy path as a Dynare shocks block;

and, in ``outputs/``: ``household_calibration.csv`` (deciles), ``quintile_calibration.csv``,
``levy_path.csv`` (quarterly path of ``dlev`` from 2029 Q2, net of BICS) and
``calibration_aggregates.csv``.

Decile hand-to-mouth shares and labour supply elasticities are interpolated from the signed-off
quintile values, keeping each quintile's average (``climate_dsge.quintiles.to_deciles``).

Run:  python models/levy-reform/calibrate_households.py
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from climate_dsge.modfile import read_parameters  # noqa: E402
from climate_dsge.quintiles import (  # noqa: E402
    DECILES,
    QUINTILES,
    decile_taxes,
    etb_row,
    read_etb,
    read_family_spending_energy,
    scale_energy_shares,
    taxable_income,
    to_deciles,
)
from climate_dsge.steady_state import govbar_for_government_share, great_ratios  # noqa: E402

HERE = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
ETB = RAW / "ons-etb-fye2024" / "etbreferencetablesfye202324final.xlsx"
FAMILY_SPENDING = RAW / "ons-family-spending-fye2025" / "workbook1detailedexpenditureandtrends.xlsx"
EVIDENCE = RAW / "household-evidence-2026" / "household_evidence.csv"
LEVIES = RAW / "levy-costs-2026" / "levy_costs.csv"
SALES = HERE / "outputs" / "electricity_sales_2035.csv"  # 2025 sales scaled to 2035 demand (calibrate_demand.py)
DEMAND = HERE / "outputs" / "demand_2035.csv"  # 2035 spending factors (share of GDP over 2025's)
FISCAL = RAW / "levy-costs-2026" / "fiscal_parameters.csv"
BASE = HERE / "base_2025.mod"  # the 2025 base calibration
RETAIL = HERE / "retail.mod"  # Wholesale shares of gas bills (calibrate_retail.py), which value gas imports
MIX = HERE / "mix_2030s.mod"  # The 2030s electricity mix (written by calibrate_mix.py)

VAT_STANDARD = 0.20
VAT_DOMESTIC_ENERGY = 0.05
REFORM_START = "2029-30"  # after Budget 2025's temporary move of the domestic RO ends
PRICE_BASE_YEAR = 2025  # levy costs and retail revenue are in 2025 prices
ENERGY = ("psie", "psip", "psig", "alphaq", "psinp", "psing", "Govbar")
GROUPS = {5: ("Table 2a", QUINTILES, "3.1E5"), 10: ("Table 2b", DECILES, "3.1E")}
INCLUDE = [
    "lam",
    "sE",
    "sL",
    "sK",
    "sTR",
    "sIT",
    "sFD",
    "taua",
    "taum",
    "kapm",
    "vstd",
    "sigh",
    "psie",
    "psip",
    "psig",
    "ctw",
]


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    return dict(zip(frame["name"], frame["value"].astype(float), strict=True))


def retail_revenue(sales: dict[str, float]) -> tuple[float, float]:
    """Domestic and non-domestic retail electricity revenue in 2025, £bn excluding VAT."""
    per_mwh = sales["domestic_bill_2025_26"] / sales["domestic_bill_consumption"] * 1000
    domestic = sales["domestic_consumption_2025"] * per_mwh / (1 + sales["domestic_vat_rate"]) / 1000
    business = (
        (sales["final_consumption_2025"] - sales["domestic_consumption_2025"]) * sales["non_domestic_price_2025"] * 10
    ) / 1000
    return domestic, business


def mix_capital_share(path: Path = MIX) -> dict[str, float]:
    """The power sector's capital share in the 2030s mix (the gas fuel share is what it leaves).

    Only ``alphaku`` moves the steady state's ratios to GDP; the other mix parameters do not.
    """
    values = dict(re.findall(r"(\w+) = ([-+\d.eE]+);", path.read_text(encoding="utf-8")))
    return {"alphaku": float(values["alphaku"])}


def demand_factors(path: Path = DEMAND) -> dict[str, float]:
    """Each kind of energy spending's 2035 share of GDP over its 2025 share (calibrate_demand.py)."""
    frame = pd.read_csv(path, index_col="name")
    return {str(k): float(v) for k, v in frame["gdp_share_factor"].items()}


def retail_gas_shares(path: Path = RETAIL) -> dict[str, float]:
    """The wholesale shares of households' and businesses' gas bills (1 if retail.mod is absent)."""
    if not path.exists():
        return {"wgh": 1.0, "wgb": 1.0}
    values = dict(re.findall(r"(\w+) = ([-+\d.eE]+);", path.read_text(encoding="utf-8")))
    return {k: float(values[k]) for k in ("wgh", "wgb")}


def imports_at_wholesale(p: dict[str, float], shares: dict[str, float]) -> dict[str, float]:
    """The base steady state with gas imports valued at the wholesale part of gas bills.

    Recomputes qbar and everything that follows from it, as the model does; with both shares
    at 1 it returns the base values.
    """
    p = dict(p)
    wgh, wgb = shares["wgh"], shares["wgb"]
    gas = 1 - p["alphaku"] - p["alphahu"]
    p["qbar"] = (
        1
        - p["psie"]
        + p["delta"] * p["alphaku"] * p["psie"] * (1 - p["psip"] - p["psig"]) / p["rkbar"]
        + p["mg_share"] * p["psie"] * (wgh * p["psig"] + gas * (1 - p["psip"] - p["psig"]))
        + p["mo_share"] * p["psie"] * p["psip"]
    ) / (
        1
        - p["mcbar"]
        * (
            p["delta"]
            * ((1 - p["alphaq"]) * p["alphakq"] + p["alphaku"] * p["alphaq"] * (1 - p["psinp"] - p["psing"]))
            / p["rkbar"]
            + (1 - p["alphaq"]) * p["alphab"]
            + p["mg_share"] * p["alphaq"] * (wgb * p["psing"] + gas * (1 - p["psinp"] - p["psing"]))
            + p["mo_share"] * p["alphaq"] * p["psinp"]
        )
        - p["Govbar"]
    )
    q = p["qbar"]
    p["Ipbar"] = p["mcbar"] * p["alphaq"] * p["psinp"] * q
    p["Igqbar"] = p["mcbar"] * p["alphaq"] * p["psing"] * q
    p["Iebar"] = p["mcbar"] * p["alphaq"] * (1 - p["psinp"] - p["psing"]) * q
    p["Mnebar"] = p["mcbar"] * (1 - p["alphaq"]) * p["alphab"] * q
    p["knebar"] = p["mcbar"] * (1 - p["alphaq"]) * p["alphakq"] * q / p["rkbar"]
    p["qebar"] = p["psie"] * (1 - p["psip"] - p["psig"]) + p["Iebar"]
    p["Igebar"] = gas * p["qebar"]
    p["kebar"] = p["alphaku"] * p["qebar"] / p["rkbar"]
    p["kbar"] = p["kebar"] + p["knebar"]
    p["Ibar"] = p["delta"] * p["kbar"]
    p["Mgbar"] = p["mg_share"] * (wgh * p["psie"] * p["psig"] + wgb * p["Igqbar"] + p["Igebar"])
    p["Mobar"] = p["mo_share"] * (p["psie"] * p["psip"] + p["Ipbar"])
    p["Xbar"] = p["Mnebar"] + p["Mgbar"] + p["Mobar"]
    p["ybar"] = p["cbar"] + p["Ibar"] + p["Govbar"] * q
    return p


def electricity_2025(sales: dict[str, float], fiscal: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    """The base energy shares rescaled so that energy spending matches its 2035 shares of GDP.

    Household electricity (including VAT, as household spending is measured at purchasers'
    prices) and business electricity (excluding VAT) are matched as shares of GDP; ``sales`` holds
    2025 volumes scaled to 2035 demand. Household gas and road fuel and businesses' gas and oil
    scale their base shares by their 2035 factors, and Govbar is re-matched to the base
    government share of GDP. The matching is done in the
    steady state of the 2030s mix (less imported gas for power, more power sector capital).
    """
    base = read_parameters(BASE)
    mix = mix_capital_share()
    f = demand_factors()
    road, home_gas = f["household_road_fuel"], f["household_gas"]
    oil, firm_gas = f["business_oil"], f["business_gas"]
    domestic, business = retail_revenue(sales)
    gdp = fiscal["gdp_2025_26"] / 1000
    target_households = domestic * (1 + sales["domestic_vat_rate"]) / gdp
    target_business = business / gdp
    government = great_ratios(base).government
    households_other = base["psie"] * (base["psip"] * road + base["psig"] * home_gas)
    business_other = base["alphaq"] * (base["psinp"] * oil + base["psing"] * firm_gas)
    values = {name: base[name] for name in ENERGY}
    shares = retail_gas_shares()
    for _ in range(200):
        steady = imports_at_wholesale(read_parameters(BASE, overrides={**values, **mix}), shares)
        psie = households_other + target_households * steady["ybar"] / steady["cbar"]
        alphaq = business_other + target_business * steady["ybar"] / (steady["mcbar"] * steady["qbar"])
        new = {
            "psie": psie,
            "psip": base["psie"] * base["psip"] * road / psie,
            "psig": base["psie"] * base["psig"] * home_gas / psie,
            "alphaq": alphaq,
            "psinp": base["alphaq"] * base["psinp"] * oil / alphaq,
            "psing": base["alphaq"] * base["psing"] * firm_gas / alphaq,
        }
        new["Govbar"] = govbar_for_government_share({**steady, **new, **shares}, government)
        converged = max(abs(new[name] - values[name]) for name in ENERGY) < 1e-14
        values = new
        if converged:
            break
    else:
        raise RuntimeError("electricity recalibration did not converge")
    steady = imports_at_wholesale(read_parameters(BASE, overrides={**values, **mix}), shares)
    workings = {
        "household_electricity_gdp_base": base["psie"]
        * (1 - base["psip"] - base["psig"])
        * base["cbar"]
        / base["ybar"],
        "business_electricity_gdp_base": base["Iebar"] / base["ybar"],
        "household_electricity_gdp": values["psie"]
        * (1 - values["psip"] - values["psig"])
        * steady["cbar"]
        / steady["ybar"],
        "business_electricity_gdp": steady["Iebar"] / steady["ybar"],
        "household_electricity_gdp_target": target_households,
        "business_electricity_gdp_target": target_business,
        "government_share_gdp": great_ratios(steady).government,
        **{f"factor_{name}": value for name, value in f.items()},
    }
    return values, workings


def group_primitives(
    groups: int, energy_totals: dict[str, float], quintiles: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Per-group shares and rates, plus aggregate ratios, from ETB and Family Spending.

    ``groups`` is 5 (quintiles) or 10 (deciles). ``energy_totals`` holds the aggregate household
    energy shares (psie, psip, psig) the group shares are scaled to. For deciles, ``quintiles``
    (the quintile frame) supplies the hand-to-mouth shares and labour supply elasticities, which
    are interpolated to deciles keeping each quintile's average.
    """
    table, labels, sheet = GROUPS[groups]
    q = read_etb(ETB, table, labels)
    d = read_etb(ETB, "Table 2b", DECILES)
    t8 = read_etb(ETB, "Table 8", QUINTILES)
    fs = read_family_spending_energy(FAMILY_SPENDING, sheet, groups)
    evidence = pd.read_csv(EVIDENCE).set_index("name")
    households = etb_row(q, "Number of households").to_numpy()  # thousands

    def total(row: pd.Series) -> np.ndarray:
        return row.to_numpy() * households / 1e6  # £bn a year

    vat_share_of_spending = etb_row(t8, "Value Added Tax", "Percentages of expenditure").to_numpy() / 100
    if groups == 10:  # Table 8 is by quintile: each decile takes its quintile's VAT share of spending
        vat_share_of_spending = np.repeat(vat_share_of_spending, 2)
    vat = total(etb_row(q, "Value Added Tax"))
    spending = vat / vat_share_of_spending
    labour = total(etb_row(q, "Wages and salaries") + etb_row(q, "Self-employment income"))
    capital = total(etb_row(q, "Private pensions") + etb_row(q, "Investment income") + etb_row(q, "Other income"))
    transfers = total(etb_row(q, "Total cash benefits"))
    income_tax = total(etb_row(q, "Income Tax"))
    nics = total(etb_row(q, "National Insurance contributions"))
    taxable = total(taxable_income(q))
    fuel_duty_households = total(etb_row(q, "Duty on hydrocarbon oils", "Indirect taxes (taxes on final"))
    fuel_duty_firms = total(etb_row(q, "Duty on hydrocarbon oils", "Indirect taxes (intermediate"))
    disposable = total(etb_row(q, "Disposable income"))
    council = total(etb_row(q, "Council Tax and Northern Ireland rates")) - np.abs(
        total(etb_row(q, "less: Council Tax benefit"))
    )

    # Basic-rate incidence and marginal rates: decile simulation (pairs of deciles for quintiles).
    sim = decile_taxes(d)
    sim["group"] = np.repeat(np.arange(1, 6), 2) if groups == 5 else np.arange(1, 11)
    sim["cost_1p_bn"] = sim["basic_rate_1p"] * sim["households"] / 1e6
    sim["labour_bn"] = sim["labour_income"] * sim["households"] / 1e6
    grouped = sim.groupby("group")
    cost_1p = grouped["cost_1p_bn"].sum().to_numpy()

    def labour_weighted(column: str) -> np.ndarray:
        return grouped.apply(lambda g: np.average(g[column], weights=g["labour_bn"]), include_groups=False).to_numpy()

    taum = labour_weighted("marginal_rate")
    kapm = labour_weighted("basic_marginal_share")

    # Energy budget shares: Family Spending, rescaled to the aggregate shares.
    base = read_parameters(BASE)
    weights = pd.Series(spending / spending.sum(), index=fs.index)
    energy = scale_energy_shares(fs, weights, energy_totals["psie"], energy_totals["psip"], energy_totals["psig"])

    # VAT: standard-rated share of non-energy spending, from VAT as a share of spending less
    # VAT on domestic energy (5%) and road fuel (20%), using Family Spending's own shares.
    domestic_energy = (fs["electricity"] + fs["gas"] + fs["other_fuels"]) / fs["total"]
    road_fuel = fs["road_fuel"] / fs["total"]
    non_energy_vat = (
        vat_share_of_spending
        - VAT_DOMESTIC_ENERGY / (1 + VAT_DOMESTIC_ENERGY) * domestic_energy.to_numpy()
        - VAT_STANDARD / (1 + VAT_STANDARD) * road_fuel.to_numpy()
    )
    vstd = non_energy_vat * (1 + VAT_STANDARD) / VAT_STANDARD / (1 - domestic_energy.to_numpy() - road_fuel.to_numpy())

    labour_share = labour / labour.sum()
    if quintiles is None:
        columns = ["q1", "q2", "q3", "q4", "q5"]
        hh = evidence.loc["htm_share_proposed", columns].astype(float).to_numpy()
        gradient = evidence.loc["labour_elasticity_gradient_crosscountry", columns].astype(float).to_numpy()
        sigh = base["sigmah"] * gradient / float(labour_share @ gradient)
        uk = evidence.loc["labour_elasticity_gradient_uk", columns].astype(float).to_numpy()
        sigh_uk = base["sigmah"] * uk / float(labour_share @ uk)  # sensitivity: the UK profile, same mean
    else:
        hh = to_deciles(quintiles["lam"].to_numpy())
        sigh = to_deciles(quintiles["sigh"].to_numpy())
        sigh_uk = to_deciles(quintiles["sigh_uk"].to_numpy())

    frame = pd.DataFrame(
        {
            "households_thousands": households,
            "spending_bn": spending,
            "disposable_income_bn": disposable,
            "sE": spending / spending.sum(),
            "sL": labour_share,
            "sK": capital / capital.sum(),
            "sTR": transfers / transfers.sum(),
            "sIT": cost_1p / cost_1p.sum(),
            "sFD": fuel_duty_households / fuel_duty_households.sum(),
            "lam": hh,
            "taua": (income_tax * labour / taxable + nics) / labour,
            "taum": taum,
            "kapm": kapm,
            "vstd": vstd,
            "sigh": sigh,
            "sigh_uk": sigh_uk,
            "psie": energy["psie"].to_numpy(),
            "psip": energy["psip"].to_numpy(),
            "psig": energy["psig"].to_numpy(),
            "cost_1p_bn_etb": cost_1p,
            "council_tax_bn": council,
            "ctw": council / council.sum(),
        },
        index=pd.Index(range(1, groups + 1), name="group"),
    )
    aggregates = {
        "trw": transfers.sum() / labour.sum(),
        "fdhc": fuel_duty_households.sum() / spending.sum(),
        "fdfc": fuel_duty_firms.sum() / spending.sum(),
        "etb_1p_yield_bn": cost_1p.sum(),
        "council_tax_bn": council.sum(),
    }
    return frame, aggregates


def levy_path(sales: dict[str, float], fiscal: dict[str, float]) -> tuple[pd.DataFrame, dict[str, float]]:
    """Quarterly path of the levy removed from bills, as a share of that year's retail revenue.

    Levy costs are in 2025 prices; retail revenue grows with real GDP from its 2025 level, so the
    levy's share of the price (and its cost as a share of GDP) falls with growth as well as with
    the schemes' own run-off.
    """
    costs = pd.read_csv(LEVIES)
    domestic, business = retail_revenue(sales)
    revenue = domestic + business  # £bn a year, 2025 prices
    liable = sales["final_consumption_2025"] - sales["eii_exempt_supply_2026_27"]
    domestic_ro_share = sales["domestic_consumption_2025"] / liable
    uplift = sales["price_uplift_2024_25_to_2025"]
    costs = costs[costs["fiscal_year"] >= REFORM_START].reset_index(drop=True)
    already_off = np.where(
        costs["fiscal_year"].isin(["2027-28", "2028-29"]),
        sales["budget_2025_domestic_ro_share_on_exchequer"] * domestic_ro_share,
        0.0,
    )
    gross = (costs["ro_cost_bn_2024_25_prices"] * (1 - already_off) + costs["fit_cost_bn_2024_25_prices"]) * uplift
    # BICS: from April 2027 the Exchequer already pays eligible manufacturers' RO and FiT costs
    # (about 16 TWh: £600m a year at £37.5/MWh), so removing the levies saves only the rest.
    bics_share = sales["bics_value_m"] / sales["bics_saving_per_mwh"] / liable
    start_year = costs["fiscal_year"].str[:4].astype(int)
    bics_on = (start_year >= 2027) & (start_year <= sales["bics_last_year"])
    costs["bics_bn_2025_prices"] = gross * bics_share * bics_on
    removed = gross - costs["bics_bn_2025_prices"]
    costs["removed_bn_2025_prices"] = removed
    growth = (1 + fiscal["real_growth"]) ** (costs["fiscal_year"].str[:4].astype(int) - PRICE_BASE_YEAR)
    costs["share_of_retail_revenue"] = removed / (revenue * growth)
    quarters = []
    for i, row in costs.iterrows():
        for k in range(4):
            quarters.append(
                {
                    "quarter": 4 * i + k + 1,
                    "fiscal_year": row["fiscal_year"],
                    "dlev": -float(row["share_of_retail_revenue"]),
                    "removed_bn_a_year": float(row["removed_bn_2025_prices"]),
                    "bics_bn_a_year": float(row["bics_bn_2025_prices"]),
                }
            )
    first = costs.iloc[0]
    full = float(first["removed_bn_2025_prices"])  # levies on bills at the start (none already off by then)
    first_growth = (1 + fiscal["real_growth"]) ** (int(REFORM_START[:4]) - PRICE_BASE_YEAR)
    return pd.DataFrame(quarters), {
        "retail_revenue_bn": revenue,
        "retail_revenue_domestic_bn": domestic,
        "slev": full / (revenue * first_growth),
        "domestic_ro_share": domestic_ro_share,
        "bics_share_of_liable_supply": float(bics_share),
    }


def write_include(frame: pd.DataFrame, values: dict[str, float], path: Path) -> None:
    """Household parameters by group (and the fiscal ratios) as Dynare parameter assignments."""
    kind = "Quintiles" if len(frame) == 5 else "Deciles"
    lines = [
        f"// Generated by models/levy-reform/calibrate_households.py on {date.today().isoformat()}.",
        "// Do not edit by hand: change the sources or the script and run it again.",
        f"// {kind} of individuals ranked by equivalised household disposable income.",
        "",
    ]
    for column in INCLUDE:
        lines.append(" ".join(f"{column}_{g} = {frame.loc[g, column]:.10g};" for g in frame.index))
    lines.append("")
    for name, value in values.items():
        lines.append(f"{name} = {value:.10g};")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_shocks(path: pd.DataFrame, target: Path) -> None:
    """The levy path as a Dynare ``shocks`` block body, one line per fiscal year."""
    lines = [f"// Generated by models/levy-reform/calibrate_households.py on {date.today().isoformat()}.", "var dlev;"]
    periods, values = [], []
    for _, group in path.groupby("fiscal_year", sort=False):
        periods.append(f"{group['quarter'].min()}:{group['quarter'].max()}")
        values.append(f"{group['dlev'].iloc[0]:.10g}")
    lines.append("periods " + " ".join(periods) + ";")
    lines.append("values " + " ".join(values) + ";")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_energy_include(values: dict[str, float], workings: dict[str, float], path: Path) -> None:
    lines = [
        f"// Generated by models/levy-reform/calibrate_households.py on {date.today().isoformat()}.",
        "// Do not edit by hand: change the sources or the script and run it again.",
        "// The base energy shares rescaled to 2035 demand (NESO Holistic Transition): electricity "
        f"{100 * workings['household_electricity_gdp_target']:.3f}% of GDP for households (incl. VAT),",
        f"// {100 * workings['business_electricity_gdp_target']:.3f}% for businesses; gas and road fuel scaled "
        "by their 2035 factors (calibrate_demand.py); Govbar keeps the base government share of GDP.",
        " ".join(f"{name} = {values[name]:.10g};" for name in ENERGY),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    sales = named(SALES)
    fiscal = named(FISCAL)
    energy, energy_workings = electricity_2025(sales, fiscal)
    quintiles, aggregates = group_primitives(5, energy)
    deciles, decile_aggregates = group_primitives(10, energy, quintiles)
    path, electricity = levy_path(sales, fiscal)
    years = 2.0  # 2025-26 to 2027-28
    gdp_2027 = fiscal["gdp_2025_26"] * (1 + fiscal["nominal_growth"]) ** years
    values = {
        "trw": aggregates["trw"],
        "fdhc": aggregates["fdhc"] * demand_factors()["household_road_fuel"],  # Duty falls with car fuel
        "fdfc": aggregates["fdfc"] * demand_factors()["business_oil"],
        "it1y": 100 * fiscal["basic_rate_1p_2027_28"] / gdp_2027,
        "vat1y": 100 * fiscal["vat_1pp_2027_28"] / gdp_2027,
        "debty": fiscal["debt_to_gdp"],
        "rhom": 1 - fiscal["debt_repricing_per_quarter"],
        "slev": electricity["slev"],
    }
    write_energy_include(energy, energy_workings, HERE / "energy_2035.mod")
    write_include(quintiles, values, HERE / "quintile_params.mod")
    write_include(deciles, values, HERE / "decile_params.mod")
    out = HERE / "outputs"
    out.mkdir(exist_ok=True)
    quintiles.to_csv(out / "quintile_calibration.csv", float_format="%.6g")
    deciles.to_csv(out / "household_calibration.csv", float_format="%.6g")
    path.to_csv(out / "levy_path.csv", index=False, float_format="%.10g")
    write_shocks(path, HERE / "levy_path_shocks.mod")
    checks = {f"decile_{k}": v for k, v in decile_aggregates.items()}
    summary = {**aggregates, **checks, **electricity, **values, **energy_workings, **energy}
    pd.Series(summary).to_csv(out / "calibration_aggregates.csv", header=["value"], float_format="%.6g")
    print(deciles[["lam", "sigh", "sigh_uk", "sE", "sIT", "sTR", "ctw", "taum", "psie"]].round(4).to_string())
    print(pd.Series(summary).round(5).to_string())


if __name__ == "__main__":
    main()
