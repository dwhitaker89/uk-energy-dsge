"""Each intervention under each way of paying for it, and what separates a policy's own effect from the cost
of the tax that pays for it.

run_cbp.py runs the levy reform (1) under five routes, cheaper finance (2) under VAT and the basic rate, and the
network on time (3) and storage (4) under VAT. This adds:

- the network on time and storage with the basic and the higher rate steadying debt, and cheaper finance with the
  higher rate (2 to 4 have no direct Exchequer cost: the tax only steadies debt);
- the benchmark that pays as it goes with a lump-sum tax on savers (``run_cbp.LUMP_SUM``, the model's ``sls``
  switch): no tax distortion, and savers smooth the hit, so it isolates each policy's own effect (run_cbp.py runs it
  for the levy reform; this script for the other three);
- the levy reform paid for by the basic rate with half the basic rate's exposure at the margin (a weaker hours
  response, as the evidence on basic-rate taxpayers suggests), and with the basic rate's incidence and exposure from
  the spread of income fitted for the higher rate (``calibrate_cbp_households.py``'s central calibration);
- the levy reform paid for by the higher rate with half its exposure, and with the static yield of 1p (HMRC's net
  yield x 1.25). Sensitivities agreed on 3 December 2026: the central cases keep the model's hours response, its
  basic-rate parameters and HMRC's yields.

GDP per £1 is measured against the same cost for every route: the levy reform's ten-year Exchequer cost under VAT.
Writes ``review/financing_matrix.csv``. About fifteen minutes.

    python -I models/levy-reform/review/financing_matrix.py
"""

from __future__ import annotations

import functools
import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cbp", HERE / "run_cbp.py")
r = importlib.util.module_from_spec(spec)
sys.modules["run_cbp"] = r
spec.loader.exec_module(r)
from climate_dsge.modfile import read_mod  # noqa: E402  (run_cbp puts src on the path)

levy = r.levy
OUT = HERE / "review" / "financing_matrix.csv"
FITTED = HERE / "outputs" / "cbp" / "household_calibration_cbp.csv"
YEARS_CENTRAL = HERE / "outputs" / "cbp" / "years_central.csv"
NQ = 10


def basic_rate_refit() -> dict[str, float]:
    """The basic rate's incidence (sIT_j) and exposure (kapm_j) from the spread fitted for the higher rate."""
    t = pd.read_csv(FITTED)
    t = t[t["variant"] == "central"].sort_values("decile")
    return {
        **{f"sIT_{int(j)}": float(v) for j, v in zip(t["decile"], t["sIT_check"], strict=True)},
        **{f"kapm_{int(j)}": float(v) for j, v in zip(t["decile"], t["basic_marginal_share"], strict=True)},
    }


def half_basic_exposure() -> dict[str, float]:
    p = read_mod(r.MOD, defines={"gaprule": r.GAP}).parameters
    return {f"kapm_{j}": 0.5 * p[f"kapm_{j}"] for j in range(1, NQ + 1)}


def half_higher_exposure() -> dict[str, float]:
    p = read_mod(r.MOD, defines={"gaprule": r.GAP}).parameters
    return {f"kaph_{j}": 0.5 * p[f"kaph_{j}"] for j in range(1, NQ + 1)}


def static_higher_yield() -> dict[str, float]:
    """The higher rate's static yield of 1p: HMRC's net yield x 1.25 (as review/higher_rate_probe.py)."""
    p = read_mod(r.MOD, defines={"gaprule": r.GAP}).parameters
    return {"ihr1y": p["it1y"] * 2150 / 8250 * 1.25}


def levy_run(route: str, extra: dict[str, float] | None = None, tag: str = "") -> pd.DataFrame:
    levy.MOD = r.MOD
    levy.read_mod = functools.partial(read_mod, defines={"gaprule": r.GAP})
    frame, params = levy.run_scenario(r.ROUTES[route], pd.read_csv(levy.LEVY_PATH)["dlev"].to_numpy(), extra, tag)
    frame["scenario"] = f"levies_off_bills__{route}{tag}"
    for column in r.SHOCK_COLUMNS:
        frame[column] = 0.0
    return r.yearly(frame, params)


def intervention_run(name: str, route: str) -> pd.DataFrame:
    s, _ = r.sizes()
    item = next(i for i in r.interventions(s) if i.name == name)
    return r.yearly(*r.simulate(replace(item, routes=(route,)), route))


def finance_run(route: str) -> pd.DataFrame:
    # cheaper_finance merges each route's switches into the module's closure; clear the two it does not reset
    r.fin.CLOSURE = {**r.fin.CLOSURE, "shr": 0, "sls": 0}
    return r.yearly(*r.cheaper_finance(route))


RUNS = {  # (intervention, route, case) -> runner
    ("levies_off_bills", "income_tax", "half the basic rate's exposure"): lambda: levy_run(
        "income_tax", half_basic_exposure(), "__half_exposure"
    ),
    ("levies_off_bills", "income_tax", "basic rate from the fitted spread"): lambda: levy_run(
        "income_tax", basic_rate_refit(), "__refit"
    ),
    ("levies_off_bills", "higher_rate", "half the higher rate's exposure"): lambda: levy_run(
        "higher_rate", half_higher_exposure(), "__half_exposure"
    ),
    ("levies_off_bills", "higher_rate", "static yield of 1p"): lambda: levy_run(
        "higher_rate", static_higher_yield(), "__static_yield"
    ),
    ("cheaper_finance", "higher_rate", "central"): lambda: finance_run("higher_rate"),
    ("cheaper_finance", "lump_sum", "central"): lambda: finance_run("lump_sum"),
    ("network_on_time", "income_tax", "central"): lambda: intervention_run("network_on_time", "income_tax"),
    ("network_on_time", "higher_rate", "central"): lambda: intervention_run("network_on_time", "higher_rate"),
    ("storage", "income_tax", "central"): lambda: intervention_run("storage", "income_tax"),
    ("storage", "higher_rate", "central"): lambda: intervention_run("storage", "higher_rate"),
    ("network_on_time", "lump_sum", "central"): lambda: intervention_run("network_on_time", "lump_sum"),
    ("storage", "lump_sum", "central"): lambda: intervention_run("storage", "lump_sum"),
}


def ten_year_gdp_bn(years: pd.DataFrame) -> float:
    ten = years.set_index("fiscal_year").loc[levy.FIRST_TEN]
    return float((ten["ye"] / 100 * ten.index.map(levy.nominal_gdp)).sum())


def row(intervention: str, route: str, case: str, years: pd.DataFrame, source: str) -> dict:
    sm = r.summary(years).iloc[0]
    return {
        "intervention": intervention,
        "route": route,
        "case": case,
        "source": source,
        "gdp_5y_pct": sm.gdp_5y_pct,
        "gdp_10y_pct": sm.gdp_10y_pct,
        "gdp_2040_41_pct": sm.gdp_2040_41_pct,
        "consumption_10y_pct": sm.consumption_10y_pct,
        "d1_consumption_10y_pct": sm.d1_consumption_10y_pct,
        "d10_consumption_10y_pct": sm.d10_consumption_10y_pct,
        "tax_change_5y_gbp_m": -sm.funding_measure_5y_gbp_m,  # + a tax rise, - a tax cut
        "gdp_10y_gbp_bn": ten_year_gdp_bn(years),
    }


def main() -> None:
    rows = []
    shipped = pd.read_csv(YEARS_CENTRAL)
    for scenario, years in shipped.groupby("scenario", sort=False):
        intervention, route = scenario.split("__")
        rows.append(row(intervention, route, "central", years, "run_cbp.py"))
    for (intervention, route, case), runner in RUNS.items():
        rows.append(row(intervention, route, case, runner(), "financing_matrix.py"))
        pd.DataFrame(rows).to_csv(OUT, index=False, float_format="%.6g")
        print(intervention, route, case, round(rows[-1]["gdp_10y_pct"], 4), flush=True)
    table = pd.DataFrame(rows)
    levy_vat = shipped[shipped["scenario"] == "levies_off_bills__vat"].set_index("fiscal_year").loc[levy.FIRST_TEN]
    cost_bn = float(-levy_vat["funding_measure"].sum() / 1000)  # the levy reform's ten-year Exchequer cost
    is_levy = table["intervention"] == "levies_off_bills"
    table.loc[is_levy, "gdp_per_pound_of_cost_pence"] = 100 * table.loc[is_levy, "gdp_10y_gbp_bn"] / cost_bn
    table["levy_cost_10y_gbp_bn"] = cost_bn
    table.to_csv(OUT, index=False, float_format="%.6g")
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(table.drop(columns=["source"]).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
