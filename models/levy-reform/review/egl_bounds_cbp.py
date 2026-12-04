"""Two bounds on the Electricity Generator Levy route, added after the red team.

- Hedging: the levy is charged on realised receipts, which take account of hedging, so a price spike reaches it only
  as far as output is sold at the new prices. Bound: half the two-year windfall is hedged, so receipts, and the bill
  support they pay for, halve (``tauegl`` at half its rate). The hedged half of the windfall stays with generators'
  counterparties in reality; the model leaves it with generators, so the bound understates the bill rise a little.
- Investors' risk premium: a lasting rise of 0.1pp or 0.25pp in the return required on new low-carbon capacity,
  through the cheaper-finance capacity channel (``rlc``) with the opposite sign: finance.py's wedge for a
  0.25pp cut in the cost of capital (0.0207), scaled. Permanent, from 2029-30, VAT steadying debt.

The break-even premium is the one whose ten-year GDP loss (percentage-point years) equals the GDP the support saves
in the shock against no support. Writes ``review/egl_bounds_cbp.csv``. About five minutes.

    python -I models/levy-reform/review/egl_bounds_cbp.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cbp", HERE / "run_cbp.py")
r = importlib.util.module_from_spec(spec)
sys.modules["run_cbp"] = r
spec.loader.exec_module(r)
OUT = HERE / "review" / "egl_bounds_cbp.csv"
WEDGE_0P25 = 0.020718  # outputs/finance/finance_path.csv, capacity_wedge_0p25: the wedge for a 0.25pp cut
HEDGED = 0.5  # share of the two-year windfall hedged away


def hedged_support() -> dict[str, float]:
    """The levy recycled as bill support, receipts at (1 - HEDGED) of the spot windfall; as run_cbp.egl_support."""
    base = {**r.OFF, **r.COLUMNS, **r.ROUTES["vat"].switches, "omegag": 0.5, "dg": 0.5}
    mod = r.read_mod(r.MOD, overrides={**base, "segl": 1, "ssup": 1}, defines={"gaprule": r.GAP})
    mod = r.read_mod(
        r.MOD,
        overrides={**base, "segl": 1, "ssup": 1, "tauegl": mod.parameters["tauegl"] * (1 - HEDGED)},
        defines={"gaprule": r.GAP},
    )
    system = r.build_system(mod)
    final = r.solve(system)
    shocks = np.zeros((r.levy.QUARTERS, len(system.shocks)))
    shocks[0, system.shocks.index("eps_pgw")] = r.EGL_SHOCK
    path = r.perfect_foresight(system, system, r.ROUTES["vat"].switch_quarter, shocks, r.levy.QUARTERS, final)
    x = {v: np.asarray(path.series(v)) for v in ["ye", "c", "pehp", "pghp", "cq_1", "eglrev", "bg", "klc"]}
    p = mod.parameters
    money = r.levy.nominal_gdp(r.EGL_YEAR) * 1000 / p["ybar"]
    two = slice(0, 8)
    return {
        "case": "egl_support_half_hedged",
        "label": "Levy recycled as bill support, half the windfall hedged",
        "gdp_2y_pct": 100 * x["ye"][two].mean(),
        "consumption_2y_pct": 100 * x["c"][two].mean(),
        "d1_consumption_2y_pct": 100 * x["cq_1"][two].mean(),
        "bill_dual_fuel_2y_gbp": r.BILLS["electricity"] * x["pehp"][two].mean()
        + r.BILLS["gas"] * x["pghp"][two].mean(),
        "levy_receipts_2y_gbp_m": money * x["eglrev"][two].mean(),
        "debt_5y_pct_gdp": 100 * x["bg"][19] / (4 * p["ybar"]),
        "low_carbon_capacity_5y_pct": 100 * x["klc"][19],
    }


def premium(pp: float) -> dict[str, float]:
    item = r.Intervention(f"egl_premium_{pp}", "", {"rlc": (-WEDGE_0P25 * pp / 0.25, None)}, {})
    years = r.yearly(*r.simulate(item, "vat"))
    row = r.summary(years).iloc[0]
    y = years.set_index("fiscal_year")
    return {
        "case": f"risk_premium_{pp}pp",
        "label": f"A lasting {pp}pp rise in the return required on new low-carbon capacity",
        "gdp_10y_pct": row.gdp_10y_pct,
        "gdp_2040_41_pct": row.gdp_2040_41_pct,
        "consumption_10y_pct": row.consumption_10y_pct,
        "low_carbon_capacity_10y_pct": y.loc[r.levy.FIRST_TEN, "klc"].mean(),
    }


def main() -> None:
    shipped = pd.read_csv(r.OUT / "egl_support_central.csv").set_index("case")
    gain = shipped.loc["egl_support", "gdp_2y_pct"] - shipped.loc["no_support", "gdp_2y_pct"]  # % of GDP, two years
    rows = [hedged_support()]
    for pp in (0.1, 0.25):
        rows.append(premium(pp))
        print(rows[-1], flush=True)
    cost_per_pp = -rows[-1]["gdp_10y_pct"] * 10 / 0.25  # percentage-point years over ten years, per pp of premium
    rows.append(
        {
            "case": "break_even",
            "label": "Premium whose ten-year GDP loss equals the support's two-year GDP gain (pp)",
            "gdp_10y_pct": float("nan"),
            "break_even_pp": gain * 2 / cost_per_pp,
            "support_gain_2y_pct": gain,
        }
    )
    pd.DataFrame(rows).to_csv(OUT, index=False, float_format="%.6f")
    print(pd.DataFrame(rows).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
