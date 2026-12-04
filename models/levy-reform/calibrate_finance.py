"""Calibrate the cheaper-finance policy: bill savings, the public lending book and its fiscal flows.

The policy: from 2029-30 the state finances new clean power and transmission
investment (Clean Power 2030's £30bn a year of generation and £10bn of transmission, held to
2040-41) through public lending, NWF-style senior debt; guarantees and consumer-backed risk
sharing are compared in the fiscal accounting.

The cut in the cost of capital is derived from the debt terms: private debt costs the swap rate
plus its margin, which is gilts plus the margin less the gap between gilt and swap yields; public
lending costs gilts plus its margin. The saving on debt times gearing is the cut: 0.385pp for
generation and 0.30pp for transmission (column tag ``c``). Bounds of 0.25pp and 1pp (1pp needs
lower equity costs or higher gearing as well); 0.5pp and 2pp are also written, as earlier
sensitivities.

Each year's investment saves, every year over the asset's life, the difference between the
annual capital charge (annuity factor) at the private cost of capital and at the cut rate.
Competitive CfD auctions pass the generation saving to strike prices; the transmission saving
reaches bills only if Ofgem passes it through (assumed). Savings are in 2025 prices and are
expressed, like the levy path, as a share of retail electricity revenue growing with real GDP.

The lending book is senior debt (gearing times capex), drawn in the investment year and repaid
in equal instalments over the loan tenor. The lender charges gilts plus a margin; expected losses
are a share of the book a year.

the capacity wedge is the fall in the capital charge on new generation (the share of the
charge the cut saves), the cut in the required return that cheaper finance offers new low-carbon
capacity. It applies in full while the scheme lends and then falls with the share of the scheme's
generation vintages still in service, so capacity built under the scheme lasts its life.

Writes ``outputs/finance/finance_path.csv`` (annual, to 2078-79) and
``outputs/finance/finance_summary.csv``.

retail revenue is on 2035 demand (``calibrate_demand.py``), so the same savings in pounds
are a smaller share of bills.

Run:  python models/levy-reform/calibrate_finance.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
INPUTS = RAW / "clean-finance-2026" / "finance_inputs.csv"
SALES = HERE / "outputs" / "electricity_sales_2035.csv"  # 2025 sales scaled to 2035 demand
FISCAL = RAW / "levy-costs-2026" / "fiscal_parameters.csv"
OUT = HERE / "outputs" / "finance"
START = 2029
YEARS = 50  # 2029-30 to 2078-79; the 2040 transmission vintage saves to 2085-86, outside it (5e-6 in 2040-41)
UNIFORM = (0.25, 0.5, 1.0, 2.0)  # percentage points, the same for generation and transmission
PRICE_BASE_YEAR = 2025


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    return dict(zip(frame["name"], frame["value"].astype(float), strict=True))


def annuity(rate: float, life: float) -> float:
    """Annual capital charge per £ of capex: the capital recovery factor."""
    return rate / (1 - (1 + rate) ** -life)


def charge_saving(rate: float, cut_pp: float, life: float) -> float:
    """Annual saving per £ of capex when the cost of capital falls by cut_pp percentage points."""
    return annuity(rate, life) - annuity(rate - cut_pp / 100, life)


def debt_saving_pp(inputs: dict[str, float], margin: str) -> float:
    """Saving on each £ of debt (pp): private debt at swaps plus ``margin``, public lending at gilts plus its margin."""
    return inputs[margin] - inputs["gilt_ois_gap_pp"] - inputs["public_lending_margin_pp"]


def derived_cuts(inputs: dict[str, float]) -> tuple[float, float]:
    """Cut in the cost of capital (pp) for generation and transmission: gearing times the saving on debt."""
    gen = inputs["generation_gearing"] * debt_saving_pp(inputs, "private_debt_margin_pp")
    trans = inputs["transmission_gearing"] * debt_saving_pp(inputs, "transmission_debt_margin_pp")
    return gen, trans


def cuts(inputs: dict[str, float]) -> dict[str, tuple[float, float]]:
    """Column tag -> (generation cut, transmission cut) in pp: the derived central case ``c`` and uniform cuts."""
    out = {"c": derived_cuts(inputs)}
    out.update({f"{c:g}".replace(".", "p"): (c, c) for c in UNIFORM})
    return out


def retail_revenue(sales: dict[str, float]) -> float:
    """2025 retail electricity revenue, £bn excluding VAT (as calibrate_households.py)."""
    per_mwh = sales["domestic_bill_2025_26"] / sales["domestic_bill_consumption"] * 1000
    domestic = sales["domestic_consumption_2025"] * per_mwh / (1 + sales["domestic_vat_rate"]) / 1000
    business = (
        (sales["final_consumption_2025"] - sales["domestic_consumption_2025"]) * sales["non_domestic_price_2025"] / 100
    )
    return domestic + business


def vintage_profile(years: np.ndarray, vintages: np.ndarray, life: float) -> np.ndarray:
    """Matrix [year, vintage]: 1 while a vintage's saving runs (from the year after investment)."""
    age = years[:, None] - vintages[None, :]
    return ((age >= 1) & (age <= life)).astype(float)


def outstanding(years: np.ndarray, vintages: np.ndarray, tenor: float) -> np.ndarray:
    """Matrix [year, vintage]: share of a loan outstanding at the end of each year (straight-line repayment)."""
    age = years[:, None] - vintages[None, :]
    return np.where(age < 0, 0.0, np.clip(1 - age / tenor, 0.0, 1.0))


def build(inputs: dict[str, float], revenue: float, fiscal: dict[str, float]) -> tuple[pd.DataFrame, dict[str, float]]:
    years = np.arange(START, START + YEARS)
    vintages = np.arange(int(inputs["first_vintage"]), int(inputs["last_vintage"]) + 1)
    uplift = inputs["price_uplift_2024_to_2025"]
    gen_capex = inputs["generation_investment_bn"] * uplift  # £bn a year, 2025 prices
    trans_capex = inputs["transmission_investment_bn"] * uplift
    gen_on = vintage_profile(years, vintages, inputs["generation_life_years"])
    trans_on = vintage_profile(years, vintages, inputs["transmission_life_years"])
    frame = pd.DataFrame({"year": years})
    frame["fiscal_year"] = [f"{y}-{str(y + 1)[-2:]}" for y in years]
    growth = (1 + fiscal["real_growth"]) ** (years - PRICE_BASE_YEAR)
    frame["retail_revenue_bn"] = revenue * growth
    summary: dict[str, float] = {"retail_revenue_2025_bn": revenue}
    gen_cut, trans_cut = derived_cuts(inputs)
    summary.update(
        {
            "generation_cut_pp": gen_cut,
            "transmission_cut_pp": trans_cut,
            "capex_weighted_cut_pp": (gen_cut * gen_capex + trans_cut * trans_capex) / (gen_capex + trans_capex),
            "risk_adjusted_spread_pp": inputs["private_debt_margin_pp"] - inputs["gilt_ois_gap_pp"],
        }
    )
    for tag, (g_cut, t_cut) in cuts(inputs).items():
        gen_rate = charge_saving(inputs["generation_wacc"], g_cut, inputs["generation_life_years"])
        trans_rate = charge_saving(inputs["transmission_wacc"], t_cut, inputs["transmission_life_years"])
        gen = gen_on @ np.full(len(vintages), gen_capex * gen_rate)
        trans = trans_on @ np.full(len(vintages), trans_capex * trans_rate)
        frame[f"saving_generation_bn_{tag}"] = gen
        frame[f"saving_transmission_bn_{tag}"] = trans
        frame[f"saving_bn_{tag}"] = gen + trans
        frame[f"saving_share_{tag}"] = (gen + trans) / frame["retail_revenue_bn"]
        summary[f"generation_charge_saving_per_gbp_{tag}"] = gen_rate
        summary[f"transmission_charge_saving_per_gbp_{tag}"] = trans_rate
        summary[f"generation_charge_saving_share_{tag}"] = gen_rate / annuity(
            inputs["generation_wacc"], inputs["generation_life_years"]
        )
        lending = ((years >= vintages.min()) & (years <= vintages.max())).astype(float)
        alive = gen_on.sum(axis=1) / len(vintages)  # share of the scheme's generation vintages in service
        frame[f"capacity_wedge_{tag}"] = summary[f"generation_charge_saving_share_{tag}"] * np.maximum(lending, alive)
    gen_debt = inputs["generation_gearing"] * gen_capex
    trans_debt = inputs["transmission_gearing"] * trans_capex
    book = outstanding(years, vintages, inputs["generation_loan_tenor_years"]) @ np.full(len(vintages), gen_debt)
    book += outstanding(years, vintages, inputs["transmission_loan_tenor_years"]) @ np.full(len(vintages), trans_debt)
    frame["lending_book_bn"] = book
    frame["new_lending_bn"] = np.where(np.isin(years, vintages), gen_debt + trans_debt, 0.0)
    frame["margin_income_bn"] = inputs["public_lending_margin_pp"] / 100 * book
    frame["expected_losses_bn"] = inputs["expected_loss_rate"] * book
    frame["stress_write_off_bn"] = np.where(
        years == int(inputs["stress_year"]), inputs["stress_write_off_share"] * book, 0.0
    )
    summary.update(
        {
            "new_lending_bn_a_year": gen_debt + trans_debt,
            "capex_bn_a_year": gen_capex + trans_capex,
            "lcoe_check_offshore_share_per_pp": summary["generation_charge_saving_share_1"],
            "lcoe_check_energy_uk": inputs["lcoe_per_pp_wacc"],
        }
    )
    return frame, summary


def main() -> None:
    inputs = named(INPUTS)
    sales = named(SALES)
    fiscal = named(FISCAL)
    revenue = retail_revenue(sales)
    frame, summary = build(inputs, revenue, fiscal)
    for year in ("2033-34", "2040-41"):
        row = frame[frame["fiscal_year"] == year].iloc[0]
        for tag in cuts(inputs):
            summary[f"saving_bn_{tag}_{year}"] = float(row[f"saving_bn_{tag}"])
            summary[f"saving_share_{tag}_{year}"] = float(row[f"saving_share_{tag}"])
        summary[f"lending_book_bn_{year}"] = float(row["lending_book_bn"])
    first = frame[frame["year"] < START + 5]
    summary["saving_bn_c_first_five_average"] = float(first["saving_bn_c"].mean())
    summary["peak_lending_book_bn"] = float(frame["lending_book_bn"].max())
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT / "finance_path.csv", index=False, float_format="%.10g")
    pd.Series(summary).to_csv(OUT / "finance_summary.csv", header=["value"], float_format="%.6g")
    pd.set_option("display.width", 200)
    print(pd.Series(summary).round(4).to_string())
    cols = ["fiscal_year", "saving_bn_c", "saving_share_c", "saving_bn_1", "lending_book_bn", "margin_income_bn"]
    print(frame[cols].iloc[[0, 1, 4, 6, 11, 12, 20, 30, 40]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
