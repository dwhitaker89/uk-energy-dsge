"""Calibrate the three groups of non-energy firms and the extension of the reform to CfD and the capacity market.

Groups, from the ONS supply and use tables for 2024 (industries; energy industries and imputed rent
excluded):

1. Energy-intensive manufacturing: manufacturing industries whose electricity and gas purchases
   are at least 2.5% of output, plus basic iron and steel (an energy-intensive industry whose
   purchased energy understates its use, as steelworks generate power from their own process
   gases). Most of their electricity is exempt from the RO and FiT levies (EII exemption, BICS).
2. Other electricity-intensive firms: other industries whose electricity purchases are at least
   1.5% of output (retail, food and drink service, accommodation, telecoms, warehousing, water,
   rail, some food and metal processing). They pay the levies in full, and export little.
3. The rest of the economy.

For each group the script takes its shares of the non-energy sector's electricity, gas, oil,
labour and capital costs and its export intensity (exports as a share of output). The model
scales these to the aggregates, so the three groups add up to a single sector.

Electricity: each user (households, and each group) pays its own retail price. Households pay
the domestic price; manufacturers pay the manufacturing price (DESNZ QEP, Q4 2025); other firms pay
the price that makes business sales add up to 2025 consumption. The EII exempt supply is in
group 1; the BICS volume is spread over manufacturers' electricity not already exempt. The levy
per MWh is the same for every liable MWh, so its share of each user's price (``rho`` times the
average share ``slev``) differs with the user's price and exempt share.

Writes ``sector_params.mod`` (included by uk_energy_dsge.mod: generated, do not edit by hand) and, in
``outputs/``, ``sector_calibration.csv``, ``sector_industries.csv`` (the group of every industry)
and ``cfd_cm_path.csv`` (quarterly path of ``dlev2``: CfD and capacity market levies taken off
bills, as a share of retail revenue, for the extension variant).

Household and business electricity volumes (and the EII and BICS exemptions) are 2025's
scaled to their 2035 shares of GDP (``calibrate_demand.py``), so liable shares, levy shares and the
CfD and capacity market path are on 2035 demand.

Run:  python models/levy-reform/calibrate_sectors.py   (after calibrate_households.py)
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
SUT = RAW / "ons-supply-use-tables-2026" / "supublicationtablesbb26.xlsx"
SALES = HERE / "outputs" / "electricity_sales_2035.csv"  # 2025 sales scaled to 2035 demand
FISCAL = RAW / "levy-costs-2026" / "fiscal_parameters.csv"
CFD_CM = RAW / "levy-costs-2026" / "cfd_cm_costs.csv"
AGGREGATES = HERE / "outputs" / "calibration_aggregates.csv"

YEAR = 2024
EXCLUDED = {
    "D351": "electricity (the model's electricity sector)",
    "D352_3": "gas supply",
    "C19": "refined petroleum",
    "B05 & B06": "coal, oil and gas extraction",
    "L68A": "imputed rent of owner-occupiers (no business capital or labour)",
    "T97": "households as employers",
}
EXTRA_GROUP_1 = {"C241T243": "basic iron and steel: energy-intensive industry; purchases understate its energy use"}
PRODUCT_ALIASES = {  # product code -> industry code, where the two tables spell them differently
    "C11.01-6 & C12": "C1101T1106 & C12",
    "C241_3": "C241T243",
    "F41, F42 & F43": "F41, F42  & F43",
    "H493_5": "H493T495",
}
THRESHOLD_GROUP_1 = 0.025  # electricity and gas purchases, share of output (manufacturing)
THRESHOLD_GROUP_2 = 0.015  # electricity purchases, share of output (other industries)
REFORM_START = 2029
PRICE_BASE_YEAR = 2025
CFD_CM_QUARTERS = 160  # the extension runs for 40 years (held at the last forecast year in real terms)
LABELS = {
    "h": "Households",
    1: "Energy-intensive manufacturing",
    2: "Other electricity-intensive firms",
    3: "Rest of the economy",
}


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    return dict(zip(frame["name"], frame["value"].astype(float), strict=True))


def number(value: object) -> float:
    if value in (None, "", "-"):
        return 0.0
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return 0.0


def read_sut(path: Path = SUT) -> pd.DataFrame:
    """Industry columns of the 2024 intermediate consumption table, with exports by product."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    use = [list(r) for r in book[f"Table 2 - Int Con {YEAR}"].iter_rows(values_only=True)]
    codes = use[3]
    names = use[4]

    def row(label: str) -> list[object]:
        for r in use:
            if r[0] is not None and str(r[0]).strip() == label:
                return r
        for r in use:
            if r[1] is not None and str(r[1]).strip().lower().startswith(label.lower()):
                return r
        raise KeyError(label)

    rows = {
        "elec": row("CPA_D351"),
        "gas": row("CPA_D352_3"),
        "oil": row("CPA_C19"),
        "comp": row("Compensation of employees"),
        "gos": row("Gross operating surplus"),
        "gva": row("Gross valued added"),
        "output": row("Total output at basic prices"),
    }
    records = []
    for i in range(2, len(codes)):
        code = str(codes[i]).strip() if codes[i] else ""
        if not code or code.lower().startswith("total"):
            continue
        record = {"code": code, "name": str(names[i]).strip()}
        record.update({k: number(r[i]) for k, r in rows.items()})
        records.append(record)
    frame = pd.DataFrame(records)
    frame = frame[frame["output"] > 0].reset_index(drop=True)

    demand = [list(r) for r in book[f"Table 2 - Final Demand {YEAR}"].iter_rows(values_only=True)]
    header = demand[4]
    column = next(
        j
        for j, c in enumerate(header)
        if c and "total exports of goods and services" in str(c).replace("\n", " ").lower()
    )
    exports = {}
    for r in demand[5:]:
        if r[0] and str(r[0]).startswith("CPA_"):
            code = str(r[0]).strip()[4:]
            exports[PRODUCT_ALIASES.get(code, code)] = number(r[column])
    missing = sorted(set(frame["code"]) - set(exports))
    if missing:
        raise KeyError(f"no export row for industries {missing}")
    frame["exports"] = frame["code"].map(exports)
    return frame


def assign_groups(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame[~frame["code"].isin(EXCLUDED)].copy()
    manufacturing = out["code"].str.startswith("C")
    energy = (out["elec"] + out["gas"]) / out["output"]
    out["group"] = 3
    out.loc[manufacturing & (energy >= THRESHOLD_GROUP_1), "group"] = 1
    out.loc[out["code"].isin(EXTRA_GROUP_1), "group"] = 1
    out.loc[(out["group"] == 3) & (out["elec"] / out["output"] >= THRESHOLD_GROUP_2), "group"] = 2
    out["manufacturing"] = manufacturing
    return out


def electricity_by_user(industries: pd.DataFrame, sales: dict[str, float]) -> pd.DataFrame:
    """Prices, volumes, exempt shares and levy shares for households and the three groups (2025)."""
    domestic_price = (
        sales["domestic_bill_2025_26"] / sales["domestic_bill_consumption"] * 1000 / (1 + sales["domestic_vat_rate"])
    )
    business_twh = sales["final_consumption_2025"] - sales["domestic_consumption_2025"]
    business_bn = business_twh * sales["non_domestic_price_2025"] * 10 / 1000  # £bn excluding VAT
    manufacturing_price = sales["manufacturing_electricity_price_q4_2025"] * 10  # £ per MWh
    total = industries["elec"].sum()
    spend = industries.groupby(["group", "manufacturing"])["elec"].sum() / total * business_bn  # £bn
    manufacturing_twh = spend.xs(True, level="manufacturing") / manufacturing_price * 1000
    other_bn = spend.xs(False, level="manufacturing").sum()
    other_price = other_bn / (business_twh - manufacturing_twh.sum()) * 1000
    other_twh = spend.xs(False, level="manufacturing").reindex([1, 2, 3], fill_value=0.0) / other_price * 1000
    volume = manufacturing_twh.reindex([1, 2, 3], fill_value=0.0) + other_twh
    value = spend.groupby(level="group").sum().reindex([1, 2, 3])

    # Exempt supply: the EII exemption sits in group 1; BICS covers manufacturers' other electricity.
    eii = min(sales["eii_exempt_supply_2026_27"], float(manufacturing_twh.get(1, 0.0)))
    bics = sales["bics_value_m"] / sales["bics_saving_per_mwh"]  # TWh
    open_manufacturing = manufacturing_twh.reindex([1, 2, 3], fill_value=0.0).copy()
    open_manufacturing[1] -= eii
    bics_by_group = bics * open_manufacturing / open_manufacturing.sum()
    exempt = bics_by_group.copy()
    exempt[1] += eii
    liable = volume - exempt
    liable_total = sales["domestic_consumption_2025"] + liable.sum()
    revenue = sales["domestic_consumption_2025"] * domestic_price / 1000 + business_bn

    rows = [
        {
            "user": "h",
            "label": LABELS["h"],
            "spend_bn": sales["domestic_consumption_2025"] * domestic_price / 1000,
            "twh": sales["domestic_consumption_2025"],
            "price_gbp_mwh": domestic_price,
            "exempt_twh": 0.0,
        }
    ]
    for g in (1, 2, 3):
        rows.append(
            {
                "user": g,
                "label": LABELS[g],
                "spend_bn": float(value[g]),
                "twh": float(volume[g]),
                "price_gbp_mwh": float(value[g] / volume[g] * 1000),
                "exempt_twh": float(exempt[g]),
            }
        )
    users = pd.DataFrame(rows).set_index("user")
    users["exempt_share"] = users["exempt_twh"] / users["twh"]
    users["liable_twh"] = users["twh"] - users["exempt_twh"]
    users["liable_share"] = users["liable_twh"] / liable_total
    # levy per liable MWh is common, so the levy's share of a user's price relative to the average
    users["rho"] = (1 - users["exempt_share"]) * revenue / (users["price_gbp_mwh"] * liable_total / 1000)
    check = float((users["spend_bn"] / revenue * users["rho"]).sum())
    if abs(check - 1) > 1e-9:
        raise AssertionError(f"levy shares do not average to one: {check}")
    expected_liable = sales["final_consumption_2025"] - sales["eii_exempt_supply_2026_27"] - bics
    if abs(liable_total - expected_liable) > 1e-6:
        raise AssertionError(f"liable supply {liable_total} against {expected_liable}")
    return users


def group_shares(industries: pd.DataFrame) -> pd.DataFrame:
    sums = industries.groupby("group")[["output", "elec", "gas", "oil", "comp", "gos", "gva", "exports"]].sum()
    shares = (
        sums[["elec", "gas", "oil", "comp", "gos", "output", "gva", "exports"]]
        / sums[["elec", "gas", "oil", "comp", "gos", "output", "gva", "exports"]].sum()
    )
    out = shares.add_prefix("share_")
    out["export_intensity"] = sums["exports"] / sums["output"]
    out["elec_per_output"] = sums["elec"] / sums["output"]
    out["gas_per_output"] = sums["gas"] / sums["output"]
    out["labour_share_gva"] = sums["comp"] / sums["gva"]
    out["industries"] = industries.groupby("group")["code"].count()
    return out


def cfd_cm_path(sales: dict[str, float], fiscal: dict[str, float], revenue: float) -> pd.DataFrame:
    """Quarterly path of dlev2: CfD and capacity market levies taken off bills, share of retail revenue.

    Nominal OBR figures are deflated to 2025 prices with the EFO's implied inflation (nominal less
    real growth), held at the last forecast year in real terms, and divided by retail revenue grown
    with real GDP (as for the RO and FiT path).
    """
    costs = pd.read_csv(CFD_CM)
    inflation = (1 + fiscal["nominal_growth"]) / (1 + fiscal["real_growth"])
    start = costs["fiscal_year"].str[:4].astype(int)
    costs["bn_2025_prices"] = (costs["cfd_bn_nominal"] + costs["cm_bn_nominal"]) / inflation ** (
        start - PRICE_BASE_YEAR
    )
    last = costs.iloc[-1]
    rows = []
    for q in range(CFD_CM_QUARTERS):
        year = REFORM_START + q // 4
        label = f"{year}-{str(year + 1)[-2:]}"
        match = costs[costs["fiscal_year"] == label]
        real = float(match["bn_2025_prices"].iloc[0]) if len(match) else float(last["bn_2025_prices"])
        growth = (1 + fiscal["real_growth"]) ** (year - PRICE_BASE_YEAR)
        rows.append(
            {
                "quarter": q + 1,
                "fiscal_year": label,
                "dlev2": -real / (revenue * growth),
                "removed_bn_a_year": real,
                "forecast": bool(len(match)),
            }
        )
    return pd.DataFrame(rows)


def write_include(groups: pd.DataFrame, users: pd.DataFrame, path: Path) -> None:
    lines = [
        f"// Generated by models/levy-reform/calibrate_sectors.py on {date.today().isoformat()}.",
        "// Do not edit by hand: change the sources or the script and run it again.",
        "// Firm groups: 1 energy-intensive manufacturing, 2 other electricity-intensive firms, 3 the rest.",
        "// Shares of the non-energy sector's costs (ONS supply and use tables, 2024), export intensity,",
        "// and electricity users' levy shares relative to the average (rho) and liable MWh shares (lw).",
    ]
    for column, name in [
        ("share_elec", "she"),
        ("share_gas", "shg"),
        ("share_oil", "sho"),
        ("share_comp", "shl"),
        ("share_gos", "shk"),
        ("export_intensity", "xint"),
    ]:
        lines.append(" ".join(f"{name}_{g} = {groups.loc[g, column]:.10g};" for g in (1, 2, 3)))
    lines.append(
        f"rho_h = {users.loc['h', 'rho']:.10g}; "
        + " ".join(f"rho_{g} = {users.loc[g, 'rho']:.10g};" for g in (1, 2, 3))
    )
    lines.append(
        f"lw_h = {users.loc['h', 'liable_share']:.10g}; "
        + " ".join(f"lw_{g} = {users.loc[g, 'liable_share']:.10g};" for g in (1, 2, 3))
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    sales = named(SALES)
    fiscal = named(FISCAL)
    sut = read_sut()
    industries = assign_groups(sut)
    groups = group_shares(industries)
    users = electricity_by_user(industries, sales)
    revenue = float(users["spend_bn"].sum())
    aggregates = pd.read_csv(AGGREGATES, index_col=0)["value"]
    if abs(revenue - float(aggregates["retail_revenue_bn"])) > 1e-3:
        raise AssertionError(f"retail revenue {revenue} differs from calibrate_households.py's")
    path = cfd_cm_path(sales, fiscal, revenue)
    write_include(groups, users, HERE / "sector_params.mod")
    out = HERE / "outputs"
    industries.sort_values(["group", "code"]).to_csv(out / "sector_industries.csv", index=False, float_format="%.6g")
    table = groups.join(users.drop(index="h").drop(columns="label"), how="left")
    table.insert(0, "label", [LABELS[g] for g in table.index])
    households = users.loc[["h"]].copy()
    combined = pd.concat([table, households], axis=0)
    combined.index.name = "group"
    combined.to_csv(out / "sector_calibration.csv", float_format="%.6g")
    path.to_csv(out / "cfd_cm_path.csv", index=False, float_format="%.10g")
    pd.set_option("display.width", 200)
    print(combined.round(4).T.to_string())
    print(path.head(12).to_string(index=False))
    share = np.round(100 * users["liable_twh"] / users["liable_twh"].sum(), 1)
    print("liable supply by user (%):", share.to_dict())


if __name__ == "__main__":
    main()
