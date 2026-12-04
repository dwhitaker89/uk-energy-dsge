"""Write the CBP model's results tables in README.md, docs/interventions.md and docs/evidence-note.md.

No figure in these tables is typed by hand. Each sits between ``<!-- generated:NAME -->`` and
``<!-- /generated:NAME -->`` and is rewritten from ``outputs/cbp/*_central.csv`` (``run_cbp.py``) and
``review/ranges_cbp.csv`` and ``review/drivers_cbp.csv`` (``review/ranges_cbp.py``), and the higher rate's from
``outputs/cbp/higher_rate_*.csv`` (``calibrate_cbp_households.py``) and ``review/higher_rate_probe.csv``
(``review/higher_rate_probe.py``); the funding matrix from ``review/financing_matrix.csv``
(``review/financing_matrix.py``) and the Electricity Generator Levy's runs from ``outputs/cbp/egl_support_central.csv``.
The levy reform's decile table in README.md is built from ``outputs/cbp/years_central.csv``, with GDP from
``outputs/cbp/summary_central.csv``.
``tests/test_doc_tables.py``
checks the documents match the outputs. Figures in the prose around the tables are checked by hand.

    python -I models/levy-reform/write_cbp_tables.py
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "outputs" / "cbp"
REVIEW = HERE / "review"
README = ROOT / "README.md"
INTERVENTIONS = ROOT / "docs" / "interventions.md"
EVIDENCE = ROOT / "docs" / "evidence-note.md"


def render(text: str, tables: dict[str, Callable[[], str]]) -> str:
    """The document with every generated block rewritten from the outputs."""
    for name, build in tables.items():
        pattern = re.compile(rf"(<!-- generated:{name} -->\n).*?(\n<!-- /generated:{name} -->)", re.S)
        if not pattern.search(text):
            raise ValueError(f"no generated:{name} block")
        text = pattern.sub(lambda m, b=build: m.group(1) + b() + m.group(2), text)
    return text


LONG = {  # run -> label in interventions.md
    "levies_off_bills__lump_sum": "1 RO and FiT levies: own effect (lump-sum tax, benchmark)",
    "levies_off_bills__vat": "1 (VAT)",
    "levies_off_bills__income_tax": "1 (basic-rate income tax)",
    "levies_off_bills__higher_rate": "1 (higher-rate income tax)",
    "levies_off_bills__borrow_then_tax": "1 (borrow, then basic-rate income tax)",
    "levies_off_bills__borrow_then_cut": "1 (borrow, then cut spending)",
    "cheaper_finance__vat": "2 Public lending (VAT steadies debt)",
    "cheaper_finance__vat__loan_book_counted": "2 (VAT; markets count the loans as debt)",
    "cheaper_finance__income_tax": "2 (income tax steadies debt)",
    "network_on_time__vat": "3 Network and connections on time",
    "storage__vat": "4 Storage",
}
SHORT = {  # run -> label in the README
    "levies_off_bills__lump_sum": "1 Levies: own effect (benchmark)",
    "levies_off_bills__vat": "1 Levies (VAT)",
    "levies_off_bills__income_tax": "1 Levies (basic-rate income tax)",
    "levies_off_bills__higher_rate": "1 Levies (higher-rate income tax)",
    "levies_off_bills__borrow_then_tax": "1 Levies (borrow, then income tax)",
    "cheaper_finance__vat": "2 Public lending",
    "cheaper_finance__vat__loan_book_counted": "2 Public lending, loans counted as debt",
    "network_on_time__vat": "3 Network on time",
    "storage__vat": "4 Storage",
}
RANGE_LABELS = {
    "levies_off_bills": "1 Levies (VAT)",
    "cheaper_finance": "2 Public lending",
    "network_on_time": "3 Network on time",
    "storage": "4 Storage",
}


def row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def table(header: list[str], rows: list[list[str]]) -> str:
    return "\n".join([row(header), row(["---"] * len(header)), *(row(r) for r in rows)])


def signed(x: float, places: int) -> str:
    """+0.023, -0.046 and 0.000 (no sign on zero once rounded)."""
    text = f"{x:+.{places}f}"
    return text[1:] if float(text) == 0 else text


def pct(x: float) -> str:
    return signed(x, 3) + "%"


def pounds(x: float) -> str:
    """A bill change in whole pounds: -£78, +£12 or £0."""
    n = round(x)
    return "£0" if n == 0 else f"{'-' if n < 0 else '+'}£{abs(n)}"


def bn(x: float) -> str:
    return f"{'-' if round(x, 1) < 0 else ''}£{abs(x):.1f}bn"


def summary() -> pd.DataFrame:
    """run_cbp.py's runs, with cheaper finance's loan-book case (review/finance_risks_cbp.py) shown beside them."""
    risks = pd.read_csv(REVIEW / "finance_risks_cbp.csv")
    counted = risks[risks["case"] == "loan_book_counted"].drop(columns=["case", "label"])
    counted["gdp_per_pound_10y_pence"] = float("nan")  # no direct Exchequer cost: VAT only meets the extra interest
    return pd.concat([pd.read_csv(OUT / "summary_central.csv"), counted]).set_index("run")


def tax_change(run: str, r: pd.Series) -> str:
    if "lump_sum" in run:
        return "lump-sum tax (benchmark)"
    if "borrow_then_tax" in run:
        return "none for five years"
    if "borrow_then_cut" in run:
        return "none"
    if r["higher_rate_5y_p"] and abs(r["higher_rate_5y_p"]) >= 0.005:
        return f"Higher rate {signed(r['higher_rate_5y_p'], 2)}p"
    if r["basic_rate_5y_p"] and abs(r["basic_rate_5y_p"]) >= 0.005:
        return f"Basic rate {signed(r['basic_rate_5y_p'], 2)}p"
    return f"VAT {signed(r['vat_5y_pp'], 2)}pp"


def per_pound(x: float) -> str:
    return "" if math.isnan(x) else f"{round(x)}p"


def readme_results() -> str:
    s = summary()
    rows = [
        [
            label,
            pct(r["gdp_10y_pct"]),
            pct(r["consumption_10y_pct"]),
            pct(r["d1_consumption_10y_pct"]),
            pct(r["gdp_2040_41_pct"]),
            bn(r["gdp_pv_gbp_bn"]),
            pounds(r["bill_2029_30_gbp"]),
            pounds(r["bill_2040_41_gbp"]),
        ]
        for run, label in SHORT.items()
        for r in [s.loc[run]]
    ]
    header = [
        "Intervention (funding)",
        "GDP 10 yrs",
        "Consumption 10 yrs",
        "Decile 1, 10 yrs",
        "GDP in 2040-41",
        "GDP, present value",
        "Bill 2029-30",
        "Bill 2040-41",
    ]
    return table(header, rows)


def results() -> str:
    s = summary()
    rows = [
        [
            label,
            pct(r["gdp_10y_pct"]),
            pct(r["consumption_10y_pct"]),
            pct(r["d1_consumption_10y_pct"]),
            pct(r["d10_consumption_10y_pct"]),
            pct(r["gdp_5y_pct"]),
            pct(r["gdp_2040_41_pct"]),
            bn(r["gdp_pv_gbp_bn"]),
            bn(r["consumption_pv_gbp_bn"]),
            per_pound(r["gdp_per_pound_10y_pence"]),
            tax_change(run, r),
            signed(r["debt_2033_34_pct_gdp"], 1),
        ]
        for run, label in LONG.items()
        for r in [s.loc[run]]
    ]
    header = [
        "Intervention (funding)",
        "GDP 10 yrs",
        "Consumption 10 yrs",
        "Decile 1, 10 yrs",
        "Decile 10, 10 yrs",
        "GDP 5 yrs",
        "GDP 2040-41",
        "GDP, present value",
        "Consumption, present value",
        "GDP per £1 of tax",
        "Tax change, 5 yrs",
        "Debt 2033-34 (% GDP)",
    ]
    return table(header, rows)


def ranges() -> str:
    r = pd.read_csv(REVIEW / "ranges_cbp.csv").set_index(["intervention", "measure"])
    d = pd.read_csv(REVIEW / "drivers_cbp.csv")
    rows = []
    for iv, label in RANGE_LABELS.items():
        g, c = r.loc[(iv, "gdp")], r.loc[(iv, "c")]
        top = d[(d.intervention == iv) & (d.measure == "gdp")].sort_values("swing", ascending=False).iloc[0]
        rows.append(
            [
                label,
                ", ".join(pct(g[k]) for k in ("low", "central", "high")),
                ", ".join(pct(c[k]) for k in ("low", "central", "high")),
                top["driver"],
                f"{pct(g['if gdp rule'])}, {pct(c['if gdp rule'])}",
            ]
        )
    header = [
        "Intervention",
        "GDP 10 yrs: low, central, high",
        "Consumption 10 yrs: low, central, high",
        "Biggest driver of GDP",
        "Under a Bank rule on GDP (GDP, consumption)",
    ]
    return table(header, rows)


def premium() -> str:
    p = pd.read_csv(OUT / "premium_sensitivity_central.csv").set_index("run")
    s = summary()
    labels = {
        "borrow_then_tax": "1 Levies: borrow, then income tax",
        "borrow_then_cut": "1 Levies: borrow, then cut spending",
    }
    rows = []
    for route, label in labels.items():
        r = p.loc[f"levies_off_bills__{route}__premium_4bp"]
        rows.append(
            [
                label,
                pct(r["gdp_5y_pct"]),
                pct(r["gdp_10y_pct"]),
                pct(r["consumption_10y_pct"]),
                pct(s.loc[f"levies_off_bills__{route}", "gdp_10y_pct"]),
            ]
        )
    return table(["Borrowing route", "GDP 5 yrs", "GDP 10 yrs", "Consumption 10 yrs", "Central GDP 10 yrs (3bp)"], rows)


def bills() -> str:
    b = pd.read_csv(OUT / "bills_by_year_central.csv").set_index("fiscal_year")
    columns = {
        "levies_off_bills__vat": "1 Levies",
        "cheaper_finance__vat": "2 Public lending",
        "network_on_time__vat": "3 Network on time",
        "storage__vat": "4 Storage",
    }
    years = ["2029-30", "2031-32", "2033-34", "2035-36", "2037-38", "2040-41"]
    rows = [[y, *(pounds(b.loc[y, c]) for c in columns)] for y in years]
    return table(["Year", *columns.values()], rows)


def who_pays() -> str:
    s = summary()
    columns = {
        "public_borrowing": "Public borrowing",
        "funding_measure": "Taxpayers (funding measure)",
        "bill_payers": "All bill payers",
        "generators_constraint_income": "Generators' constraint and curtailment income",
        "network_owners_paid_sooner": "Network owners (paid sooner)",
        "overseas_owners": "Of these two, overseas owners",
        "storage_costs_paid_abroad": "Storage costs paid abroad",
        "investors_cheaper_finance": "Investors (cheaper finance)",
        "gas_imports_for_power": "Gas imports for power (saving)",
    }
    runs = {
        "levies_off_bills__vat": "1 Levies (VAT)",
        "levies_off_bills__higher_rate": "1 (higher-rate income tax)",
        "levies_off_bills__borrow_then_tax": "1 (borrow, then income tax)",
        "cheaper_finance__vat": "2 Public lending (VAT)",
        "network_on_time__vat": "3 Network on time",
        "storage__vat": "4 Storage",
    }

    def cell(x: float) -> str:
        if abs(x) < 1e-9:
            return ""
        v = round(x / 1000, 1)
        return "0.0" if v == 0 else f"{v:+.1f}"

    rows = [[label, *(cell(s.loc[run, f"{k}_5y_gbp_m"]) for k in columns)] for run, label in runs.items()]
    return table(["Intervention (funding)", *columns.values()], rows)


def resilience() -> str:
    r = pd.read_csv(OUT / "resilience_central.csv")
    labels = {
        "plan, hours (gas sets the price 50%)": "Plan: gas sets the price 50% of hours",
        "storage, hours (30%)": "With storage and flexibility: 30% of hours",
        "plan, price-weighted (68%)": "Plan, price-weighted (68%)",
        "storage, price-weighted (48%)": "With storage, price-weighted (48%)",
    }
    rows = [
        [
            labels[x["case"]],
            pct(x["gdp_2y_pct"]),
            pct(x["consumption_2y_pct"]),
            signed(x["household_electricity_price_2y_pct"], 2) + "%",
            pounds(x["bill_dual_fuel_2y_gbp"]),
        ]
        for _, x in r.iterrows()
    ]
    return table(["Case", "GDP", "Consumption", "Household electricity price", "Household bill"], rows)


def per_unit() -> str:
    u = pd.read_csv(OUT / "per_unit_central.csv")
    rows = []
    for channel in dict.fromkeys(u["channel"]):
        gap = u[(u.channel == channel) & (u.rule == "gap")].iloc[0]
        old = u[(u.channel == channel) & (u.rule == "gdp")].iloc[0]
        rows.append(
            [
                gap["label"],
                signed(old["gdp_10y_pct"], 3),
                signed(gap["gdp_10y_pct"], 3),
                signed(gap["gdp_5y_pct"], 3),
                signed(gap["consumption_5y_pct"], 3),
            ]
        )
    header = [
        "Channel (one unit)",
        "GDP 10 yrs, rule on GDP",
        "GDP 10 yrs, gap rule",
        "GDP 5 yrs, gap rule",
        "Consumption 5 yrs, gap rule",
    ]
    return table(header, rows)


FIT_ROWS = {  # statistic -> (label, format)
    "higher_share": ("Taxpayers paying the higher rate", "pct"),
    "additional_share": ("Taxpayers paying the additional rate", "pct"),
    "tax_share_higher_band": ("Liabilities due at the higher rate", "pct"),
    "tax_share_additional_band": ("Liabilities due at the additional rate", "pct"),
    "top1_income_share": ("Top 1% of taxpayers' share of income", "pct"),
    "top10_income_share": ("Top 10% of taxpayers' share of income", "pct"),
    "higher_over_basic_base": ("Static higher-rate base / basic-rate base", "ratio"),
    "top1_tax_share": ("Top 1% of taxpayers' share of income tax", "pct"),
    "top10_tax_share": ("Top 10% of taxpayers' share of income tax", "pct"),
    "tax_share_higher_payers": ("Liabilities of higher-rate taxpayers", "pct"),
    "tax_share_additional_payers": ("Liabilities of additional-rate taxpayers", "pct"),
    "avg_rate_basic": ("Average rate, basic-rate taxpayers", "pct"),
    "avg_rate_higher": ("Average rate, higher-rate taxpayers", "pct"),
    "share_income_under_20k": ("Taxpayers with income under £20,000", "pct"),
    "taxpayers_m": ("Taxpayers (millions)", "m"),
    "higher_m": ("Higher-rate taxpayers (millions)", "m"),
    "taxpayers_income_over_1m": ("Taxpayers with income over £1m (thousands)", "k"),
}
VARIANT_COLUMNS = {
    "assumed": "Basic rate's spread",
    "lognormal": "One log-normal",
    "central": "Central",
    "counts": "Counts",
}


def fit() -> str:
    """The higher rate's household calibrations against HMRC's 2023-24 statistics."""
    c = pd.read_csv(OUT / "higher_rate_calibration.csv").set_index("statistic")
    fmt = {
        "pct": lambda x: f"{100 * x:.1f}%",
        "ratio": lambda x: f"{x:.2f}",
        "m": lambda x: f"{x:.1f}",
        "k": lambda x: f"{1000 * x:.0f}",
    }
    rows = []
    for stat, (label, kind) in FIT_ROWS.items():
        role = "target" if c.loc[stat, "role"] == "target" else "check"
        rows.append(
            [label, role, fmt[kind](c.loc[stat, "hmrc"]), *(fmt[kind](c.loc[stat, v]) for v in VARIANT_COLUMNS)]
        )
    return table(["HMRC 2023-24 statistic", "Role", "HMRC", *VARIANT_COLUMNS.values()], rows)


def higher_rate_deciles() -> str:
    """Each decile's share of the cost of 1p on the higher rate, and its exposure at the margin."""
    v = pd.read_csv(OUT / "higher_rate_variants.csv")
    first, central = (v[v["variant"] == k].set_index("decile") for k in ("assumed", "central"))
    rows = [
        [
            str(j),
            f"{100 * first.loc[j, 'sHR']:.1f}%",
            f"{100 * central.loc[j, 'sHR']:.1f}%",
            f"{first.loc[j, 'kaph']:.2f}",
            f"{central.loc[j, 'kaph']:.2f}",
        ]
        for j in range(1, 11)
    ]
    header = [
        "Decile",
        "Share of cost, basic rate's spread",
        "Share of cost, central",
        "Exposure, basic rate's spread",
        "Exposure, central",
    ]
    return table(header, rows)


PROBE_LABELS = {
    "central": "Central calibration (the model's)",
    "assumed": "The basic rate's spread (log-normal 0.5)",
    "lognormal": "One log-normal per decile",
    "counts": "Pareto tail, matched to numbers of taxpayers",
    "static_yield": "Central, static yield of 1p (x1.25)",
    "half_exposure": "Central, half the exposure at the margin",
    "no_exposure": "Central, no exposure at the margin",
    "basic_rate": "Basic-rate route, for comparison",
}


def probe() -> str:
    """The higher-rate route under each household calibration and sensitivity (review/higher_rate_probe.py)."""
    t = pd.read_csv(REVIEW / "higher_rate_probe.csv").set_index("run")
    rows = [
        [
            label,
            pct(t.loc[run, "gdp_10y_pct"]),
            pct(t.loc[run, "consumption_10y_pct"]),
            pct(t.loc[run, "cq_10_10y_pct"]),
            per_pound(t.loc[run, "gdp_per_pound_10y_pence"]),
            f"{t.loc[run, 'higher_rate_5y_p']:+.2f}p" if run != "basic_rate" else "",
            f"{t.loc[run, 'hours_per_pound_vs_basic']:.1f}",
        ]
        for run, label in PROBE_LABELS.items()
    ]
    header = [
        "Run",
        "GDP 10 yrs",
        "Consumption 10 yrs",
        "Top decile consumption 10 yrs",
        "GDP per £1 raised, 10 yrs",
        "Higher rate, 5 yrs",
        "Hours per £ raised, basic rate = 1",
    ]
    return table(header, rows)


MATRIX_ROUTES = {  # route -> column
    "vat": "VAT",
    "income_tax": "Basic rate",
    "higher_rate": "Higher rate",
    "borrow_then_tax": "Borrow, then basic rate",
    "borrow_then_cut": "Borrow, then spending cuts",
    "lump_sum": "Lump-sum tax (no distortion)",
}
MATRIX_ROWS = {
    "levies_off_bills": "1 Levies off bills",
    "cheaper_finance": "2 Cheaper finance",
    "network_on_time": "3 Network on time",
    "storage": "4 Storage",
}


def _matrix(column: str, corner: str) -> str:
    m = pd.read_csv(REVIEW / "financing_matrix.csv")
    m = m[m["case"] == "central"].set_index(["intervention", "route"])
    rows = [
        [label, *(pct(m.loc[(key, route), column]) if (key, route) in m.index else "n/a" for route in MATRIX_ROUTES)]
        for key, label in MATRIX_ROWS.items()
    ]
    return table([corner, *MATRIX_ROUTES.values()], rows)


def financing_gdp() -> str:
    """GDP over ten years for each intervention under each way of paying for it."""
    return _matrix("gdp_10y_pct", "GDP, 10 yrs")


def financing_consumption() -> str:
    """Consumption over ten years for each intervention under each way of paying for it."""
    return _matrix("consumption_10y_pct", "Consumption, 10 yrs")


PER_POUND_ROWS = [  # (route, case, label)
    ("lump_sum", "central", "Lump-sum tax: the policy's own effect"),
    ("vat", "central", "VAT"),
    ("income_tax", "central", "Basic rate"),
    ("income_tax", "half the basic rate's exposure", "Basic rate, half the hours response"),
    ("income_tax", "basic rate from the fitted spread", "Basic rate, refitted to HMRC's income spread"),
    ("higher_rate", "central", "Higher rate"),
    ("higher_rate", "half the higher rate's exposure", "Higher rate, half the hours response"),
    ("higher_rate", "static yield of 1p", "Higher rate, static yield of 1p"),
    ("borrow_then_tax", "central", "Borrow, then basic rate"),
    ("borrow_then_cut", "central", "Borrow, then spending cuts"),
]


def financing_per_pound() -> str:
    """The levy reform per £1 of its Exchequer cost: the policy's own effect and what each way of paying costs."""
    m = pd.read_csv(REVIEW / "financing_matrix.csv")
    m = m[m["intervention"] == "levies_off_bills"].set_index(["route", "case"])
    own = m.loc[("lump_sum", "central"), "gdp_per_pound_of_cost_pence"]
    rows = []
    for route, case, label in PER_POUND_ROWS:
        r = m.loc[(route, case)]
        rows.append(
            [
                label,
                pct(r["gdp_5y_pct"]),
                pct(r["gdp_10y_pct"]),
                pct(r["gdp_2040_41_pct"]),
                per_pound(r["gdp_per_pound_of_cost_pence"]),
                "" if route == "lump_sum" else per_pound(own - r["gdp_per_pound_of_cost_pence"]),
                pct(r["consumption_10y_pct"]),
            ]
        )
    header = [
        "How the levies are paid for",
        "GDP 5 yrs",
        "GDP 10 yrs",
        "GDP 2040-41",
        "GDP per £1 of cost, 10 yrs",
        "Cost of paying this way, per £1",
        "Consumption 10 yrs",
    ]
    return table(header, rows)


EGL_LABELS = {
    "no_support": "No support",
    "egl_support": "Levy recycled as bill support",
    "borrowed_support": "Same support, paid by borrowing",
    "egl_only": "Levy, no support",
    "egl_support_new_in_scope": "Levy as bill support, new stations in scope",
}


def millions(x: float) -> str:
    return "" if round(x) == 0 else f"£{x:,.0f}m"


def egl() -> str:
    """A 10% rise in world gas prices with shock-time support paid by the Electricity Generator Levy."""
    e = pd.read_csv(OUT / "egl_support_central.csv").set_index("case")
    rows = [
        [
            label,
            pct(e.loc[case, "gdp_2y_pct"]),
            pct(e.loc[case, "consumption_2y_pct"]),
            pct(e.loc[case, "d1_consumption_2y_pct"]),
            pounds(e.loc[case, "bill_dual_fuel_2y_gbp"]),
            millions(e.loc[case, "levy_receipts_2y_gbp_m"]),
            millions(e.loc[case, "paid_by_overseas_owners_2y_gbp_m"]),
            millions(e.loc[case, "bill_support_2y_gbp_m"]),
            signed(e.loc[case, "debt_5y_pct_gdp"], 3),
            pct(e.loc[case, "low_carbon_capacity_5y_pct"]),
        ]
        for case, label in EGL_LABELS.items()
    ]
    h = pd.read_csv(REVIEW / "egl_bounds_cbp.csv").set_index("case").loc["egl_support_half_hedged"]
    overseas = e.loc["egl_support", "paid_by_overseas_owners_2y_gbp_m"] / e.loc["egl_support", "levy_receipts_2y_gbp_m"]
    rows.append(  # half the windfall hedged, so receipts and support halve
        [
            "Levy as bill support, half the windfall hedged",
            pct(h["gdp_2y_pct"]),
            pct(h["consumption_2y_pct"]),
            pct(h["d1_consumption_2y_pct"]),
            pounds(h["bill_dual_fuel_2y_gbp"]),
            millions(h["levy_receipts_2y_gbp_m"]),
            millions(overseas * h["levy_receipts_2y_gbp_m"]),
            millions(h["levy_receipts_2y_gbp_m"]),
            signed(h["debt_5y_pct_gdp"], 3),
            pct(h["low_carbon_capacity_5y_pct"]),
        ]
    )
    header = [
        "Case",
        "GDP",
        "Consumption",
        "Poorest decile's consumption",
        "Household bill",
        "Levy, a year",
        "Of which overseas owners",
        "Bill support, a year",
        "Debt after 5 yrs, points of GDP",
        "Low-carbon capacity after 5 yrs",
    ]
    return table(header, rows)


MACRO_RUNS = {  # run -> label: each intervention's central run, and the levies' own effect and pay-as-you-go routes
    "levies_off_bills__lump_sum": "1 Levies: own effect",
    "levies_off_bills__vat": "1 Levies (VAT)",
    "levies_off_bills__income_tax": "1 Levies (basic rate)",
    "cheaper_finance__vat": "2 Cheaper finance",
    "network_on_time__vat": "3 Network on time",
    "storage__vat": "4 Storage",
}


def macro() -> str:
    """Wider economic effects: ten-year averages, except inflation, Bank Rate and gas imports (first five years) and
    public debt (2033-34). From outputs/cbp/years_central.csv."""
    y = pd.read_csv(OUT / "years_central.csv")
    first_five = [f"{a}-{str(a + 1)[-2:]}" for a in range(2029, 2034)]
    first_ten = [f"{a}-{str(a + 1)[-2:]}" for a in range(2029, 2039)]
    rows = []
    for run, label in MACRO_RUNS.items():
        r = y[y["scenario"] == run].set_index("fiscal_year")
        ten, five = r.loc[first_ten].mean(numeric_only=True), r.loc[first_five].mean(numeric_only=True)
        rows.append(
            [
                label,
                pct(ten["I"]),
                pct(ten["h"]),
                pct(ten["w"]),
                signed(five["pcdot4"], 3),
                signed(five["rg"], 3),
                pct(ten["q_1"]),
                pct(ten["X"]),
                bn(-five["gas_imports_for_power"] / 1000),  # the accounts count a fall as a gain
                signed(r.loc["2033-34", "debt_pct_gdp"], 2),
            ]
        )
    header = [
        "Run",
        "Investment, 10 yrs",
        "Hours worked, 10 yrs",
        "Real wage, 10 yrs",
        "CPI inflation, 5 yrs (pp)",
        "Bank Rate, 5 yrs (pp)",
        "Energy-intensive output, 10 yrs",
        "Exports, 10 yrs",
        "Change in gas imports for power, 5 yrs (a year)",
        "Public debt, 2033-34 (points of GDP)",
    ]
    return table(header, rows)


def finance_risks() -> str:
    """Cheaper finance's fiscal risks (review/finance_risks_cbp.py), VAT steadying debt."""
    f = pd.read_csv(REVIEW / "finance_risks_cbp.csv")
    rows = [
        [
            x.label,
            pct(x.gdp_5y_pct),
            pct(x.gdp_10y_pct),
            pct(x.gdp_2040_41_pct),
            pct(x.consumption_10y_pct),
            signed(x.debt_2033_34_pct_gdp, 2),
            signed(x.debt_2040_41_pct_gdp, 2),
            bn(x.psnb_2035_36_gbp_bn),
        ]
        for x in f.itertuples()
    ]
    header = [
        "Case",
        "GDP 5 yrs",
        "GDP 10 yrs",
        "GDP 2040-41",
        "Consumption 10 yrs",
        "Public debt 2033-34 (points of GDP)",
        "Public debt 2040-41",
        "Public borrowing 2035-36",
    ]
    return table(header, rows)


LEVY_DECILE_ROUTES = {  # run -> column: the levy reform's own effect, then each way of paying for it
    "levies_off_bills__lump_sum": "Own effect (lump-sum tax)",
    "levies_off_bills__vat": "VAT",
    "levies_off_bills__income_tax": "Basic rate",
    "levies_off_bills__higher_rate": "Higher rate",
    "levies_off_bills__borrow_then_tax": "Borrow, then basic rate",
    "levies_off_bills__borrow_then_cut": "Borrow, then spending cuts",
}


def levy_deciles_frame() -> pd.DataFrame:
    """Each decile's consumption (cq_1 to cq_10) and aggregate consumption (c) under each way of paying for the levy
    reform: % change from the baseline, average of 2029-30 to 2038-39. From outputs/cbp/years_central.csv."""
    y = pd.read_csv(OUT / "years_central.csv")
    first_ten = [f"{a}-{str(a + 1)[-2:]}" for a in range(2029, 2039)]
    y = y[y["fiscal_year"].isin(first_ten) & y["scenario"].isin(LEVY_DECILE_ROUTES)]
    columns = ["c"] + [f"cq_{j}" for j in range(1, 11)]
    return y.groupby("scenario")[columns].mean().loc[list(LEVY_DECILE_ROUTES)]


def levy_gdp_frame() -> pd.DataFrame:
    """GDP under each way of paying for the levy reform: ten-year average and 2040-41 (summary_central.csv)."""
    s = pd.read_csv(OUT / "summary_central.csv").set_index("run")
    return s.loc[list(LEVY_DECILE_ROUTES), ["gdp_10y_pct", "gdp_2040_41_pct"]]


def levy_deciles() -> str:
    """Taking the RO and FiT levies off bills: each income decile's consumption under each way of paying for it,
    then GDP."""
    m, g = levy_deciles_frame(), levy_gdp_frame()
    labels = {1: "1 (lowest incomes)", 10: "10 (highest incomes)"}
    rows = [[labels.get(j, str(j)), *(pct(m.loc[run, f"cq_{j}"]) for run in m.index)] for j in range(1, 11)]
    rows.append(["All households", *(pct(m.loc[run, "c"]) for run in m.index)])
    rows.append(["**GDP, 10 yrs**", *(pct(g.loc[run, "gdp_10y_pct"]) for run in m.index)])
    rows.append(["**GDP in 2040-41**", *(pct(g.loc[run, "gdp_2040_41_pct"]) for run in m.index)])
    return table(["Decile", *LEVY_DECILE_ROUTES.values()], rows)


def packages_frame() -> pd.DataFrame:
    return pd.read_csv(REVIEW / "packages_cbp.csv").set_index("run").loc[list(PACKAGES)]


PACKAGES = {  # run -> label
    "package_system_costs": "Cut what the system costs (2, 3 and 4)",
    "package_system_costs__loans_counted": "The same, loans counted as debt",
    "package_all": "All four (levies paid by VAT)",
    "package_all__loans_counted": "The same, loans counted as debt",
}


def packages() -> str:
    """The interventions together (review/packages_cbp.py)."""
    rows = [
        [
            PACKAGES[run],
            pct(x.gdp_10y_pct),
            pct(x.gdp_2040_41_pct),
            pct(x.consumption_10y_pct),
            pct(x.d1_consumption_10y_pct),
            pct(x.d10_consumption_10y_pct),
            pounds(x.bill_2029_30_gbp),
            pounds(x.bill_2040_41_gbp),
            pct(x.investment_10y_pct),
            bn(x.gas_imports_for_power_change_5y_gbp_m / 1000),
            signed(x.debt_2033_34_pct_gdp, 2),
        ]
        for run, x in packages_frame().iterrows()
    ]
    header = [
        "Package",
        "GDP 10 yrs",
        "GDP 2040-41",
        "Consumption 10 yrs",
        "Decile 1, 10 yrs",
        "Decile 10, 10 yrs",
        "Bill 2029-30",
        "Bill 2040-41",
        "Investment 10 yrs",
        "Change in gas imports for power, 5 yrs (a year)",
        "Public debt 2033-34 (points of GDP)",
    ]
    return table(header, rows)


def packages_short() -> str:
    """The packages for the README."""
    rows = [
        [
            PACKAGES[run],
            pct(x.gdp_10y_pct),
            pct(x.gdp_2040_41_pct),
            pct(x.consumption_10y_pct),
            pounds(x.bill_2029_30_gbp),
            pounds(x.bill_2040_41_gbp),
        ]
        for run, x in packages_frame().iterrows()
    ]
    header = ["Package", "GDP 10 yrs", "GDP 2040-41", "Consumption 10 yrs", "Bill 2029-30", "Bill 2040-41"]
    return table(header, rows)


def egl_premium() -> str:
    """A lasting risk premium on new low-carbon capacity (review/egl_bounds_cbp.py)."""
    b = pd.read_csv(REVIEW / "egl_bounds_cbp.csv").set_index("case")
    rows = [
        [
            f"{pp}pp higher return required on new low-carbon capacity",
            pct(b.loc[f"risk_premium_{pp}pp", "gdp_10y_pct"]),
            pct(b.loc[f"risk_premium_{pp}pp", "gdp_2040_41_pct"]),
            pct(b.loc[f"risk_premium_{pp}pp", "consumption_10y_pct"]),
            pct(b.loc[f"risk_premium_{pp}pp", "low_carbon_capacity_10y_pct"]),
        ]
        for pp in (0.1, 0.25)
    ]
    header = ["Case", "GDP 10 yrs", "GDP 2040-41", "Consumption 10 yrs", "Low-carbon capacity 10 yrs"]
    return table(header, rows)


def model_choices() -> str:
    """Each headline's ten-year GDP effect under the model choices it rests on."""
    m = pd.read_csv(REVIEW / "model_choices_cbp.csv")

    def cell(x: float) -> str:
        return "" if math.isnan(x) else pct(x)

    rows = [
        [
            x.label,
            pct(x.central),
            cell(x.gdp_bank_rule),
            cell(x.half_hours_response),
            cell(x.loans_counted_as_debt),
            cell(x.grid_catches_up_2032),
            cell(x.grid_never_catches_up),
        ]
        for x in m.itertuples()
    ]
    header = [
        "GDP, 10 yrs",
        "Central",
        "Bank rule on GDP",
        "Half the hours response",
        "Markets count the public loans as debt",
        "Grid catches up in 2032",
        "Grid never catches up",
    ]
    return table(header, rows)


TABLES: dict[Path, dict[str, Callable[[], str]]] = {
    README: {
        "cbp-results": readme_results,
        "cbp-ranges": ranges,
        "cbp-packages": packages_short,
        "cbp-model-choices": model_choices,
        "cbp-levy-deciles": levy_deciles,
    },
    INTERVENTIONS: {
        "cbp-premium": premium,
        "cbp-results-full": results,
        "cbp-ranges": ranges,
        "cbp-bills": bills,
        "cbp-who-pays": who_pays,
        "cbp-resilience": resilience,
        "cbp-financing-gdp": financing_gdp,
        "cbp-financing-consumption": financing_consumption,
        "cbp-financing-per-pound": financing_per_pound,
        "cbp-egl": egl,
        "cbp-macro": macro,
        "cbp-finance-risks": finance_risks,
        "cbp-packages": packages,
        "cbp-model-choices": model_choices,
        "cbp-egl-premium": egl_premium,
    },
    EVIDENCE: {
        "cbp-per-unit": per_unit,
        "cbp-higher-rate-fit": fit,
        "cbp-higher-rate-deciles": higher_rate_deciles,
        "cbp-higher-rate-probe": probe,
    },
}


def main() -> None:
    for path, tables in TABLES.items():
        text = path.read_text()
        new = render(text, tables)
        path.write_text(new)
        print(f"{path.relative_to(ROOT)}: tables rewritten ({'changed' if new != text else 'unchanged'}).")


if __name__ == "__main__":
    main()
