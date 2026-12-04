"""Probe of the higher-rate route: what drives its GDP cost, and how much the household calibration matters.

Reruns the levy reform paid for by the higher rate (run_cbp.py's ``levies_off_bills__higher_rate``) with:

- each calibration of the higher rate's incidence (``sHR_j``) and exposure at the margin (``kaph_j``) in
  ``outputs/cbp/higher_rate_variants.csv`` (calibrate_cbp_households.py): the basic rate's spread (log-normal 0.5),
  one log-normal per decile, the central fit (the model's) and the counts alternative;
- the central calibration with the static yield of 1p in place of HMRC's net yield, with half the exposure at the
  margin, and with none;

and the basic-rate route for comparison. It also works out, from the labour supply equations alone, the hours each
route's households would give up per £ raised (holding wages and consumption), which is what separates the two
routes' GDP costs. Writes ``review/higher_rate_probe.csv``. About fifteen minutes.

    python -I models/levy-reform/review/higher_rate_probe.py
"""

from __future__ import annotations

import functools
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
from climate_dsge.modfile import read_mod, read_parameters  # noqa: E402  (run_cbp puts src on the path)

OUT = HERE / "review" / "higher_rate_probe.csv"
VARIANTS = HERE / "outputs" / "cbp" / "higher_rate_variants.csv"
NQ = 10
# The static yield of 1p relative to HMRC's net yield: HMRC nets off behaviour with taxable income elasticities
# (ready reckoner, note 3). 1.25 is a round sensitivity: at the central calibration it is the static base a taxable
# income elasticity of about 0.15 for higher-rate taxpayers would leave HMRC's net yield (see TIE below).
STATIC = 1.25
TAU = 0.42  # higher rate plus employee NICs: the marginal rate at which lost income costs the Exchequer
LABELS = {
    "central": "Central calibration (the model's)",
    "assumed": "The basic rate's spread: log-normal 0.5 in every decile",
    "lognormal": "One log-normal per decile, matched to the shares of taxpayers by rate",
    "counts": "Pareto tail, matched to the numbers of taxpayers by rate",
    "static_yield": f"Central, with the static yield of 1p (HMRC's net yield x {STATIC})",
    "half_exposure": "Central, with half the exposure at the margin (kaph)",
    "no_exposure": "Central, with no exposure at the margin (kaph = 0)",
    "basic_rate": "Basic-rate route (central parameters)",
}
rows: list[dict] = []


def variant_overrides(variant: str, scale: float = 1.0) -> dict[str, float]:
    """``sHR_j`` and ``kaph_j`` for one calibration, the exposure scaled by ``scale``."""
    t = pd.read_csv(VARIANTS)
    t = t[t["variant"] == variant].sort_values("decile")
    return {
        **{f"sHR_{int(j)}": float(v) for j, v in zip(t["decile"], t["sHR"], strict=True)},
        **{f"kaph_{int(j)}": scale * float(v) for j, v in zip(t["decile"], t["kaph"], strict=True)},
    }


def hours_per_pound(p: dict[str, float], route: str) -> float:
    """Hours given up per £bn a year raised, from the labour supply equations alone (wages and consumption held):
    each decile's hours fall by sigh_j x exposure_j x the rate rise / (1 - taum_j), weighted by its labour income.
    Relative units: the ratio between routes is what matters."""
    labour = np.array([p[f"LS_{j}"] + p[f"LH_{j}"] for j in range(1, NQ + 1)])
    exposure = "kapm" if route == "basic_rate" else "kaph"
    hours = (
        sum(labour[j - 1] * p[f"sigh_{j}"] * p[f"{exposure}_{j}"] / (1 - p[f"taum_{j}"]) for j in range(1, NQ + 1))
        / labour.sum()
    )
    yield_1p = p["it1y"] if route == "basic_rate" else p["ihr1y"]  # each route's yield of 1p, share of GDP
    return float(hours / yield_1p)


def run(name: str, extra: dict[str, float]) -> None:
    route = "income_tax" if name == "basic_rate" else "higher_rate"
    levy = r.levy
    levy.MOD = r.MOD
    levy.read_mod = functools.partial(read_mod, defines={"gaprule": r.GAP})
    frame, params = levy.run_scenario(r.ROUTES[route], pd.read_csv(levy.LEVY_PATH)["dlev"].to_numpy(), extra, name)
    frame["scenario"] = f"levies_off_bills__{route}__{name}"
    for column in r.SHOCK_COLUMNS:
        frame[column] = 0.0
    years = r.yearly(frame, params)
    sm = r.summary(years).iloc[0]
    ten = years.set_index("fiscal_year").loc[levy.FIRST_TEN]
    stable, variables = levy.STABILITY[route + name]
    rows.append(
        {
            "run": name,
            "label": LABELS[name],
            "gdp_5y_pct": sm.gdp_5y_pct,
            "gdp_10y_pct": sm.gdp_10y_pct,
            "consumption_10y_pct": sm.consumption_10y_pct,
            "gdp_2040_41_pct": sm.gdp_2040_41_pct,
            "gdp_per_pound_10y_pence": sm.gdp_per_pound_10y_pence,
            "higher_rate_5y_p": sm.higher_rate_5y_p,
            "hours_per_pound_index": hours_per_pound(params, name),
            **{f"cq_{j}_10y_pct": float(ten[f"cq_{j}"].mean()) for j in range(1, NQ + 1)},
            "stable_roots": stable,
            "variables": variables,
        }
    )
    pd.DataFrame(rows).to_csv(OUT, index=False, float_format="%.6g")
    print(
        name,
        round(sm.gdp_10y_pct, 4),
        round(sm.consumption_10y_pct, 4),
        round(sm.gdp_per_pound_10y_pence, 1),
        flush=True,
    )


def main() -> None:
    base = read_parameters(r.MOD, defines={"gaprule": r.GAP})
    central = variant_overrides("central")
    runs = {
        "central": {},
        "assumed": variant_overrides("assumed"),
        "lognormal": variant_overrides("lognormal"),
        "counts": variant_overrides("counts"),
        "static_yield": {"ihr1y": base["it1y"] * 2150 / 8250 * STATIC},
        "half_exposure": {k: v for k, v in variant_overrides("central", 0.5).items() if k.startswith("kaph")},
        "no_exposure": {k: v for k, v in variant_overrides("central", 0.0).items() if k.startswith("kaph")},
        "basic_rate": {},
    }
    if any(abs(base[k] - v) > 1e-9 for k, v in central.items()):
        raise RuntimeError("the model's include is not the central calibration: rerun calibrate_cbp_households.py")
    for name, extra in runs.items():
        run(name, extra)
    table = pd.DataFrame(rows)
    basic = table.set_index("run").loc["basic_rate", "hours_per_pound_index"]
    table["hours_per_pound_vs_basic"] = table["hours_per_pound_index"] / basic
    table.to_csv(OUT, index=False, float_format="%.6g")
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(table.drop(columns="label").round(4).to_string(index=False))


if __name__ == "__main__":
    main()
