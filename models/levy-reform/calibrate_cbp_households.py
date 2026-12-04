"""Household parameters the CBP model adds to the higher-rate income tax route and fixed network charges.

Writes ``cbp_household_params.mod`` (included by ``uk_energy_dsge.mod``) and, in ``outputs/cbp/``,
``household_calibration_cbp.csv`` (by decile, for each calibration), ``higher_rate_calibration.csv`` (each
calibration's parameters and statistics against HMRC's) and ``higher_rate_variants.csv`` (each calibration's
``sHR``/``kaph``, for ``review/higher_rate_probe.py``).

- **Higher-rate incidence** (``sHR_j``): each decile's share of the static cost of 1p on the higher rate.
- **Higher-rate exposure at the margin** (``kaph_j``): the income-weighted share of the decile's income whose
  marginal rate rises with the higher rate: 1 in the higher band, 1.5 in the personal allowance taper (each extra
  pound there also withdraws 50p of allowance, taxed at the higher rate), 0 in the basic and additional bands.

  Both come from the simulation behind the basic rate's incidence (``sIT_j``) and exposure (``kapm_j``): each ONS
  Effects of Taxes and Benefits decile (FYE 2024) is split into taxpayers with a spread of taxable income, enough
  of them that the 2023-24 schedule reproduces the decile's income tax (``climate_dsge.quintiles.simulate_decile``).
  The basic rate's calibration assumes a log-normal spread of 0.5 in every decile. Against HMRC's Survey of
  Personal Incomes for 2023-24 that spread gives 41% too many higher-rate taxpayers (18.8% of taxpayers against
  15.7%) and far too thin a top tail (the top 1% of taxpayers have 5.2% of income against 12.4%). So for the
  higher rate the spread is calibrated: one log-normal spread for deciles 1 to 9 and, for
  the top decile, a log-normal body with a Pareto tail above its 90th percentile. The three parameters are fitted
  by least squares (relative misses, equally weighted) to six 2023-24 statistics: the shares of taxpayers paying
  the higher and the additional rate, the shares of liabilities due at the higher and the additional rate (the
  static bases themselves) and the top 1% and top 10% of taxpayers' shares of income. Everything else HMRC
  publishes for the year is a check: the numbers of taxpayers, top shares of tax, liabilities by marginal-rate
  group, numbers by income range and average rates.

  Two alternatives show what the tail and the scale do. ``lognormal`` keeps one log-normal per decile, matched to
  the shares of taxpayers: its tail is too thin, so too much of the top decile's income sits in the higher band.
  ``counts`` matches HMRC's numbers of higher- and additional-rate taxpayers (with the top 1%'s share of income)
  instead of their shares: the ETB's income tax (£305bn) runs 11% above the Survey's (£274bn) and the simulation
  has more taxpayers than the Survey however it is calibrated, so shares are central. HMRC's ready reckoner is
  not used: its yields are net of behaviour (its note 3) and for later years, where the simulation's base is
  static. The basic rate's parameters are left as they are.

  **Decile 1 is taken out of the higher rate** (``NO_HIGHER_RATE``): no share of its cost and no exposure at the
  margin. The ETB records the bottom decile's income tax at 18% of its taxable income (£1,783 a household), twice
  the rate of deciles 2 and 3, as households with low recorded income can still pay tax; to reproduce it, the
  simulation packs the decile's income into a few high earners (it reaches its floor of 0.3 taxpayers a household
  and still falls short), which put a third of the decile's income at the higher rate's margin. Few, if any,
  higher-rate taxpayers are in the bottom decile, so its simulated share of the cost (about 2%) is spread across
  deciles 2 to 10 in proportion to theirs. The statistics checked against HMRC are the full simulation's.
- **Fixed network charges** (``nfw_j``): since April 2023 households pay the transmission demand residual as the
  same charge per site, so each decile's share of households' fixed network charges is its share of households
  (ETB, number of households).

    python -I models/levy-reform/calibrate_cbp_households.py
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from climate_dsge.quintiles import (  # noqa: E402
    DECILES,
    MARGINAL_RATES,
    decile_taxes,
    etb_row,
    read_etb,
    taxpayer_draws,
)

ETB = ROOT / "data" / "raw" / "ons-etb-fye2024" / "etbreferencetablesfye202324final.xlsx"
HMRC = ROOT / "data" / "raw" / "hmrc-income-tax-2026" / "hmrc_income_tax.csv"
INCLUDE = HERE / "cbp_household_params.mod"
OUT = HERE / "outputs" / "cbp"
POINTS = 2000  # quantiles per decile in the calibrated simulations (the basic rate's uses 200)
ASSUMED = 0.5  # the basic rate's spread (an alternative higher-rate calibration)
STARTS = {  # starting points: (deciles 1-9, top decile) or (deciles 1-9, top decile's body, Pareto exponent)
    2: ((0.3, 0.55), (0.45, 0.6), (0.4, 0.8), (0.5, 0.9), (0.35, 1.2), (0.5, 1.6), (0.6, 2.2)),
    3: ((0.4, 0.5, 2.0), (0.35, 0.4, 1.5), (0.45, 0.7, 2.5), (0.5, 0.3, 1.8), (0.3, 0.6, 3.0), (0.8, 0.9, 1.5)),
}
LOWER, UPPER = (0.1, 0.1, 1.05), (2.0, 3.0, 10.0)

VARIANTS = {  # name -> label
    "assumed": "Log-normal spread 0.5 in every decile (the basic rate's)",
    "lognormal": "One log-normal per decile, matched to HMRC's shares of higher- and additional-rate taxpayers",
    "central": "Log-normal, Pareto tail on the top decile; fitted to six HMRC statistics (central)",
    "counts": "Log-normal, Pareto tail on the top decile; matched to HMRC's numbers of higher- and additional-rate "
    "taxpayers and the top 1%'s share of income",
}
TARGETS = {
    "lognormal": ("higher_share", "additional_share"),
    "central": (
        "higher_share",
        "additional_share",
        "tax_share_higher_band",
        "tax_share_additional_band",
        "top1_income_share",
        "top10_income_share",
    ),
    "counts": ("higher_m", "additional_m", "top1_income_share"),
}
TOP = (1, 5, 10, 50)  # top percentiles of taxpayers HMRC reports
RANGES = {"under_20k": (0, 20_000), "20k_50k": (20_000, 50_000), "50k_plus": (50_000, np.inf)}
RATE_RANGES = {"15k_20k": (15_000, 20_000), "20k_30k": (20_000, 30_000), "30k_50k": (30_000, 50_000)}
NO_HIGHER_RATE = (1,)  # deciles taken out of the higher rate: see the module docstring


def hmrc() -> dict[str, float]:
    """HMRC's 2023-24 figures, with the derived shares of taxpayers and counts in millions."""
    h = pd.read_csv(HMRC).set_index("name")["value"].to_dict()
    h["taxpayers_m"], h["higher_m"], h["additional_m"] = (
        h["taxpayers_total"],
        h["taxpayers_higher"],
        h["taxpayers_additional"],
    )
    h["higher_share"] = h["taxpayers_higher"] / h["taxpayers_total"]
    h["additional_share"] = h["taxpayers_additional"] / h["taxpayers_total"]
    h["higher_over_basic_base"] = (h["tax_share_higher_band"] / 0.40) / (h["tax_share_basic_band"] / 0.20)
    h["additional_over_basic_base"] = (h["tax_share_additional_band"] / 0.45) / (h["tax_share_basic_band"] / 0.20)
    return h


def etb() -> pd.DataFrame:
    return read_etb(ETB, "Table 2b", DECILES)


def shape(x: Sequence[float]) -> tuple[list[float], list[float | None]]:
    """Spreads and Pareto exponents by decile: deciles 1 to 9 share a log-normal spread ``x[0]``; the top decile has
    spread ``x[1]`` and, if ``x`` has a third element, a Pareto tail with that exponent above its 90th percentile."""
    return [x[0]] * 9 + [x[1]], [None] * 9 + [x[2] if len(x) > 2 else None]


def simulate(d: pd.DataFrame, x: Sequence[float], points: int = POINTS) -> pd.DataFrame:
    """The decile simulation, with households in thousands (so £ x thousands / 1e6 = £bn, counts x 1e3)."""
    spreads, tails = shape(x)
    sim = decile_taxes(d, spreads, points, tails)
    sim["households_k"] = etb_row(d, "Number of households").to_numpy()
    return sim


def aggregates(sim: pd.DataFrame) -> dict[str, float]:
    """UK totals: taxpayers by the highest rate they pay (millions) and as shares, the static bases (income in each
    band) relative to the basic rate's, and the shares of liabilities due at each rate (no Universal Credit)."""
    hh = sim["households_k"] / 1e3  # millions of households
    taxpayers = float((sim["taxpayers_any"] * hh).sum())
    higher = float((sim["taxpayers_higher"] * hh).sum())
    additional = float((sim["taxpayers_additional"] * hh).sum())
    basic_base, higher_base, additional_base = (
        float((sim[f"{b}_band_income"] * hh).sum()) for b in ("basic", "higher", "additional")
    )
    liabilities = 0.20 * basic_base + 0.40 * higher_base + 0.45 * additional_base
    return {
        "taxpayers_m": taxpayers,
        "higher_m": higher,
        "additional_m": additional,
        "higher_share": higher / taxpayers,
        "additional_share": additional / taxpayers,
        "higher_over_basic_base": higher_base / basic_base,
        "additional_over_basic_base": additional_base / basic_base,
        "tax_share_basic_band": 0.20 * basic_base / liabilities,
        "tax_share_higher_band": 0.40 * higher_base / liabilities,
        "tax_share_additional_band": 0.45 * additional_base / liabilities,
    }


def distribution(draws: pd.DataFrame) -> dict[str, float]:
    """HMRC's distributional statistics from the simulated taxpayers: top percentiles' shares of income and tax,
    liabilities and average rates by the highest rate paid (the taper counts as higher), and income ranges."""
    t = draws[draws["tax"] > 0].sort_values("income", ascending=False)
    w, income, tax = (t[c].to_numpy() for c in ("weight", "income", "tax"))
    cumulative = np.cumsum(w) / w.sum()

    def top(share: float, values: np.ndarray) -> float:
        k = int(np.searchsorted(cumulative, share))
        below = cumulative[k - 1] if k else 0.0
        part = (share - below) / (cumulative[k] - below)  # the boundary quantile, split: smooth in the parameters
        return float((values[:k] @ w[:k] + part * values[k] * w[k]) / (values @ w))

    out = {f"top{p}_{n}_share": top(p / 100, v) for p in TOP for n, v in (("income", income), ("tax", tax))}
    group = np.select(
        [t["rate"] == MARGINAL_RATES["basic"], t["rate"].isin([MARGINAL_RATES["higher"], MARGINAL_RATES["taper"]])],
        ["basic", "higher"],
        "additional",
    )
    for g in ("basic", "higher", "additional"):
        m = group == g
        out[f"tax_share_{g}_payers"] = float((tax[m] @ w[m]) / (tax @ w))
        out[f"avg_rate_{g}"] = float((tax[m] @ w[m]) / (income[m] @ w[m]))
    for name, (lo, hi) in RANGES.items():  # counts of grid points: checks only (they move in steps)
        out[f"share_income_{name}"] = float(w[(income >= lo) & (income < hi)].sum() / w.sum())
    out["taxpayers_income_over_1m"] = float(w[income > 1e6].sum() / 1e3)
    for name, (lo, hi) in RATE_RANGES.items():
        m = (income >= lo) & (income < hi)
        out[f"avg_rate_income_{name}"] = float((tax[m] @ w[m]) / (income[m] @ w[m]))
    return out


def moments(d: pd.DataFrame, x: Sequence[float], points: int = POINTS, full: bool = True) -> dict[str, float]:
    out = aggregates(simulate(d, x, points))
    if full:
        spreads, tails = shape(x)
        out |= distribution(taxpayer_draws(d, spreads, points, tails))
    return out


def calibrate(d: pd.DataFrame, variant: str, h: dict[str, float]) -> tuple[tuple[float, ...], dict[str, float]]:
    """The parameters for ``variant``: matched exactly where there are as many targets as parameters (one solution,
    checked from several starting points), fitted by least squares where there are more. Returns the parameters
    and the relative miss on each target."""
    targets = TARGETS[variant]
    k = 2 if variant == "lognormal" else 3
    full = any(t.startswith("top") for t in targets)  # top shares need the simulated people, not just totals

    def residuals(x: np.ndarray) -> list[float]:
        m = moments(d, x, POINTS, full)
        return [m[t] / h[t] - 1 for t in targets]

    fits = [least_squares(residuals, s, bounds=(LOWER[:k], UPPER[:k]), xtol=1e-10, ftol=1e-12) for s in STARTS[k]]
    best = min(fits, key=lambda f: f.cost)
    if len(targets) == k and max(abs(r) for r in best.fun) > 1e-6:
        raise RuntimeError(f"{variant} calibration did not converge: misses {best.fun}")
    tied = [f for f in fits if f.cost < best.cost + 1e-9]
    if max(abs(a - b) for f in tied for a, b in zip(f.x, best.x, strict=True)) > 1e-3:
        raise RuntimeError(f"{variant} calibration has several solutions: {[tuple(f.x) for f in tied]}")
    return tuple(float(v) for v in best.x), dict(zip(targets, (float(r) for r in best.fun), strict=True))


def decile_table(sim: pd.DataFrame) -> pd.DataFrame:
    """Per decile: households, labour income, the cost of 1p on each rate (£bn a year), exposures and shares."""
    scale = sim["households_k"] / 1e6  # thousands of households x £ a household -> £bn
    out = pd.DataFrame(
        {
            "decile": sim.index,
            "households_k": sim["households_k"],
            "labour_income_bn": sim["labour_income"] * scale,
            "basic_1p_bn": sim["basic_rate_1p"] * scale,
            "higher_1p_bn": sim["higher_rate_1p"] * scale,
            "basic_marginal_share": sim["basic_marginal_share"],
            "higher_marginal_share": sim["higher_marginal_share"],
            "marginal_rate": sim["marginal_rate"],
        }
    ).reset_index(drop=True)
    out["higher_1p_bn_simulated"] = out["higher_1p_bn"]
    out["higher_marginal_share_simulated"] = out["higher_marginal_share"]
    out.loc[out["decile"].isin(NO_HIGHER_RATE), ["higher_1p_bn", "higher_marginal_share"]] = 0.0
    out["sHR"] = out["higher_1p_bn"] / out["higher_1p_bn"].sum()
    out["sIT_check"] = out["basic_1p_bn"] / out["basic_1p_bn"].sum()
    out["nfw"] = out["households_k"] / out["households_k"].sum()
    return out


def to_quintiles(t: pd.DataFrame) -> pd.DataFrame:
    """Pairs of deciles: shares add up; the margin is labour-weighted, as for the basic rate's exposure."""
    q = t.assign(group=np.repeat(np.arange(1, 6), 2))

    def labour_weighted(g: pd.DataFrame) -> float:
        return float(np.average(g["higher_marginal_share"], weights=g["labour_income_bn"]))

    grouped = q.groupby("group")
    return pd.DataFrame(
        {
            "sHR": grouped["sHR"].sum(),
            "higher_marginal_share": grouped.apply(labour_weighted, include_groups=False),
            "nfw": grouped["nfw"].sum(),
        }
    )


def write_include(deciles: pd.DataFrame, quintiles: pd.DataFrame, x: Sequence[float], path: Path) -> None:
    def line(frame: pd.DataFrame, column: str, name: str) -> str:
        return " ".join(f"{name}_{i} = {v:.10g};" for i, v in enumerate(frame[column], start=1))

    lines = [
        f"// Generated by models/levy-reform/calibrate_cbp_households.py on {date.today().isoformat()}.",
        "// Do not edit by hand. The higher rate's incidence by decile (sHR, share of the static cost of 1p)",
        "// and exposure at the margin (kaph), from the basic rate's decile simulation (ONS ETB FYE2024, 2023-24",
        "// schedule) with the spread of taxable income fitted to HMRC's 2023-24 taxpayers by rate, liabilities by",
        f"// band and top income shares (log s.d. {x[0]:.4f} in deciles 1 to 9; top decile {x[1]:.4f} with a Pareto",
        f"// tail, exponent {x[2]:.4f}, above its 90th percentile); households' fixed network charges by decile in",
        "// proportion to households (nfw, ETB). Decile 1 is taken out of the higher rate (sHR_1 = kaph_1 = 0): its",
        "// simulated higher-rate income comes from the ETB's high income tax for the bottom decile.",
        "@#if nq == 10",
        line(deciles, "sHR", "sHR"),
        line(deciles, "higher_marginal_share", "kaph"),
        line(deciles, "nfw", "nfw"),
        "@#else",
        line(quintiles, "sHR", "sHR"),
        line(quintiles, "higher_marginal_share", "kaph"),
        line(quintiles, "nfw", "nfw"),
        "@#endif",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    d, h = etb(), hmrc()
    params: dict[str, tuple[float, ...]] = {"assumed": (ASSUMED, ASSUMED)}
    misses: dict[str, dict[str, float]] = {"assumed": {}}
    for variant in TARGETS:
        params[variant], misses[variant] = calibrate(d, variant, h)
    points = {k: 200 if k == "assumed" else POINTS for k in VARIANTS}
    sims = {k: simulate(d, params[k], points[k]) for k in VARIANTS}
    tables = {k: decile_table(s) for k, s in sims.items()}
    central = tables["central"]
    write_include(central, to_quintiles(central), params["central"], INCLUDE)

    OUT.mkdir(parents=True, exist_ok=True)
    pd.concat([t.assign(variant=k) for k, t in tables.items()], ignore_index=True).to_csv(
        OUT / "household_calibration_cbp.csv", index=False, float_format="%.6g"
    )
    pd.concat(
        [t[["decile", "sHR", "higher_marginal_share"]].assign(variant=k) for k, t in tables.items()], ignore_index=True
    ).rename(columns={"higher_marginal_share": "kaph"}).to_csv(
        OUT / "higher_rate_variants.csv", index=False, float_format="%.10g"
    )

    stats = {k: moments(d, params[k], points[k]) for k in VARIANTS}
    names = ["spread_deciles_1_9", "spread_top_decile", "pareto_exponent_top_decile"]
    rows = [
        {"statistic": n, "role": "parameter", **{k: (params[k] + (np.nan,))[i] for k in VARIANTS}}
        for i, n in enumerate(names)
    ]
    for stat in stats["central"]:
        role = "target" if stat in TARGETS["central"] else ("check" if stat in h else "model")
        rows.append(
            {"statistic": stat, "role": role, "hmrc": h.get(stat, np.nan), **{k: stats[k][stat] for k in VARIANTS}}
        )
    for k in VARIANTS:
        rows.append({"statistic": f"top_decile_sHR_{k}", "role": "model", k: tables[k]["sHR"].iloc[-1]})
        rows.append(
            {"statistic": f"top_decile_kaph_{k}", "role": "model", k: tables[k]["higher_marginal_share"].iloc[-1]}
        )
    checks = pd.DataFrame(rows)[["statistic", "role", "hmrc", *VARIANTS]]
    checks.to_csv(OUT / "higher_rate_calibration.csv", index=False, float_format="%.10g")
    print("misses on targets:", {k: {t: round(v, 4) for t, v in m.items()} for k, m in misses.items() if m})
    with pd.option_context("display.width", 200, "display.max_rows", 100):
        print(checks.round(4).to_string(index=False))
        show = ["decile", "sHR", "higher_marginal_share", "sIT_check", "basic_marginal_share", "marginal_rate"]
        for k, t in tables.items():
            print(f"\n{k}:\n" + t[show].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
