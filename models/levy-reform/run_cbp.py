"""The CBP model's four interventions with their funding, reported as GDP, consumption, bills, deciles and losers.

The sizes of the new interventions are in ``cbp_sizes.csv``, each signed off or agreed (its status column says
when), so outputs are ``*_central.csv``; any row neither signed off nor agreed makes them ``*_provisional.csv``.

Interventions (``docs/interventions.md`` says what each does, whether it is feasible and who loses):

1. ``levies_off_bills``: the RO and FiT levies paid from taxation instead of electricity bills.
2. ``cheaper_finance``: public lending to new clean power and transmission at gilts plus 0.5pp.
3. ``network_on_time``: new generation connected and the transmission network built on time, avoiding a
   one-year slip that would otherwise last until the grid catches up (``ncatch``, the mid-2030s).
4. ``storage``: storage delivers clean power that would be curtailed; paid for on bills.

The model keeps switches that are not run: paying network charges from taxation (``dgrid``; dropped on
2 December 2026 because the transmission residual is a fixed charge, not a unit price) and connecting data
centres and factories sooner (``wcon``).

Funding. Intervention 1 costs the Exchequer directly and runs under five routes: VAT, the basic rate and
the higher rate of income tax paying as they go, and borrowing for five years before income tax or spending cuts
repay it (``funding.SCENARIOS``, plus ``HIGHER_RATE`` and ``LUMP_SUM`` here). Cheaper
finance has no static cost; VAT or income tax steadies debt. Interventions 3 and 4 have VAT steadying debt.

Reporting, by fiscal year 2029-30 to 2040-41 (``years_<status>.csv``) and summarised
(``summary_<status>.csv``):
- GDP, consumption and each decile's consumption (% from the baseline);
- the typical household's dual-fuel bill: the price effect at typical use plus its fixed network charges
  for the network built sooner, £ a year at 2025-26 bill levels (DESNZ: electricity £1,077 for 3,400 kWh; gas
  £822 for 11,200 kWh, the 2025-26 dual-fuel £1,899 less electricity);
- who pays, £m a year (positive = gains): public borrowing, the funding measure, all bill payers,
  generators' constraint and curtailment income, network owners, the overseas owners' share of those two,
  storage costs paid abroad, investors (cheaper finance) and gas imports for power.

Per-unit runs (``per_unit_<status>.csv``): each channel alone, one unit, permanent from 2029-30, with VAT
steadying debt, under the gap rule and under the rule on GDP.

Gilt premium (``premium_sensitivity_<status>.csv``): the levy reform's borrowing routes with the premium at
its upper bound, 4bp a year per point of debt to GDP (central 3).

Resilience (``resilience_<status>.csv``): a 10% rise in world gas prices, with gas setting the
wholesale price as in the plan and with storage and flexibility, by hours and price-weighted.

Each run uses the Bank's rule on the gap from potential (the central rule).

    python -I models/levy-reform/run_cbp.py
"""

from __future__ import annotations

import functools
import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from climate_dsge.foresight import perfect_foresight  # noqa: E402
from climate_dsge.irf import model_irfs  # noqa: E402
from climate_dsge.modfile import read_mod  # noqa: E402
from climate_dsge.solver import build_system, solve  # noqa: E402


def _sibling(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


levy = _sibling("funding")
fin = _sibling("finance")

MOD = HERE / "uk_energy_dsge.mod"
SIZES = HERE / "cbp_sizes.csv"
OUT = HERE / "outputs" / "cbp"
GAP = 1
BILLS = {"electricity": 1077.0, "gas": 1899.0 - 1077.0}  # DESNZ, 2025-26, £ a year
EXTRA = ["pehp", "pghp", "xhr", "spill", "qg", "klc", "dcur", "npl_1"]  # q_1 is already in funding.REPORT
REPORT = levy.REPORT + EXTRA
levy.REPORT = REPORT  # fiscal_years scales every reporting variable that is not a level or a rate to percent
SHOCK_COLUMNS = ["dcon", "dnet", "dstor"]
OFF = {"sinc": 0, "svat": 0, "sgas": 0, "sgov": 0, "sls": 0, "sct": 0, "thetac": 0, "shr": 0}
COLUMNS = {"onh": 1, "onb": 1, "oncm": 0}
HIGHER_RATE = levy.Scenario(  # The higher rate of income tax pays as it goes (calibrate_cbp_households.py)
    "higher_rate", "Higher-rate income tax pays as it goes", {"shr": 1, "fstat": 1, "phif": levy.PHI_GRADUAL}
)
LUMP_SUM = levy.Scenario(  # The benchmark: no tax distortion, savers smooth the hit (the policy's own effect)
    "lump_sum", "A lump-sum tax on savers pays as it goes (benchmark)", {"sls": 1, "fstat": 1, "phif": levy.PHI_GRADUAL}
)
ROUTES = {
    **{s.name: s for s in levy.SCENARIOS if s.name in ("vat", "income_tax", "borrow_then_tax", "borrow_then_cut")},
    "higher_rate": HIGHER_RATE,
    "lump_sum": LUMP_SUM,
}
EXCHEQUER_ROUTES = ("lump_sum", "vat", "income_tax", "higher_rate", "borrow_then_tax", "borrow_then_cut")
YEARS = levy.FIRST_TEN + [f"{y}-{str(y + 1)[-2:]}" for y in range(levy.FIRST_YEAR + 10, levy.FIRST_YEAR + 12)]


@dataclass(frozen=True)
class Intervention:
    name: str
    label: str
    shocks: dict[str, tuple[float, int | None]] = field(default_factory=dict)  # shock -> (size, quarters or None)
    overrides: dict[str, float] = field(default_factory=dict)
    routes: tuple[str, ...] = ("vat",)


def sizes(path: Path = SIZES) -> tuple[dict[str, float], str]:
    """The sizes, and their status ("provisional" until every row is signed off or agreed)."""
    table = pd.read_csv(path)
    status = "central" if table["status"].str.match(r"(signed off|agreed)").all() else "provisional"
    return table.set_index("name")["value"].to_dict(), status


def catch_up_quarters(year: float | None) -> int | None:
    """Quarters the slip the network on time avoids would last: from 2029-30 until the grid catches up in April of
    ``year`` (None: it never catches up)."""
    return None if year is None else int(round((year - levy.FIRST_YEAR) * 4))


def interventions(s: dict[str, float]) -> list[Intervention]:
    """Interventions 3 and 4 at their sizes (the levy reform and cheaper finance run through their own runners)."""
    held = catch_up_quarters(s["ncatch"])  # without it the grid stays a year behind until it catches up
    return [
        Intervention(
            "network_on_time",
            "New generation connected and the transmission network built on time",
            {"fcon": (s["fcon"], held), "dcon": (s["dcon"], held), "rdel": (s["rdel"], held), "dnet": (s["dnet"], 20)},
            {"nfix": s["nfix"], "wnfix": s["wnfix"]},  # Mostly fixed charges; households' share NESO's
        ),
        Intervention(
            "storage",
            "Storage delivers clean power that would be curtailed, paid for on bills",
            {"fstor": (s["fstor"], None), "dstor": (s["dstor"], None)},
            {"fstorf": s["fstorf"]},
        ),
    ]


STABILITY: dict[str, tuple[int, int]] = {}  # run -> (stable roots, variables)


def simulate(item: Intervention, route: str, gap: int = GAP) -> tuple[pd.DataFrame, dict[str, float]]:
    """Quarterly paths for one intervention and funding route (borrowing routes switch rules after five years)."""
    scenario = ROUTES[route]
    overrides = {**OFF, **COLUMNS, **scenario.switches, **item.overrides}
    after_mod = read_mod(MOD, overrides=overrides, defines={"gaprule": gap})
    after = build_system(after_mod)
    final = solve(after)
    STABILITY[f"{item.name}__{route}"] = (final.info.n_stable, final.info.n_variables)
    before = after
    if scenario.phi_before is not None:
        before = build_system(
            read_mod(MOD, overrides={**overrides, "phif": scenario.phi_before}, defines={"gaprule": gap})
        )
    shocks = np.zeros((levy.QUARTERS, len(after.shocks)))
    for name, (size, quarters) in item.shocks.items():
        shocks[: quarters or levy.QUARTERS, after.shocks.index(name)] = size
    path = perfect_foresight(before, after, scenario.switch_quarter, shocks, levy.QUARTERS, final)
    frame = pd.DataFrame({v: path.series(v) for v in REPORT})
    for name in SHOCK_COLUMNS:
        frame[name] = shocks[:, after.shocks.index(name)]
    frame.insert(0, "quarter", np.arange(1, levy.QUARTERS + 1))
    frame.insert(0, "scenario", f"{item.name}__{route}")
    return frame, after_mod.parameters


def levy_reform(route: str) -> tuple[pd.DataFrame, dict[str, float]]:
    """The RO and FiT levies off every bill from April 2029, as funding.py runs them, on the CBP model."""
    levy.MOD = MOD
    levy.read_mod = functools.partial(read_mod, defines={"gaprule": GAP})
    frame, params = levy.run_scenario(ROUTES[route], pd.read_csv(levy.LEVY_PATH)["dlev"].to_numpy())
    frame["scenario"] = f"levies_off_bills__{route}"
    for name in SHOCK_COLUMNS:
        frame[name] = 0.0
    return frame, params


def cheaper_finance(route: str) -> tuple[pd.DataFrame, dict[str, float]]:
    """The central cheaper-finance run, as finance.py runs it, on the CBP model, ``route`` steadying debt."""
    fin.MOD = MOD
    fin.read_mod = functools.partial(read_mod, defines={"gaprule": GAP})
    fin.FIN_REPORT = [*REPORT, *fin.ELECTRICITY]
    fin.CLOSURE = {
        **fin.CLOSURE,
        "sinc": 0,
        "svat": 0,
        **{k: v for k, v in ROUTES[route].switches.items() if k[0] == "s"},
    }
    inputs = levy.named(fin.INPUTS)
    central = next(s for s in fin.scenarios(inputs) if s.name == "central")
    path = pd.read_csv(fin.FINANCE_PATH)
    frame = fin.run_finance(central, path, inputs)
    if route == "vat":
        LOAN_BOOK.append(loan_book(path, central, inputs))
        write_finance_shocks(frame)
    frame["scenario"] = f"cheaper_finance__{route}"
    for name in SHOCK_COLUMNS:
        frame[name] = 0.0
    return frame[["scenario", "quarter", *REPORT, *SHOCK_COLUMNS, "transfer"]], fin.PARAMS["central"]


LOAN_BOOK: list[pd.DataFrame] = []  # filled by the VAT run of cheaper finance
FINANCE_SHOCKS_MOD = HERE / "finance_path_shocks.mod"


def write_finance_shocks(frame: pd.DataFrame) -> None:
    """The central cheaper-finance shocks for Dynare's perfect-foresight check (``run_dynare.m``, -Dpf=2)."""
    blocks = [f"{4 * k + 1}:{4 * k + 4}" for k in range(levy.QUARTERS // 4)]
    lines = [
        "// Generated by models/levy-reform/run_cbp.py. Do not edit by hand: the central cheaper-finance path",
        "// (one value a fiscal year), for Dynare's perfect-foresight check (run_dynare.m, -Dpf=2).",
    ]
    for name in ("dfin", "an", "gmarg", "rlc"):
        values = frame[name].to_numpy()[::4]
        lines += [
            f"var {name};",
            f"periods {' '.join(blocks)};",
            f"values {' '.join(f'{v + 0.0:.10g}' for v in values)};",
        ]
    FINANCE_SHOCKS_MOD.write_text("\n".join(lines) + "\n")


def loan_book(path: pd.DataFrame, scenario: object, inputs: dict[str, float]) -> pd.DataFrame:
    """The public lender's loan book at each fiscal year's end, £bn: the planned programme's loans plus those for the
    extra clean capacity cheaper finance brings forward (from the run just made), in 2025 prices and in cash."""
    flows = fin.annual_flows(path, scenario, inputs, fin.EXTRA[scenario.name])
    years = flows["year"].to_numpy()
    real = flows["book_bn"].to_numpy()
    return pd.DataFrame(
        {
            "fiscal_year": [f"{y}-{str(y + 1)[-2:]}" for y in years],
            "loan_book_bn_2025_prices": real,
            "loan_book_bn_cash": real * fin.price_index(years),
        }
    )


def who_pays(frame: pd.DataFrame, params: dict[str, float]) -> pd.DataFrame:
    """£m a year by fiscal year: who gains (+) and who pays (-), from the model's accounts."""
    p = params
    q = p["qebarx"]
    framed = levy.with_years(frame)
    lines = pd.DataFrame(
        {
            "scenario": framed["scenario"],
            "fiscal_year": framed["fiscal_year"],
            "public_borrowing": -framed["psnb"],
            "funding_measure": -(
                p["it1"] * framed["xinc"]
                + p["ihr1"] * framed["xhr"]
                + p["vbase"] * framed["vat"]
                - p["gshare"] * framed["gov"]
                + p["sls"] * framed["xfin"]  # The lump-sum benchmark's tax
            ),
            "bill_payers": -q * (framed["pe"] + p["nfix"] * framed["dnet"]),  # Unit prices and fixed charges
            "generators_constraint_income": q * (framed["dcur"] + framed["dcon"]),
            "network_owners_paid_sooner": q * framed["dnet"],
            "overseas_owners": q * (p["fown"] * (framed["dcur"] + framed["dcon"]) + p["fownn"] * framed["dnet"]),
            "storage_costs_paid_abroad": -p["fstorf"] * q * framed["dstor"],
            "investors_cheaper_finance": -framed["transfer"] if "transfer" in framed else 0.0,
            "gas_imports_for_power": -p["Igebar"] * framed["qg"],
        }
    )
    yearly = lines.groupby(["scenario", "fiscal_year"], sort=False).mean().reset_index()
    scale = yearly["fiscal_year"].map(levy.nominal_gdp) * 1000 / p["ybar"]  # model units a quarter -> £m a year
    money = [c for c in yearly.columns if c not in ("scenario", "fiscal_year")]
    yearly[money] = yearly[money].mul(scale, axis=0)
    return yearly


def yearly(frame: pd.DataFrame, params: dict[str, float]) -> pd.DataFrame:
    """Fiscal-year averages in percent, bills in £ a year, and who pays in £m a year."""
    years = levy.fiscal_years(frame.drop(columns=[*SHOCK_COLUMNS, "transfer"], errors="ignore"), params)
    # The typical household's fixed network charges: households pay wnfix of them (the domestic band's share,
    # NESO), so a typical household pays wnfix / wqh times its bill's share of all sales
    dnet = levy.with_years(frame).groupby(["scenario", "fiscal_year"], sort=False)["dnet"].mean().to_numpy()
    years["bill_fixed_network_gbp"] = BILLS["electricity"] * params["nfix"] * params["wnfix"] / params["wqh"] * dnet
    years["bill_electricity_gbp"] = BILLS["electricity"] * years["pehp"] / 100 + years["bill_fixed_network_gbp"]
    years["bill_gas_gbp"] = BILLS["gas"] * years["pghp"] / 100
    years["bill_dual_fuel_gbp"] = years["bill_electricity_gbp"] + years["bill_gas_gbp"]
    years = years.merge(who_pays(frame, params), on=["scenario", "fiscal_year"])
    return years[years["fiscal_year"].isin(YEARS)]


PAYERS = [
    "public_borrowing",
    "funding_measure",
    "bill_payers",
    "generators_constraint_income",
    "network_owners_paid_sooner",
    "overseas_owners",
    "storage_costs_paid_abroad",
    "investors_cheaper_finance",
    "gas_imports_for_power",
]


DISCOUNT = 0.030  # HM Treasury Green Book: 3.0% for the first 30 years since the Discount Rate Review 2026 (was 3.5%)
_C_SHARE: list[float] = []


def consumption_share() -> float:
    """Household consumption as a share of GDP in the model's steady state."""
    if not _C_SHARE:
        p = read_mod(MOD).parameters
        _C_SHARE.append(p["cbar"] / p["ybar"])
    return _C_SHARE[0]


def money(y: pd.DataFrame) -> dict[str, float]:
    """Present values (£bn, 2025-26 prices, discounted to 2025-26 at DISCOUNT) over 2029-30 to 2040-41, and GDP per £1
    of Exchequer cost over ten years (pence; only where the Exchequer pays more than £0.5bn a year)."""
    window = y.loc[YEARS]
    real = levy.real_gdp_bn(pd.Series(window.index))
    start = pd.Series(window.index).str[:4].astype(int).to_numpy()
    discount = (1 + DISCOUNT) ** -(start - 2025)
    ten = y.loc[levy.FIRST_TEN]
    nominal = ten.index.map(levy.nominal_gdp).to_numpy()
    cost = -ten["funding_measure"].to_numpy() / 1000
    pence = 100 * (ten["ye"].to_numpy() / 100 * nominal).sum() / cost.sum() if cost.mean() > 0.5 else float("nan")
    return {
        "gdp_pv_gbp_bn": float((window["ye"].to_numpy() / 100 * real * discount).sum()),
        "consumption_pv_gbp_bn": float((window["c"].to_numpy() / 100 * real * consumption_share() * discount).sum()),
        "gdp_per_pound_10y_pence": float(pence),
    }


def summary(years: pd.DataFrame) -> pd.DataFrame:
    """One row per run: GDP and consumption over five and ten years and in 2040-41, present values, bills in three
    years, deciles, payers."""
    rows = []
    for name, y in years.groupby("scenario", sort=False):
        y = y.set_index("fiscal_year")
        five = y.loc[levy.FIRST_FIVE].mean(numeric_only=True)
        ten = y.loc[levy.FIRST_TEN].mean(numeric_only=True)
        row = {
            "run": name,
            "gdp_5y_pct": five["ye"],
            "gdp_10y_pct": ten["ye"],
            "consumption_5y_pct": five["c"],
            "consumption_10y_pct": ten["c"],
            "d1_consumption_5y_pct": five["cq_1"],
            "d10_consumption_5y_pct": five["cq_10"],
            "bill_2029_30_gbp": y.loc[levy.FIRST_FIVE[0], "bill_dual_fuel_gbp"],
            "bill_2033_34_gbp": y.loc[levy.FIRST_FIVE[-1], "bill_dual_fuel_gbp"],
            "bill_2040_41_gbp": y.loc["2040-41", "bill_dual_fuel_gbp"],
            "vat_5y_pp": five["vat"],
            "basic_rate_5y_p": five["xinc"],
            "higher_rate_5y_p": five["xhr"],
            "debt_2033_34_pct_gdp": y.loc[levy.FIRST_FIVE[-1], "debt_pct_gdp"],
            "gdp_2040_41_pct": y.loc["2040-41", "ye"],
            "consumption_2040_41_pct": y.loc["2040-41", "c"],
            "d1_consumption_10y_pct": ten["cq_1"],
            "d10_consumption_10y_pct": ten["cq_10"],
            "eii_output_10y_pct": ten["q_1"],
        }
        row |= money(y)
        if "borrow" in name:  # the tax comes after the borrowing, so tax raised understates the Exchequer cost
            row["gdp_per_pound_10y_pence"] = float("nan")
        row |= {f"{k}_5y_gbp_m": five[k] for k in PAYERS}
        rows.append(row)
    return pd.DataFrame(rows)


def resilience(s: dict[str, float]) -> pd.DataFrame:
    """A 10% rise in world gas prices: average effects over two years, with and without storage and flexibility."""
    cases = {
        "plan, hours (gas sets the price 50%)": {"omegag": 0.5, "dg": 0.5},
        "storage, hours (30%)": {"omegag": 0.3, "dg": s["dg_storage"]},
        "plan, price-weighted (68%)": {"omegag": 0.68, "dg": 0.5},
        "storage, price-weighted (48%)": {"omegag": 0.48, "dg": s["dg_storage"]},
    }
    rows = []
    for label, overrides in cases.items():
        mod = read_mod(
            MOD, overrides={**OFF, **COLUMNS, **ROUTES["vat"].switches, **overrides}, defines={"gaprule": GAP}
        )
        irf = model_irfs(mod, solve(build_system(mod)))
        g = irf[(irf["shock"] == "eps_pgw") & (irf["quarter"] <= 8)].pivot_table(
            index="quarter", columns="variable", values="value"
        )
        rows.append(
            {
                "case": label,
                "gdp_2y_pct": 100 * g["ye"].mean(),
                "consumption_2y_pct": 100 * g["c"].mean(),
                "household_electricity_price_2y_pct": 100 * g["peh"].mean(),
                "bill_dual_fuel_2y_gbp": BILLS["electricity"] * g["peh"].mean() + BILLS["gas"] * g["pgh"].mean(),
            }
        )
    return pd.DataFrame(rows)


EGL_CASES = {  # Name -> (label, switches)
    "no_support": ("No support", {"segl": 0, "ssup": 0}),
    "egl_support": ("Levy recycled as bill support", {"segl": 1, "ssup": 1}),
    "borrowed_support": ("Same support, paid by borrowing", {"segl": 0, "ssup": 0}),
    "egl_only": ("Levy, no support (borrowing falls)", {"segl": 1, "ssup": 0}),
    "egl_support_new_in_scope": (
        "Levy recycled as bill support, new stations in scope",
        {"segl": 1, "ssup": 1, "eglnew": 1},
    ),
}
EGL_SHOCK = 0.1  # a 10% rise in world gas prices in the first quarter, fading at 0.9 a quarter (as resilience)
EGL_YEAR = levy.FIRST_FIVE[0]  # £ figures at 2029-30's GDP


def egl_support() -> pd.DataFrame:
    """Shock-time support paid for by the Electricity Generator Levy, in a 10% rise in world gas prices (as
    resilience): no support; the levy's receipts returned as an equal discount on households' gas and electricity
    prices; the same support paid by borrowing (VAT steadies debt gradually, as in every case); the levy with no
    support; and the support with new stations in scope of the levy (exempt in law: a sensitivity). Two-year
    averages; money in £m a year at 2029-30's GDP. The levy is linear, so it is valid only while the wholesale price
    stays above its starting point (``pw_min_pct``, checked)."""
    base = {**OFF, **COLUMNS, **ROUTES["vat"].switches, "omegag": 0.5, "dg": 0.5}
    names = ["ye", "c", "pehp", "pghp", "cq_1", "cq_10", "klc", "pw", "eglrev", "epgcost", "dsup", "bg", "rente"]
    support = np.zeros(levy.QUARTERS)
    rows = []
    for name in ("egl_support", "no_support", "borrowed_support", "egl_only", "egl_support_new_in_scope"):
        label, switches = EGL_CASES[name]
        mod = read_mod(MOD, overrides={**base, **switches}, defines={"gaprule": GAP})
        system = build_system(mod)
        final = solve(system)
        shocks = np.zeros((levy.QUARTERS, len(system.shocks)))
        shocks[0, system.shocks.index("eps_pgw")] = EGL_SHOCK
        if name == "borrowed_support":
            shocks[:, system.shocks.index("eps_sup")] = support
        path = perfect_foresight(system, system, ROUTES["vat"].switch_quarter, shocks, levy.QUARTERS, final)
        x = {v: np.asarray(path.series(v)) for v in names}
        if name == "egl_support":
            support = x["dsup"]
        p = mod.parameters
        money = levy.nominal_gdp(EGL_YEAR) * 1000 / p["ybar"]  # model units a quarter -> £m a year
        two = slice(0, 8)
        rows.append(
            {
                "case": name,
                "label": label,
                "gdp_2y_pct": 100 * x["ye"][two].mean(),
                "consumption_2y_pct": 100 * x["c"][two].mean(),
                "d1_consumption_2y_pct": 100 * x["cq_1"][two].mean(),
                "d10_consumption_2y_pct": 100 * x["cq_10"][two].mean(),
                "bill_dual_fuel_2y_gbp": BILLS["electricity"] * x["pehp"][two].mean()
                + BILLS["gas"] * x["pghp"][two].mean(),
                "levy_receipts_2y_gbp_m": money * x["eglrev"][two].mean(),
                "paid_by_overseas_owners_2y_gbp_m": money * p["fown"] * x["eglrev"][two].mean(),
                "bill_support_2y_gbp_m": money * x["epgcost"][two].mean(),
                "debt_2y_pct_gdp": 100 * x["bg"][7] / (4 * p["ybar"]),
                "debt_5y_pct_gdp": 100 * x["bg"][19] / (4 * p["ybar"]),
                "low_carbon_capacity_2y_pct": 100 * x["klc"][two].mean(),
                "low_carbon_capacity_5y_pct": 100 * x["klc"][19],
                "generators_excess_returns_2y_gbp_m": money * p["ybar"] * x["rente"][two].mean(),
                "pw_min_pct": 100 * x["pw"][:40].min(),
                "stable_roots": final.info.n_stable,
                "variables": final.info.n_variables,
            }
        )
    return pd.DataFrame(rows)


PREMIUM_HIGH = 4.0  # bp a year per point of debt to GDP: the upper bound (central 3)


def premium_sensitivity(s: dict[str, float]) -> pd.DataFrame:
    """The levy reform's borrowing routes with the gilt premium at its upper bound."""
    levy_path = pd.read_csv(levy.LEVY_PATH)["dlev"].to_numpy()
    levy.MOD = MOD
    levy.read_mod = functools.partial(read_mod, defines={"gaprule": GAP})
    runs = []
    for route in ("borrow_then_tax", "borrow_then_cut"):
        frame, params = levy.run_scenario(ROUTES[route], levy_path, {"psib": PREMIUM_HIGH}, " (premium 4bp)")
        frame["scenario"] = f"levies_off_bills__{route}__premium_4bp"
        for name in SHOCK_COLUMNS:
            frame[name] = 0.0
        runs.append((frame, params))
    years = pd.concat([yearly(f, p) for f, p in runs], ignore_index=True)
    return summary(years)


UNITS = {  # channel -> (one unit, label): signs so that each is the policy direction
    "rdel": (0.01, "Cost of delay on new clean capacity: rental rate 1% lower"),
    "fcon": (0.01, "Clean output no longer constrained off: 1% of electricity output"),
    "dcon": (-0.01, "Other constraint costs off bills: 1% of retail prices"),
    "dnet": (0.01, "Network built sooner, paid on bills (98% through fixed charges): 1% of retail prices"),
    "wcon": (-0.01, "Firms waiting to connect: cost of capital 1% lower (groups 1 and 2)"),
    "fstor": (0.01, "Storage: 1% of electricity output delivered instead of curtailed"),
    "dstor": (0.01, "Storage paid for on bills: 1% of retail prices (60% abroad)"),
}


def per_unit() -> pd.DataFrame:
    """Each channel alone, one unit, permanent from 2029-30, VAT steadying debt, under both Bank rules."""
    rows = []
    for gap in (1, 0):
        for name, (size, label) in UNITS.items():
            frame, params = simulate(Intervention(name, label, {name: (size, None)}), "vat", gap)
            row = summary(yearly(frame, params)).iloc[0]
            rows.append(
                {
                    "channel": name,
                    "label": label,
                    "rule": "gap" if gap else "gdp",
                    "gdp_5y_pct": row["gdp_5y_pct"],
                    "gdp_10y_pct": row["gdp_10y_pct"],
                    "consumption_5y_pct": row["consumption_5y_pct"],
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    s, status = sizes()
    runs = [levy_reform(r) for r in EXCHEQUER_ROUTES] + [cheaper_finance(r) for r in ("vat", "income_tax")]
    for item in interventions(s):
        runs += [simulate(item, r) for r in item.routes]
    years = pd.concat([yearly(f, p) for f, p in runs], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    years.to_csv(OUT / f"years_{status}.csv", index=False, float_format="%.6g")
    table = summary(years)
    table.to_csv(OUT / f"summary_{status}.csv", index=False, float_format="%.6f")  # 6 dp so tables round once
    bills = years[years["scenario"].str.endswith("__vat")].pivot_table(
        index="fiscal_year", columns="scenario", values="bill_dual_fuel_gbp", sort=False
    )
    bills.round(0).to_csv(OUT / f"bills_by_year_{status}.csv")
    premium_sensitivity(s).to_csv(OUT / f"premium_sensitivity_{status}.csv", index=False, float_format="%.6f")
    res = resilience(s)
    res.to_csv(OUT / f"resilience_{status}.csv", index=False, float_format="%.4f")
    per_unit().to_csv(OUT / f"per_unit_{status}.csv", index=False, float_format="%.5f")
    egl = egl_support()
    egl.to_csv(OUT / f"egl_support_{status}.csv", index=False, float_format="%.5f")
    LOAN_BOOK[0].to_csv(OUT / f"loan_book_{status}.csv", index=False, float_format="%.4f")
    write_header(table, status)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(table.round(3).to_string(index=False))
        print(res.round(3).to_string(index=False))
        print(egl.drop(columns="label").round(3).to_string(index=False))


HEADLINE_RUNS = {  # results.json scenario -> run in summary_<status>.csv
    "central": "network_on_time__vat",
    "levies_off_bills_vat": "levies_off_bills__vat",
    "levies_off_bills_own_effect": "levies_off_bills__lump_sum",
    "cheaper_finance": "cheaper_finance__vat",
    "storage": "storage__vat",
}


def write_header(table: pd.DataFrame, status: str) -> None:
    """outputs/results.json: the standard header (``cli.py status`` and ``validate`` read it)."""
    results = _lib_results()
    gdp = table.set_index("run")["gdp_10y_pct"]
    sizes_table = pd.read_csv(SIZES)
    stability = {
        name: {"check": f"Blanchard-Kahn holds in run {name}", "status": "pass" if s == v else "fail", "critical": True}
        for name, (s, v) in {
            **levy.STABILITY,
            **{f"cheaper_finance {k}": x for k, x in fin.STABILITY.items()},
            **STABILITY,
        }.items()
    }
    results.write_results(
        {
            "mechanism": "levy-reform",
            "label": "UK energy DSGE: four energy-market interventions, by how they are paid for",
            "headline": {
                "value": round(float(gdp["network_on_time__vat"]), 4),
                "units": "% change in GDP, average of 2029-30 to 2038-39",
                "label": "The network on time (a year's slip avoided until 2035), VAT steadying debt",
            },
            "scenarios": {k: {"value": round(float(gdp[v]), 4), "run": v} for k, v in HEADLINE_RUNS.items()},
            "key_parameters": [
                {
                    "name": r["name"],
                    "label": r["basis"].split(":")[0],
                    "value": float(r["value"]),
                    "units": r["unit"],
                    "is_assumption": True,
                    "signed_off": True,
                }
                for _, r in sizes_table.iterrows()
            ],
            "status": "draft",
            "methodology": "methodology.md",
            "sense_checks": list(stability.values()),
            "outputs_status": status,
        },
        HERE / "outputs",
    )


def _lib_results() -> ModuleType:
    spec = importlib.util.spec_from_file_location("results", ROOT / "models" / "_lib" / "results.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    main()
