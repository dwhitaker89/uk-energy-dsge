"""Cheaper finance for new clean power and transmission (intervention 2): the paths, the loan book and the runs.

From 2029-30 the state finances new generation and transmission investment through public lending at gilts plus
0.5pp, which cuts the cost of capital by the saving on debt times gearing: 0.385pp for generation and 0.30pp for
transmission (``calibrate_finance.py`` builds the bill savings, the lending book and the capacity wedge). Each run
is a perfect-foresight path of uk_energy_dsge.mod, driven by:

    dfin  = -(1 - theta) s                  the transfer part of the bill saving on the planned programme: bills
                                            fall by more than costs, so the investors who would have financed
                                            the assets earn less (a share fownf of them abroad)
    an    = theta s / (1 - sgen - slev)     the real part: productivity of networks and supply, so that costs
                                            and bills fall by theta s at first round
    rlc   = the capacity wedge              the cut in the required return on new low-carbon capacity, so
                                            cheaper finance also brings forward capacity beyond the plan
    gmarg = (margin - expected losses) L    the public lender's net income on its loan book L, which includes
                                            loans for that extra capacity
    floss = write-offs beyond expected losses (the stress run only)

where s is the saving as a share of retail electricity revenue. Central: theta = 0.5, fownf = 0.5, and the public
lender finances the extra capacity on the same terms. The extra capacity's loans depend on the capacity path,
which depends a little on the lender's margin, so each run iterates until the extra loan book stops changing.
The premium on government borrowing counts government debt only; the loan book counts in the bound where markets
treat it as debt (``lbk = 1``).

``scenarios`` lists the runs: central; the real share at 0 and 1; the foreign share at 0 and 0.8; cuts of 0.25pp
and 1pp; the taxpayer-risk bound (the spread is pay for risk: none of the saving is real, and the public lender's
expected losses are priced at the market spread); the loan book counted as debt; the capacity elasticity at 0.5
and 2; the merit-order effect at 0 and 1.2; the share of extra clean output that displaces gas at 0.25 and 1;
learning by doing off, low and high; curtailment borne by generators; without the capacity response; a stress run
in which 10% of the book is written off in 2035-36, a surprise when it happens; and consumer-backed risk sharing.
``run_cbp.py`` runs the central case under each funding route; ``review/sensitivity_cbp.py`` and
``review/finance_risks_cbp.py`` run the rest. ``outputs/finance/finance_path.csv`` (from ``calibrate_finance.py``)
holds the path; ``run_cbp.py`` writes the central path for Dynare (``finance_path_shocks.mod``) and the loan book.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]


def _sibling(name: str) -> ModuleType:
    """A script in this folder, loaded under a name unique to the folder."""
    key = f"{name}__{HERE.name.replace('-', '_')}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, HERE / f"{name}.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module  # dataclasses look the module up by name
        spec.loader.exec_module(module)
    return sys.modules[key]


levy = _sibling("funding")  # shared: the model file, reporting list and fiscal helpers

from climate_dsge.foresight import Path as Simulation  # noqa: E402
from climate_dsge.foresight import perfect_foresight  # noqa: E402
from climate_dsge.modfile import read_mod  # noqa: E402
from climate_dsge.solver import LinearSystem, Solution, build_system, solve  # noqa: E402

MOD = levy.MOD
OUT = HERE / "outputs" / "finance"
FINANCE_PATH = OUT / "finance_path.csv"
INPUTS = ROOT / "data" / "raw" / "clean-finance-2026" / "finance_inputs.csv"
SUPPLY_INPUTS = ROOT / "data" / "raw" / "clean-supply-2026" / "supply_inputs.csv"
NQ, QUARTERS, FIRST_YEAR = levy.NQ, levy.QUARTERS, levy.FIRST_YEAR
FINANCE_SHOCKS = ("dfin", "an", "gmarg", "floss", "rlc")
ELECTRICITY = (  # % changes (dcur in percentage points of the retail price)
    "klc",  # low-carbon capacity committed
    "qlc",  # low-carbon output: capacity committed three years earlier
    "qg",  # gas generation
    "pw",  # wholesale price
    "plc",  # low-carbon generators' price
    "spill",  # curtailed clean output, % of total output
    "dcur",  # curtailment payments on bills, share of the retail price
    "lcost",  # learning: cost of new clean capacity, % lower
    "lfleet",  # learning: average cost of the clean fleet, % lower
    "anl",  # learning: the fleet's saving as productivity in electricity supply
)
FIN_REPORT = [*levy.REPORT, *ELECTRICITY]
ITERATIONS = 8  # passes to settle the extra capacity's loan book
TOLERANCE = 1e-10  # £bn
CLOSURE = {
    "sinc": 1, "svat": 0, "sgas": 0, "sgov": 0, "sls": 0, "sct": 0, "thetac": 0,
    "fstat": 1, "phif": levy.PHI_GRADUAL, "onh": 1, "onb": 1, "oncm": 0,
}  # fmt: skip


@dataclass(frozen=True)
class FinanceScenario:
    name: str
    label: str
    theta: float  # real share of the bill saving
    fownf: float  # foreign share of the transfer and of the lender's margin
    cut: str = "c"  # cut in the cost of capital: column tag in finance_path.csv ("c" derived, "0p25", "1")
    risk: bool = False  # the spread is pay for risk: expected losses at the market spread, so taxpayers pay
    lending: bool = True  # public lending earns a margin; False: consumer-backed risk sharing
    stress: bool = False  # a share of the book written off in the stress year
    capacity: bool = True  # Cheaper finance lowers the required return on new low-carbon capacity
    epsr: float | None = None  # Long-run capacity elasticity (None: the model's value, 1)
    mo: float | None = None  # Merit-order effect (None: the model's value, 0.6)
    dg: float | None = None  # Share of extra clean output that displaces gas (None: the model's value, 0.5)
    extra: tuple[tuple[str, float], ...] = ()  # Other parameter overrides (learning, curtailment)


def scenarios(inputs: dict[str, float]) -> tuple[FinanceScenario, ...]:
    supply = levy.named(SUPPLY_INPUTS)  # Learning bounds
    central = FinanceScenario(
        "central",
        "Public lending at gilts plus 0.5pp: cost of capital 0.39pp lower for generation, "
        "0.30pp for transmission (central)",
        theta=inputs["real_saving_share"],
        fownf=inputs["foreign_share"],
    )
    return (
        central,
        replace(
            central, name="real_none", label="None of the saving is real: all a transfer from investors", theta=0.0
        ),
        replace(central, name="real_all", label="All of the saving is a real resource saving", theta=1.0),
        replace(central, name="foreign_none", label="Investors who lose are all UK owners", fownf=0.0),
        replace(central, name="foreign_high", label="80% of the investors who lose are abroad", fownf=0.8),
        replace(central, name="cut_0p25", label="Cost of capital 0.25pp lower", cut="0p25"),
        replace(
            central, name="cut_1", label="Cost of capital 1pp lower (lower equity costs or higher gearing too)", cut="1"
        ),
        replace(
            central,
            name="risk_taxpayer",
            label="The spread is pay for risk: UK taxpayers carry it at its market price",
            theta=0.0,
            risk=True,
        ),
        replace(central, name="capacity_low", label="Capacity responds half as much (elasticity 0.5)", epsr=0.5),
        replace(central, name="capacity_high", label="Capacity responds twice as much (elasticity 2)", epsr=2.0),
        replace(central, name="merit_none", label="No merit-order effect", mo=0.0),
        replace(central, name="merit_high", label="Short-run merit-order effect (1.2)", mo=1.2),
        replace(central, name="displace_low", label="A quarter of extra clean output displaces gas (0.25)", dg=0.25),
        replace(central, name="displace_all", label="Extra clean output displaces gas one-for-one", dg=1.0),
        replace(central, name="learn_none", label="No learning by doing", extra=(("lrate", 0.0),)),
        replace(
            central,
            name="learn_low",
            label="Learning: 10% a doubling, a quarter of it UK",
            extra=(("lrate", supply["learning_rate_low"]), ("lloc", supply["local_share_low"])),
        ),
        replace(
            central,
            name="learn_high",
            label="Learning: 20% a doubling, three quarters of it UK",
            extra=(("lrate", supply["learning_rate_high"]), ("lloc", supply["local_share_high"])),
        ),
        replace(
            central,
            name="curtail_gen",
            label="Curtailment borne by generators, not bill payers",
            extra=(("cbill", 0.0), ("cgen", 1.0)),
        ),
        replace(central, name="no_capacity", label="Without the capacity response", capacity=False),
        replace(
            central,
            name="rule_inflation_only",
            label="The Bank responds to inflation only, not to output",
            extra=(("thetay", 0.0),),
        ),
        # The debt premium's bounds
        replace(central, name="premium_off", label="No premium on government borrowing", extra=(("psib", 0.0),)),
        replace(central, name="premium_low", label="Debt premium of 1bp a pp of debt", extra=(("psib", 1.0),)),
        replace(central, name="premium_high", label="Debt premium of 4bp a pp of debt", extra=(("psib", 4.0),)),
        replace(
            central, name="premium_reach_none", label="None of the debt premium reaches firms", extra=(("omegak", 0.0),)
        ),
        replace(
            central, name="premium_reach_full", label="All of the debt premium reaches firms", extra=(("omegak", 1.0),)
        ),
        replace(
            central,
            name="loan_book_counted",
            label="Markets count the public lender's loans as debt",
            extra=(("lbk", 1.0),),
        ),
        replace(central, name="stress", label="Stress: 10% of the loan book written off in 2035-36", stress=True),
        replace(central, name="risk_sharing", label="Consumer-backed risk sharing (no public lending)", lending=False),
    )


def real_gdp_bn(years: np.ndarray) -> np.ndarray:
    """Real GDP (£bn a year, 2025 prices): 2025-26 grown at the real growth rate."""
    fiscal = levy.named(levy.FISCAL)
    return fiscal["gdp_2025_26"] / 1000 * (1 + fiscal["real_growth"]) ** (years - 2025)


def price_index(years: np.ndarray) -> np.ndarray:
    """2025 prices to cash: nominal over real GDP growth (as the levy costing)."""
    fiscal = levy.named(levy.FISCAL)
    return ((1 + fiscal["nominal_growth"]) / (1 + fiscal["real_growth"])) ** (years - 2025)


def book_factor(path: pd.DataFrame, scenario: FinanceScenario, inputs: dict[str, float]) -> np.ndarray:
    """Share of the scheduled loan book still held: after a stress write-off, the rest only."""
    years = path["year"].to_numpy()
    if not scenario.stress:
        return np.ones(len(years))
    return np.where(years > inputs["stress_year"], 1 - inputs["stress_write_off_share"], 1.0)


def annual_flows(
    path: pd.DataFrame, scenario: FinanceScenario, inputs: dict[str, float], extra: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Annual flows in £bn at 2025 prices: bill saving, capacity wedge, loan book, lender's net margin, write-offs.

    ``extra`` holds the extra capacity's loans (``extra_lending``); they join the book when the
    public lender finances the scheme. The stress writes off a share of the whole book.
    """
    years = path["year"].to_numpy()
    factor = book_factor(path, scenario, inputs)
    on = 1.0 if scenario.lending else 0.0
    financed = extra is not None and scenario.capacity  # loans only for capacity that cheaper finance brings forward
    extra_book = extra["extra_book_bn"].to_numpy() if financed else np.zeros(len(years))
    book = on * (path["lending_book_bn"].to_numpy() + extra_book)
    held = factor * book
    stress = float(scenario.stress) * (years == int(inputs["stress_year"]))
    margin = inputs["public_lending_margin_pp"] / 100 * held
    losses = inputs["expected_loss_rate"] * held
    if scenario.risk:
        # Risk-adjusted expected losses: the margin, plus the bill saving on the planned assets (what the
        # underpriced risk is worth to the projects), plus the market spread less the margin on the extra
        # capacity's loans. Taxpayers pay for the saving; investors are left whole.
        spread = (inputs["private_debt_margin_pp"] - inputs["gilt_ois_gap_pp"]) / 100
        extra_held = on * factor * extra_book
        losses = margin + path[f"saving_bn_{scenario.cut}"].to_numpy() + (spread - margin_rate(inputs)) * extra_held
    return pd.DataFrame(
        {
            "year": years,
            "saving_share": path[f"saving_share_{scenario.cut}"],
            "saving_bn": path[f"saving_bn_{scenario.cut}"],
            "capacity_wedge": float(scenario.capacity) * path[f"capacity_wedge_{scenario.cut}"],
            "book_bn": held,
            "extra_book_bn": on * factor * extra_book,
            "margin_bn": margin,
            "expected_losses_bn": losses,
            "write_off_bn": stress * inputs["stress_write_off_share"] * book,
        }
    )


def margin_rate(inputs: dict[str, float]) -> float:
    return inputs["public_lending_margin_pp"] / 100


def finance_shocks(names: list[str], flows: pd.DataFrame, scenario: FinanceScenario, p: dict[str, float]) -> np.ndarray:
    """Quarterly shock paths: each fiscal year's value in its four quarters (quarter 1 is 2029-30 Q1)."""
    years = flows["year"].to_numpy()
    gdp = real_gdp_bn(years)
    s = flows["saving_share"].to_numpy()
    annual = {
        "dfin": -(1 - scenario.theta) * s,
        "an": scenario.theta * s / (1 - p["sgen"] - p["slev"]),
        "gmarg": (flows["margin_bn"] - flows["expected_losses_bn"]).to_numpy() / gdp * p["ybar"],
        "floss": flows["write_off_bn"].to_numpy() / gdp * p["ybar"],
        "rlc": flows["capacity_wedge"].to_numpy(),
        "lbook": 4 * flows["book_bn"].to_numpy() / gdp * p["ybar"],  # A stock, in quarters of GDP
    }
    shocks = np.zeros((QUARTERS, len(names)))
    for name, values in annual.items():
        shocks[:, names.index(name)] = np.repeat(values, 4)[:QUARTERS]
    return shocks


def extra_lending(klc: np.ndarray, p: dict[str, float], inputs: dict[str, float], years: np.ndarray) -> pd.DataFrame:
    """The extra low-carbon capacity's capital and loans (£bn, 2025 prices), from the model's capacity path.

    Extra capital: the capacity deviation at each fiscal year's end times the low-carbon capital
    stock (``klcbar / ybar`` of a quarter's real GDP). While the scheme lends, each year's increase is
    financed like the programme's generation: gearing times the capex, repaid in equal instalments
    over the generation tenor.
    """
    stock = p["klcbar"] / p["ybar"] * real_gdp_bn(years) / 4
    capital = klc[3::4][: len(years)] * stock
    lending = (years >= inputs["first_vintage"]) & (years <= inputs["last_vintage"])
    capex = np.diff(capital, prepend=0.0) * lending
    age = years[:, None] - years[None, :]
    outstanding = np.where(age < 0, 0.0, np.clip(1 - age / inputs["generation_loan_tenor_years"], 0.0, 1.0))
    book = outstanding @ (inputs["generation_gearing"] * capex)
    return pd.DataFrame({"year": years, "extra_capital_bn": capital, "extra_capex_bn": capex, "extra_book_bn": book})


STABILITY: dict[str, tuple[int, int]] = {}
PARAMS: dict[str, dict[str, float]] = {}
EXTRA: dict[str, pd.DataFrame] = {}  # run name -> the extra capacity's capital and loans
SETTLED: dict[str, float] = {}  # run name -> last change in the extra loan book (£bn)


def settle(
    system: LinearSystem,
    final: Solution,
    scenario: FinanceScenario,
    path: pd.DataFrame,
    inputs: dict[str, float],
    p: dict[str, float],
    known: np.ndarray | None = None,
) -> tuple[np.ndarray, Simulation, pd.DataFrame, float]:
    """Solve, recompute the extra capacity's loans from the capacity path, and repeat until they settle.

    With ``known`` (the stress run), the path follows ``known`` until the stress year and then the
    news; the shocks before then are the known ones by construction.
    """
    years = path["year"].to_numpy()
    start = 4 * (int(inputs["stress_year"]) - FIRST_YEAR)
    extra, change = None, np.inf
    for _ in range(ITERATIONS):
        shocks = finance_shocks(system.shocks, annual_flows(path, scenario, inputs, extra), scenario, p)
        if known is None:
            result = perfect_foresight(system, system, 1, shocks, QUARTERS, final)
        else:
            shocks[:start] = known[:start]
            result = with_news(system, final, known, shocks, start)
        new = extra_lending(result.series("klc"), p, inputs, years)
        if not (scenario.lending and scenario.capacity):  # no extra public loans enter the run: one pass
            return shocks, result, new, 0.0
        change = np.inf if extra is None else float(np.abs(new["extra_book_bn"] - extra["extra_book_bn"]).max())
        extra = new
        if change < TOLERANCE:
            break
    return shocks, result, extra, change


def run_finance(scenario: FinanceScenario, path: pd.DataFrame, inputs: dict[str, float]) -> pd.DataFrame:
    """The quarterly path of the reporting variables, with the shocks and first-round bill effects."""
    overrides = {**CLOSURE, "fownf": scenario.fownf}
    overrides |= {k: v for k, v in (("epsr", scenario.epsr), ("mo", scenario.mo), ("dg", scenario.dg)) if v is not None}
    overrides |= dict(scenario.extra)
    mod = read_mod(MOD, overrides=overrides)
    system = build_system(mod)
    final = solve(system)
    STABILITY[scenario.name] = (final.info.n_stable, final.info.n_variables)
    p = mod.parameters
    PARAMS[scenario.name] = p
    if scenario.stress:  # the write-off is news in 2035-36: until then the run without it is expected
        known, *_ = settle(system, final, replace(scenario, stress=False), path, inputs, p)
        shocks, result, extra, change = settle(system, final, scenario, path, inputs, p, known)
    else:
        shocks, result, extra, change = settle(system, final, scenario, path, inputs, p)
    EXTRA[scenario.name], SETTLED[scenario.name] = extra, change
    frame = pd.DataFrame({v: result.series(v) for v in FIN_REPORT})
    for name in FINANCE_SHOCKS:
        frame[name] = shocks[:, system.shocks.index(name)]
    network = 1 - p["sgen"] - p["slev"]
    first_round = frame["dfin"] - network * frame["an"]  # average retail price, share, at unchanged inputs
    frame["bill_saving"] = -p["qebarx"] * first_round  # model units a quarter (all users)
    frame["transfer"] = -p["qebarx"] * frame["dfin"]  # the part investors lose
    frame["curtailment"] = p["qebarx"] * frame["dcur"]  # Paid on bills to curtailed generators
    frame["hh_price_first_round"] = (1 - p["slev_h"]) / (1 - p["slev"]) * first_round
    frame.insert(0, "quarter", np.arange(1, QUARTERS + 1))
    frame.insert(0, "scenario", scenario.name)
    return frame


def with_news(system: LinearSystem, final: Solution, known: np.ndarray, actual: np.ndarray, start: int) -> Simulation:
    """The path when ``actual`` replaces ``known`` from quarter start + 1, unannounced before then.

    The model is linear, so this is the known path plus the response to the news from that quarter.
    """
    news = actual - known
    if np.abs(news[:start]).max() > 0:
        raise ValueError("the news changes shocks before it arrives")
    path = perfect_foresight(system, system, 1, known, QUARTERS, final)
    response = perfect_foresight(system, system, 1, news[start:], QUARTERS - start, final)
    values = path.values.copy()
    values[start:] += response.values
    return Simulation(path.variables, values)
