"""Funding routes and fiscal-year accounting for the model's perfect-foresight runs.

The RO and FiT levies come off every electricity bill from April 2029 along the quarterly path in
``outputs/levy_path.csv`` (net of BICS, from ``calibrate_households.py``). Each route by which the
Exchequer pays for that is a deterministic (perfect-foresight) path of ``uk_energy_dsge.mod``:

    income_tax          the basic rate of income tax pays as it goes
    vat                 the VAT standard rate pays as it goes
    borrow_then_tax     borrowed for five years, then income tax brings debt back down
    borrow_then_cut     borrowed for five years, then government consumption falls

``run_cbp.py`` adds the higher rate of income tax and a lump-sum benchmark, runs each route and uses
the fiscal-year helpers here (fiscal years, nominal GDP, real GDP in £bn). Writes nothing itself.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from climate_dsge.foresight import perfect_foresight  # noqa: E402
from climate_dsge.modfile import read_mod  # noqa: E402
from climate_dsge.solver import build_system, solve  # noqa: E402

HERE = Path(__file__).resolve().parent
MOD = HERE / "uk_energy_dsge.mod"
OUT = HERE / "outputs"
LEVY_PATH = OUT / "levy_path.csv"
CFD_CM_PATH = OUT / "cfd_cm_path.csv"  # CfD and capacity market levies (left on bills: oncm = 0)
CALIBRATION = OUT / "household_calibration.csv"
FISCAL = ROOT / "data" / "raw" / "levy-costs-2026" / "fiscal_parameters.csv"
NQ = 10
QUARTERS = 200
FIRST_YEAR = 2029  # quarter 1 is April to June 2029 (2029-30 Q1)
FIRST_FIVE = [f"{y}-{str(y + 1)[-2:]}" for y in range(FIRST_YEAR, FIRST_YEAR + 5)]
FIRST_TEN = [f"{y}-{str(y + 1)[-2:]}" for y in range(FIRST_YEAR, FIRST_YEAR + 10)]
BORROWING_QUARTERS = 20
PHI_GRADUAL = 0.04  # with the debt premium, 0.02 leaves no stable path
PHI_AFTER_BORROWING = 0.05


@dataclass(frozen=True)
class Scenario:
    name: str
    label: str
    switches: dict[str, float]
    phi_before: float | None = None  # None: the same rule throughout
    switch_quarter: int = 1


SCENARIOS = (
    Scenario("income_tax", "Income tax pays as it goes", {"sinc": 1, "fstat": 1, "phif": PHI_GRADUAL}),
    Scenario("vat", "VAT pays as it goes", {"svat": 1, "fstat": 1, "phif": PHI_GRADUAL}),
    Scenario(
        "borrow_then_tax",
        "Borrow for five years, then income tax",
        {"sinc": 1, "fstat": 0, "phif": PHI_AFTER_BORROWING},
        phi_before=0.0,
        switch_quarter=BORROWING_QUARTERS + 1,
    ),
    Scenario(
        "borrow_then_cut",
        "Borrow for five years, then cut spending",
        {"sgov": 1, "fstat": 0, "phif": PHI_AFTER_BORROWING},
        phi_before=0.0,
        switch_quarter=BORROWING_QUARTERS + 1,
    ),
)

ALL_BILLS = {"onh": 1, "onb": 1, "oncm": 0}  # the levies come off every bill; the CfD and capacity market levies stay
FIRMS = (1, 2, 3)
FIRM_LABELS = {1: "Energy-intensive manufacturing", 2: "Other electricity-intensive firms", 3: "Rest of the economy"}
FIRM_VARIABLES = ("q", "X", "hne", "kne", "I", "pe", "p", "ind", "w")


GROUP_VARIABLES = ("cq", "ydq", "hq")
REPORT = [
    "ye", "c", "I", "h", "w", "pcdot", "pcdot4", "rg", "pe", "pc", "qe", "ce", "Ie", "cg", "cp", "Igq", "Ige", "Mg",
    "bg", "def", "psnb", "intc", "xfin", "xinc", "vat", "glev", "gov", "xct", "xcomp", "ptr",
    "levrev", "ltrev", "vatrev", "fdrev", "glrev", "ctrev", "hps", "evs", "q", "X", "peh", "tb",
] + [f"{v}_{j}" for v in GROUP_VARIABLES for j in range(1, NQ + 1)] + [
    f"{v}_{g}" for v in FIRM_VARIABLES for g in FIRMS
]  # fmt: skip

STABILITY: dict[str, tuple[int, int]] = {}  # run name -> (stable roots, variables), filled by run_scenario
PARAMS: dict[str, dict[str, float]] = {}  # run name -> parameters


def switches(scenario: Scenario) -> dict[str, float]:
    base = {"sinc": 0, "svat": 0, "sgas": 0, "sgov": 0, "sls": 0, "sct": 0, "thetac": 0}
    return {**base, **ALL_BILLS, **scenario.switches}


def levy_shocks(names: list[str], levy: np.ndarray) -> np.ndarray:
    """Shock paths: the RO and FiT levies (dlev) and the CfD and capacity market levies (dlev2)."""
    cm = pd.read_csv(CFD_CM_PATH)["dlev2"].to_numpy()
    shocks = np.zeros((max(len(levy), len(cm)), len(names)))
    shocks[: len(levy), names.index("dlev")] = levy
    shocks[: len(cm), names.index("dlev2")] = cm
    return shocks


def run_scenario(
    scenario: Scenario, levy: np.ndarray, extra: dict[str, float] | None = None, tag: str = ""
) -> tuple[pd.DataFrame, dict[str, float]]:
    """The quarterly path of the reporting variables for one scenario.

    ``extra`` overrides further parameters (a sensitivity run); ``tag`` is added to its name.
    """
    overrides = {**switches(scenario), **(extra or {})}
    after_mod = read_mod(MOD, overrides=overrides)
    after = build_system(after_mod)
    final = solve(after)
    STABILITY[scenario.name + tag] = (final.info.n_stable, final.info.n_variables)
    if scenario.phi_before is None:
        before = after
    else:
        before = build_system(read_mod(MOD, overrides={**overrides, "phif": scenario.phi_before}))
    shocks = levy_shocks(after.shocks, levy)
    path = perfect_foresight(before, after, scenario.switch_quarter, shocks, QUARTERS, final)
    frame = pd.DataFrame({v: path.series(v) for v in REPORT})
    p = after_mod.parameters
    n = min(QUARTERS, len(shocks))
    dlev, dlev2 = np.zeros(QUARTERS), np.zeros(QUARTERS)
    dlev[:n] = shocks[:n, after.shocks.index("dlev")]
    dlev2[:n] = shocks[:n, after.shocks.index("dlev2")]
    on_bills = p["onh"] * p["wlh"] + p["onb"] * p["wlb"]
    frame["levy_change"] = p["qebarx"] * (on_bills * dlev + p["oncm"] * dlev2)  # levies onto (+) or off (-) bills
    frame["bill_change_h"] = p["rhon_h"] * (p["onh"] * dlev + p["oncm"] * dlev2)  # households' price, levy part
    PARAMS[scenario.name + tag] = p
    frame.insert(0, "quarter", np.arange(1, QUARTERS + 1))
    frame.insert(0, "scenario", scenario.name + tag)
    return frame, after_mod.parameters


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    return dict(zip(frame["name"], frame["value"].astype(float), strict=True))


def with_years(paths: pd.DataFrame) -> pd.DataFrame:
    frame = paths.copy()
    year = FIRST_YEAR + (frame["quarter"] - 1) // 4
    frame["fiscal_year"] = year.astype(str) + "-" + (year + 1).astype(str).str[-2:]
    return frame


def fiscal_years(paths: pd.DataFrame, params: dict[str, float]) -> pd.DataFrame:
    """Fiscal-year averages, in percent (rates in percentage points; debt as % of annual GDP)."""
    frame = with_years(paths)
    out = frame.groupby(["scenario", "fiscal_year"], sort=False).mean(numeric_only=True).reset_index()
    levels = {
        "bg",
        "def",
        "psnb",
        "intc",
        "xfin",
        "xct",
        "xcomp",
        "levrev",
        "ltrev",
        "vatrev",
        "fdrev",
        "glrev",
        "ctrev",
        "levy_change",
    }
    rates = {"xinc", "vat", "glev", "rg", "pcdot4", "pcdot", "hps", "evs"}
    pct = [c for c in REPORT if c not in levels | rates | {"Mg"}]
    out[pct] *= 100
    out["rg"] *= 400  # quarterly rate to annual, percentage points
    out["pcdot"] *= 400
    out["pcdot4"] *= 100
    out["xinc"] *= 100  # pence on the basic rate
    out["vat"] *= 100  # percentage points on VAT
    out["glev"] *= 100  # % of the gas price
    out["hps"] *= 100  # percentage points of household gas heating switched to heat pumps
    out["evs"] *= 100  # percentage points of household road fuel switched to EVs
    if "bill_change_h" in out:
        out["bill_change_h"] *= 100  # % of households' electricity price
    gas = params["psie"] * params["psig"] + params["Igqbar"] + params["Igebar"]
    out["gas_use"] = 100 * out["Mg"] / gas  # all gas use except power-station exports, %
    out["vat_hmrc_equivalent"] = out["xfin"] / (params["vat1y"] / 100 * params["ybar"])  # points at HMRC's yield
    cal = pd.read_csv(CALIBRATION)
    council_tax = cal["council_tax_bn"].sum() / cal["spending_bn"].sum() * params["cbar"]  # model units a quarter
    out["council_tax_pct"] = 100 * out["xct"] / council_tax  # % rise in council tax bills
    annual_gdp = 4 * params["ybar"]
    out["debt_pct_gdp"] = 100 * out["bg"] / annual_gdp
    out["psnb_pct_gdp"] = 100 * out["psnb"] / params["ybar"]
    return out.drop(columns=["quarter"], errors="ignore")


def nominal_gdp(fiscal_year: str) -> float:
    """Nominal GDP (£bn) in a fiscal year: 2025-26 grown at the EFO's nominal growth rate."""
    fiscal = named(FISCAL)
    return fiscal["gdp_2025_26"] / 1000 * (1 + fiscal["nominal_growth"]) ** (int(fiscal_year[:4]) - 2025)


def real_gdp_bn(fiscal_years_: pd.Series) -> np.ndarray:
    """Real GDP (£bn, 2025-26 prices): 2025-26 GDP grown at the real growth assumption."""
    fiscal = named(FISCAL)
    start = fiscal_years_.str[:4].astype(int).to_numpy()
    return fiscal["gdp_2025_26"] / 1000 * (1 + fiscal["real_growth"]) ** (start - 2025)
