"""Calibrate retail energy prices: the household price cap's lag and households' wholesale shares.

How retail prices follow wholesale costs:

- households' electricity and gas prices are capped, as by Ofgem's price cap. Only the wholesale
  part lags; levies, network charges and other announced changes pass through on time. The gap
  between what households pay and what supplying them costs falls on UK capital owners (suppliers
  and their hedging counterparties), through firms' cash flow.
- gas prices to households and businesses move by the wholesale share of the bill, not one for
  one: ``wgh`` for households (Ofgem's cap: wholesale is 44% of a typical gas bill including VAT,
  so 46.2% of the price before VAT) and ``wgb`` for businesses (DESNZ: the gas price paid by power
  producers over the price paid by manufacturers, quarter 4 2025). Gas imports are valued at the
  wholesale part only; the rest of the bill is UK value added.

The cap's lag: weights on past wholesale prices taken from Ofgem's formula X-Y-Z [A]: each cap period of A
months is priced from the average wholesale price over an X-month window that closes Y months before the
period starts. Past spot prices stand
in for the Z-month forward prices Ofgem observes. Since October 2022 the formula is 3-1.5-12 [3]
(weights ``clw0`` to ``clw4`` on wholesale costs 0 to 4 quarters back: half on one quarter, half on
two); before that it was 6-2-12 [6], used only in the 2022 back-cast. Each set of weights is
checked against Ofgem's lag from wholesale prices to bills (8 months before, 5 months after).

Households' wholesale shares come from Ofgem's cap model (the
components of each cap since 2017, GB averages for a typical consumer). Ofgem sets EBIT and
headroom as a share of costs, so the shares are wholesale costs over costs excluding EBIT and
headroom: then the whole bill moves with costs. ``wgh`` is gas, ``weh`` electricity, both
direct fuel only and averaged over 2025 for the 2025 economy. The capacity market is a fixed,
auction-set cost that the levy reform treats as a levy, so it counts as non-wholesale (with it,
``weh`` would be 0.419). The 2022
back-cast measures prices against their 2018-19 average, so it uses 2018-19's shares
(``wgh_base``, ``weh_base`` in the calibration table). The quarterly components are written for
the back-cast, which targets the cap's wholesale and non-wholesale costs.

Writes ``retail.mod`` (included by uk_energy_dsge.mod: the quarterly cap and the shares),
``outputs/retail_calibration.csv``, ``outputs/cap_lag_weights.csv`` (both sets of weights and their
lags) and ``outputs/cap_components.csv`` (the cap's components by quarter and fuel).

Run:  python models/levy-reform/calibrate_retail.py   (before calibrate_households.py)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
INPUTS = ROOT / "data" / "raw" / "retail-energy-2026" / "retail_energy.csv"
CAP = ROOT / "data" / "raw" / "cap-and-switching-2026" / "inputs.csv"
OFGEM = ROOT / "data" / "raw" / "ofgem-cap-2026" / "default-tariff-cap-level.xlsx"
INCLUDE = HERE / "retail.mod"
OUT = HERE / "outputs"
LAGS = 5  # weights on wholesale costs 0 to 4 quarters back
REGIMES = {  # name -> (cap periods start in these months of the year, 0 = January)
    "quarterly": (0, 3, 6, 9),
    "six_monthly": (3, 9),  # April to September, October to March
}
FUELS = {"gas": ("Gas", ("DF",)), "electricity": ("Electricity: Single-Rate Metering Arrangement", ("DF",))}
BLOCK = 32  # columns per fuel in Ofgem's level tables
SHARE_YEARS = {"2025": ("2025Q1", "2025Q4"), "base": ("2018Q1", "2019Q4")}


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    values = pd.to_numeric(frame["value"], errors="coerce")
    return {n: float(v) for n, v in zip(frame["name"], values, strict=True) if not np.isnan(v)}


def lag_weights(observation: float, gap: float, period: float, starts: tuple[int, ...]) -> np.ndarray:
    """Weights on wholesale prices 0 to LAGS-1 quarters back implied by an X-Y-Z [A] cap formula.

    Each cap period starting in month S (counted from January) is priced at the average wholesale
    price over months [S - gap - observation, S - gap). A consumption quarter's weight on lag k is the
    share of that window falling k calendar quarters earlier; weights are averaged over the quarters
    of the year (a time-invariant approximation to a cap that steps every ``period`` months).
    Computed on a grid of half months.
    """
    step = 0.5
    weights = np.zeros(LAGS)
    quarters = 0
    for year_quarter in range(4):
        q_start = 3 * year_quarter
        cap_start = max(s for s in [*starts, *(s - 12 for s in starts)] if s <= q_start)
        assert q_start + 3 <= cap_start + period, "a consumption quarter must lie inside one cap period"
        window = np.arange(cap_start - gap - observation + step / 2, cap_start - gap, step)
        lags = year_quarter - np.floor(window / 3).astype(int)
        for k in lags:
            weights[k] += 1 / len(lags)
        quarters += 1
    return weights / quarters


def formula_lag_months(observation: float, gap: float, period: float) -> float:
    """Ofgem's lag from wholesale prices to bills: the window's midpoint to the cap period's midpoint."""
    return observation / 2 + gap + period / 2


def cap_quarters(period: str) -> pd.PeriodIndex:
    """'Oct 2020 - Mar 2021' -> the quarters it covers."""
    first, last = (part.strip().replace("June", "Jun").replace("Sept", "Sep") for part in period.split(" - "))
    start = pd.Period(pd.to_datetime(first, format="%b %Y"), freq="Q")
    end = pd.Period(pd.to_datetime(last, format="%b %Y"), freq="Q")
    return pd.period_range(start, end, freq="Q")


def ofgem_levels(path: Path = OFGEM) -> pd.DataFrame:
    """Ofgem's level tables, Other Payment Method at typical consumption: one row per fuel, component and period."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = [list(r) + [None] * (4 * BLOCK + 2) for r in book["1b Historical level tables"].iter_rows(values_only=True)]
    out = []
    for start in range(1, 4 * BLOCK, BLOCK):
        payment = fuel = consumption = heads = None
        for r in rows:
            if isinstance(r[1], str) and r[1].strip() in ("Other Payment Method", "Standard Credit", "PPM"):
                payment = r[1].strip()
            label = r[start]
            if not isinstance(label, str):
                continue
            label = label.strip()
            if label.startswith(("Electricity", "Gas", "Dual")):
                fuel = label
            elif label.endswith("consumption"):
                consumption, heads = label, r[start + 1 : start + BLOCK]
            elif heads is not None:
                for head, value in zip(heads, r[start + 1 : start + BLOCK], strict=True):
                    if isinstance(head, str) and head.strip():
                        out.append((payment, fuel, consumption, label, head.strip(), value))
    frame = pd.DataFrame(out, columns=["payment", "fuel", "consumption", "component", "period", "value"])
    frame["value"] = pd.to_numeric(frame["value"].replace("-", 0), errors="coerce").fillna(0.0)
    keep = (frame["payment"] == "Other Payment Method") & (frame["consumption"] == "Typical consumption")
    return frame[keep]


def typical_consumption(path: Path = OFGEM) -> dict[str, float]:
    """Ofgem's typical consumption for April 2018 to December 2025, kWh a year (sheet Notes)."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(book["Notes"].iter_rows(values_only=True))
    start = next(
        i for i, r in enumerate(rows) if any(isinstance(v, str) and "Typical consumption (MWh)" in v for v in r)
    )
    header = rows[start + 1]
    col = next(k for k, v in enumerate(header) if isinstance(v, str) and v.startswith("April 2018"))
    out = {}
    for r in rows[start + 2 : start + 6]:
        if isinstance(r[1], str) and r[1].startswith("Electricity - Single"):
            out["electricity"] = 1000 * float(r[col])
        elif isinstance(r[1], str) and r[1].strip() == "Gas":
            out["gas"] = 1000 * float(r[col])
    return out


def cap_components(levels: pd.DataFrame) -> pd.DataFrame:
    """The cap's components by quarter and fuel (£ a year excluding VAT, typical consumption, GB average)."""
    rows = []
    for fuel, (name, wholesale) in FUELS.items():
        table = levels[levels["fuel"] == name].pivot(index="period", columns="component", values="value")
        for period, r in table.iterrows():
            margin = float(r["EBIT"] + r["HAP"])
            total = float(r["Total_GB average"])
            whole = float(sum(r[c] for c in wholesale))
            for quarter in cap_quarters(str(period)):
                rows.append({"quarter": str(quarter), "fuel": fuel, "wholesale": whole, "costs": total - margin,
                             "non_wholesale": total - margin - whole, "ebit_headroom": margin, "total": total,
                             "total_inc_vat": float(r["Total inc VAT"])})  # fmt: skip
    return pd.DataFrame(rows).sort_values(["fuel", "quarter"]).reset_index(drop=True)


def wholesale_share(components: pd.DataFrame, fuel: str, years: tuple[str, str]) -> float:
    """Wholesale costs over costs excluding EBIT and headroom, averaged over the quarters given."""
    rows = components[(components["fuel"] == fuel) & components["quarter"].between(*years)]
    return float(rows["wholesale"].sum() / rows["costs"].sum())


def v15_wgh(inputs_path: Path = INPUTS) -> float:
    """An alternative wholesale share of households' gas price (44% of a typical bill including VAT; Nesta)."""
    inputs = named(inputs_path)
    return inputs["household_gas_wholesale_share"] * (1 + inputs["household_gas_vat"])


def retail(inputs: dict[str, float], cap: dict[str, float], components: pd.DataFrame) -> dict[str, float]:
    """Households' and businesses' wholesale shares, and the quarterly cap's lag weights."""
    values = {
        "wgh": wholesale_share(components, "gas", SHARE_YEARS["2025"]),
        "wgb": inputs["power_producers_gas_price_q4_2025"] / inputs["manufacturing_gas_price_q4_2025"],
        "weh": wholesale_share(components, "electricity", SHARE_YEARS["2025"]),
    }
    w = regime_weights(cap, "quarterly")
    values.update({f"clw{k}": float(w[k]) for k in range(LAGS)})
    return values


def base_shares(components: pd.DataFrame) -> dict[str, float]:
    """2018-19's shares, for the back-cast (its prices are measured against their 2018-19 average)."""
    return {
        "wgh_base": wholesale_share(components, "gas", SHARE_YEARS["base"]),
        "weh_base": wholesale_share(components, "electricity", SHARE_YEARS["base"]),
    }


def regime_weights(cap: dict[str, float], regime: str) -> np.ndarray:
    return lag_weights(
        cap[f"cap_{regime}_observation_months"],
        cap[f"cap_{regime}_gap_months"],
        cap[f"cap_{regime}_period_months"],
        REGIMES[regime],
    )


def table(cap: dict[str, float]) -> pd.DataFrame:
    rows = {}
    for regime in REGIMES:
        w = regime_weights(cap, regime)
        x, y, a = (cap[f"cap_{regime}_{n}_months"] for n in ("observation", "gap", "period"))
        rows[regime] = {
            **{f"clw{k}": w[k] for k in range(LAGS)},
            "mean_lag_quarters": float(np.arange(LAGS) @ w),
            "formula_lag_months": formula_lag_months(x, y, a),
            "ofgem_lag_months": cap[f"cap_lag_{regime}_months"],
        }
    return pd.DataFrame(rows).T


def main() -> None:
    cap = named(CAP)
    components = cap_components(ofgem_levels())
    values = retail(named(INPUTS), cap, components)
    lines = [
        "// Generated by models/levy-reform/calibrate_retail.py from data/raw/retail-energy-2026/,",
        "// data/raw/cap-and-switching-2026/ and data/raw/ofgem-cap-2026/. Do not edit by hand.",
        "// Wholesale share of businesses' gas prices (wgb).",
        "// The price cap's weights on wholesale costs 0 to 4 quarters back (Ofgem's 3-1.5-12 [3]).",
        "// Households' wholesale shares of gas (wgh) and electricity (weh) costs, 2025 (Ofgem).",
        " ".join(f"{k} = {v:.10g};" for k, v in values.items()),
    ]
    INCLUDE.write_text("\n".join(lines) + "\n")
    OUT.mkdir(exist_ok=True)
    table_values = {**values, **base_shares(components)}
    pd.Series(table_values, name="value").rename_axis("name").to_csv(
        OUT / "retail_calibration.csv", float_format="%.10g"
    )
    components.to_csv(OUT / "cap_components.csv", index=False, float_format="%.6g")
    weights = table(cap)
    weights.to_csv(OUT / "cap_lag_weights.csv", index_label="regime", float_format="%.6g")
    print(pd.Series(table_values).round(6).to_string())
    print(weights.round(4).to_string())


if __name__ == "__main__":
    main()
