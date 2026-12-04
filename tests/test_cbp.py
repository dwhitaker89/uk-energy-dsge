"""Tests for uk_energy_dsge.mod: the interventions, their funding routes and the model's switches.

- The interventions' shocks and the new variables are reported.
- The flexible-price block replaces exactly the equations that hold prices back, and the model with
  the Bank's rule on the gap from potential has a unique stable solution.
- The higher-rate route's yield follows HMRC relative to the basic rate, and the route is determinate;
  its incidence and exposure come from the basic rate's decile simulation (which reproduces sIT_j), with
  the spread of income fitted to HMRC's 2023-24 statistics (checked against them).
- The network built sooner is recovered through fixed charges, which leave unit prices alone.
- The Electricity Generator Levy, off by default, recycles its receipts as bill support when switched on.
- The saved Dynare runs match the Python solver.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

from climate_dsge.irf import model_irfs
from climate_dsge.modfile import read_mod
from climate_dsge.solver import build_system, solve, solve_mod

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "models" / "levy-reform"
MODEL = FOLDER / "uk_energy_dsge.mod"
OFF = {"sinc": 1.0, "svat": 0.0, "sgas": 0.0, "sgov": 0.0, "sct": 0.0}


def _flex_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_flex_block", FOLDER / "build_flex_block.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def irfs() -> pd.DataFrame:
    """Impulse responses with the Bank's rule on GDP and the recalibration and overseas owners off."""
    mod = read_mod(MODEL, defines={"gaprule": 0, "eii": 0, "owners": 0})
    return model_irfs(mod, solve_mod(mod))


def test_new_shocks_and_variables_are_reported(irfs: pd.DataFrame) -> None:
    assert {"rdel", "fcon", "dcon", "dnet", "wcon", "fstor", "dstor", "dgrid"} <= set(irfs["shock"])
    assert {"xhr", "spill"} <= set(irfs["variable"])


def test_new_routes_are_off_by_default() -> None:
    p = read_mod(MODEL, defines={"eii": 0}).parameters
    assert p["shr"] == 0
    for g in (1, 2, 3):
        assert p[f"sigman_{g}"] == p["sigman"] and p[f"sigs_{g}"] == p["sigs"]


def test_energy_intensive_recalibration_is_on_by_default() -> None:
    p = read_mod(MODEL).parameters
    assert p["etax_1"] == 3  # signed off: closures, not export demand, carry the 2022 fall
    assert all(0.05 < p[f"sigman_{g}"] < 0.2 for g in (1, 2, 3))
    assert p["kplant_1"] > 0 and p["kplant_2"] == p["kplant_3"] == 0


def test_closures_off_without_the_recalibration() -> None:
    p = read_mod(MODEL, defines={"eii": 0}).parameters
    assert p["kplant_1"] == 0 and p["etax_1"] == 3


def test_signed_off_shares_are_in_the_model_file() -> None:
    """Foreign ownership (generators 0.8, network owners 0.6) and storage costs leaving the UK (0.6)."""
    p = read_mod(MODEL).parameters
    assert (p["fown"], p["fownn"], p["fstorf"]) == (0.8, 0.6, 0.6)
    off = read_mod(MODEL, defines={"owners": 0}).parameters
    assert (off["fown"], off["fownn"]) == (0, 0)


def test_households_pay_the_domestic_share_of_the_fixed_charges() -> None:
    """households pay the domestic band's fixed share of the transmission demand residual (NESO, 38.8%), set in
    the model and in the sizes the network run passes it, not their share of electricity sales."""
    p = read_mod(MODEL).parameters
    sizes = pd.read_csv(FOLDER / "cbp_sizes.csv").set_index("name")["value"]
    assert p["wnfix"] == sizes["wnfix"] == 0.388
    assert abs(p["wnfix"] - p["wqh"]) > 0.05


def test_static_yields_follow_hmrc_relative_to_the_basic_rate() -> None:
    p = read_mod(MODEL).parameters
    assert p["ihr1"] / p["it1"] == pytest.approx(2150 / 8250)


def test_flex_block_replaces_only_the_price_frictions() -> None:
    module = _flex_module()
    replaced = (FOLDER / "flex_block.mod").read_text(encoding="utf-8").count("// flexible:")
    assert replaced == sum(module.EXPECTED.values())
    base = read_mod(MODEL, defines={"gaprule": 0})
    names = (FOLDER / "flex_vars.mod").read_text(encoding="utf-8").split("var\n", 1)[1].split("\n;")[0].split()
    assert names == [v + "_f" for v in base.endogenous]


def test_gap_rule_model_is_determinate() -> None:
    mod = read_mod(MODEL, defines={"gaprule": 1})
    assert len(mod.endogenous) == 2 * len(read_mod(MODEL, defines={"gaprule": 0}).endogenous)
    solution = solve(build_system(mod))
    assert solution.info.n_stable == solution.info.n_variables


def test_higher_rate_route_is_determinate() -> None:
    overrides = {**OFF, "sinc": 0.0, "shr": 1.0, "fstat": 1.0, "phif": 0.04}
    solution = solve(build_system(read_mod(MODEL, overrides=overrides)))
    assert solution.info.n_stable == solution.info.n_variables


def test_storage_displaces_gas_and_curtailment_one_for_one(irfs: pd.DataFrame) -> None:
    """Stored clean output cuts curtailment by the same share of output, at impact."""
    first = irfs[(irfs["shock"] == "fstor") & (irfs["quarter"] == 1)].set_index("variable")["value"]
    assert first["spill"] == pytest.approx(-0.01, abs=2e-3)
    assert first["qg"] < 0


def test_network_charges_paid_from_taxation_are_spending(irfs: pd.DataFrame) -> None:
    """The Exchequer pays exactly the charges taken off every bill: spending = sales value x share."""
    p = read_mod(MODEL).parameters
    first = irfs[(irfs["shock"] == "dgrid") & (irfs["quarter"] == 1)].set_index("variable")["value"]
    assert first["gridsub"] == pytest.approx(-p["qebarx"] * 0.01, rel=1e-9)


def test_fixed_network_costs_solve() -> None:
    solution = solve(build_system(read_mod(MODEL, overrides={"sfix": 0.5})))
    assert solution.info.n_stable == solution.info.n_variables


def _dnet_paths(nfix: float) -> pd.DataFrame:
    mod = read_mod(MODEL, overrides={"nfix": nfix}, defines={"gaprule": 0})
    frame = model_irfs(mod, solve_mod(mod))
    frame = frame[frame["shock"] == "dnet"].drop_duplicates(["variable", "quarter"])
    return frame.pivot(index="quarter", columns="variable", values="value")


def test_fixed_network_charges_leave_unit_prices_and_cost_no_output() -> None:
    """with the network built sooner paid through fixed charges, households' unit price barely moves (only
    general-equilibrium effects remain) and GDP over ten years loses almost nothing, against a clear loss when
    every unit price would carry it."""
    unit, fixed = _dnet_paths(0.0), _dnet_paths(1.0)
    assert unit["peh"].iloc[0] > 0.009  # a 1% shock passes to households' unit price
    assert abs(fixed["peh"].iloc[0]) < 0.05 * unit["peh"].iloc[0]
    assert fixed["ye"].iloc[:40].sum() > unit["ye"].iloc[:40].sum()
    # a flat charge per household weighs more on the poorest decile's spending than on the richest's
    assert fixed["cq_1"].iloc[0] < fixed["cq_10"].iloc[0] < 0


def _egl_paths(segl: float, ssup: float, eglnew: float = 0.0) -> tuple[dict[str, float], dict[str, np.ndarray]]:
    """A 10% rise in world gas prices, with the Electricity Generator Levy and its bill support switched as given."""
    from climate_dsge.foresight import perfect_foresight

    mod = read_mod(MODEL, overrides={"segl": segl, "ssup": ssup, "eglnew": eglnew}, defines={"gaprule": 0})
    system = build_system(mod)
    final = solve(system)
    shocks = np.zeros((80, len(system.shocks)))
    shocks[0, system.shocks.index("eps_pgw")] = 0.1
    path = perfect_foresight(system, system, 1, shocks, 80, final)
    names = ("eglrev", "epgcost", "dsup", "pw", "peh", "pehp", "pgh", "pghp", "klc")
    return mod.parameters, {v: np.asarray(path.series(v)) for v in names}


def test_egl_route_is_off_by_default_and_recycles_its_receipts() -> None:
    """the Electricity Generator Levy is off unless switched on. On, it takes 55% of the rise in low-carbon
    generators' receipts outside CfDs; as bill support every pound of it is paid out as the same discount on
    households' gas and electricity prices. New stations are exempt, so clean investment barely moves; with them in
    scope (a sensitivity) investors foresee the levy and less clean capacity is built."""
    defaults = read_mod(MODEL).parameters
    assert defaults["segl"] == 0 and defaults["ssup"] == 0 and defaults["tauegl"] == 0.55 and defaults["eglnew"] == 0
    p, on = _egl_paths(1.0, 1.0)
    _, off = _egl_paths(0.0, 0.0)
    exposed = p["sgen"] * (1 - p["mgen"]) * (1 - p["cr"]) * p["qebar"]
    assert on["eglrev"] == pytest.approx(0.55 * exposed * on["pw"], abs=1e-12)
    assert on["pw"][:40].min() > 0  # a rising price path: the linear levy holds
    assert on["epgcost"] == pytest.approx(on["eglrev"], abs=1e-10)  # the support costs exactly what the levy raises
    assert on["pehp"] == pytest.approx(on["peh"] - on["dsup"], abs=1e-12)
    assert on["pghp"] == pytest.approx(on["pgh"] - on["dsup"], abs=1e-12)
    assert on["dsup"][0] > 0
    assert np.abs(off["eglrev"]).max() == 0 and np.abs(off["dsup"]).max() == 0
    _, in_scope = _egl_paths(1.0, 1.0, 1.0)
    assert on["klc"][:20].sum() == pytest.approx(off["klc"][:20].sum(), rel=0.1)
    assert 0 < in_scope["klc"][:20].sum() < 0.7 * off["klc"][:20].sum()


def test_egl_support_is_determinate_with_the_gap_rule() -> None:
    overrides = {**OFF, "sinc": 0.0, "svat": 1.0, "fstat": 1.0, "phif": 0.04, "segl": 1.0, "ssup": 1.0}
    solution = solve(build_system(read_mod(MODEL, overrides=overrides)))
    assert solution.info.n_stable == solution.info.n_variables


def test_household_parameters_are_shares() -> None:
    p = read_mod(MODEL).parameters
    for name in ("sHR", "nfw", "sIT"):
        assert sum(p[f"{name}_{j}"] for j in range(1, 11)) == pytest.approx(1.0, abs=1e-9)
    assert max(range(1, 11), key=lambda j: p[f"sHR_{j}"]) == 10
    assert all(0 <= p[f"kaph_{j}"] <= 1.5 for j in range(1, 11))
    assert p["nfix"] == pytest.approx(0.98)


def _households() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cbp_households", FOLDER / "calibrate_cbp_households.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not module.ETB.exists():
        pytest.skip("ETB tables not downloaded: run `python cli.py fetch`")
    return module


def _central(module: ModuleType) -> tuple[float, ...]:
    table = pd.read_csv(module.OUT / "higher_rate_calibration.csv").set_index("statistic")["central"]
    return tuple(float(table[n]) for n in ("spread_deciles_1_9", "spread_top_decile", "pareto_exponent_top_decile"))


def test_higher_rate_simulation_reproduces_the_model() -> None:
    """The decile simulation behind sHR_j and kaph_j is the one behind sIT_j: at the basic rate's spread it gives the
    model's sIT_j; at the calibrated spread and tail it gives the model's sHR_j and kaph_j."""
    m = _households()
    d = m.etb()
    p = read_mod(MODEL).parameters
    basic = m.decile_table(m.simulate(d, (m.ASSUMED, m.ASSUMED), 200))
    assert basic["sIT_check"].to_numpy() == pytest.approx([p[f"sIT_{j}"] for j in range(1, 11)], abs=1e-9)
    central = m.decile_table(m.simulate(d, _central(m)))
    assert central["sHR"].to_numpy() == pytest.approx([p[f"sHR_{j}"] for j in range(1, 11)], abs=1e-8)
    kaph = [p[f"kaph_{j}"] for j in range(1, 11)]
    assert central["higher_marginal_share"].to_numpy() == pytest.approx(kaph, abs=1e-8)


def test_higher_rate_calibration_fits_hmrc() -> None:
    """the central calibration is within 6% of each of HMRC's six 2023-24 targets, its static higher-rate base
    is within 10% of HMRC's (liabilities by band), and it reproduces the top 1%'s share of tax, which it does not
    target, within 5%."""
    m = _households()
    h, stats = m.hmrc(), m.moments(m.etb(), _central(m))
    for name in m.TARGETS["central"]:
        assert stats[name] == pytest.approx(h[name], rel=0.06), name
    assert stats["higher_over_basic_base"] == pytest.approx(h["higher_over_basic_base"], rel=0.10)
    assert stats["top1_tax_share"] == pytest.approx(h["top1_tax_share"], rel=0.05)


def test_pareto_tail_draws_keep_the_mean_and_exact_tail_shares() -> None:
    """a decile with a Pareto tail keeps its mean on the grid, rises steadily across the cut, and its exact
    tail shares (used to count taxpayers by rate) match a fine grid's counts."""
    from climate_dsge import quintiles as q

    x = q._draws(80_000.0, 0.9, 400_000, 1.5)
    assert x.mean() == pytest.approx(80_000.0)
    assert np.all(np.diff(x) > 0)
    for threshold in (12_570.0, 50_270.0, 125_140.0, 1e6):
        exact = q._share_above(threshold, 80_000.0, 0.9, 400_000, 1.5)
        assert exact == pytest.approx(float((x > threshold).mean()), abs=2e-5)


def test_python_reproduces_dynare() -> None:
    """The saved Dynare runs of the model (run_dynare.m) match the Python solver."""
    spec = importlib.util.spec_from_file_location("check_dynare", ROOT / "validation" / "check_dynare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not all((module.DYNARE / name).exists() for name in [*module.IRF_RUNS, *module.PF_RUNS]):
        pytest.skip("Dynare runs not saved yet: run run_dynare.m in Octave")
    assert module.main() == 0
