"""Price-level wedges for large energy price shocks.

The model is log-linear: a retail price moves by the wholesale share of the bill times the log
change in the wholesale price. For a large shock that understates the rise in pounds, because the
wholesale part of the bill grows with the price. Exogenous wedges on households' and businesses'
gas and electricity prices close the gap; the large-shock runners set each to the difference between
the price-level and log mappings of wholesale costs.

The household cap is priced from forward prices: the forward price for delivery in quarter t
observed k quarters earlier, F_k(t), is the expected wholesale price then (``fg1`` to ``fg4`` for gas,
``fe1`` to ``fe4`` for generation costs, read k quarters back) with ``fwd`` = 1, or the spot price k
quarters back with ``fwd`` = 0. The cap's wholesale cost is Ofgem's weighted average of
forward prices, in price levels, times a premium:

    cap's gas cost          pgc   = ln sum_k clw_k e^{F_k} + premg
    cap's generation cost   pgenh = ln sum_k clw_k e^{F^G_k} + preme

where F^G uses generation costs in price levels (G below). The model's linear averages differ from
these by ``nlpg`` and ``nlpe``. Bills then combine wholesale and non-wholesale costs (shifted by
``nwg``, ``nwe``, which the back-cast sets) in price levels:

    households' gas      nlgh = ln(wgh e^{pgc} + (1 - wgh) e^{nwg}) - wgh pgc - (1 - wgh) nwg
    households' power    nleh = ln(1 + weh (e^{pgenh} - 1) + (1 - weh)(e^{nwe} - 1)) - weh pgenh - (1 - weh) nwe
    businesses' gas      nlgb = ln(1 + wgb (e^{pg} - 1)) - wgb pg
    businesses' power    nleb_g = ln(1 + ab_g (e^{G} - 1)) - ab_g pgen

G is the generation cost in price levels (CfD, gas-marginal and other prices combined in levels
rather than logs) and ab_g the generation share of each firm group's bill. With ``fwd`` = 0, no
premia and no shifts these reproduce the wedges on past spot prices. Each wedge is second order, so it vanishes for
small shocks. Quantities, spending and the import bill stay linear (see methodology.md).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

WEDGES = ("nlgh", "nlgb", "nleh", "nleb_1", "nleb_2", "nleb_3", "nlpg", "nlpe")
FORWARDS_G = ("fg1", "fg2", "fg3", "fg4")
FORWARDS_E = ("fe1", "fe2", "fe3", "fe4")
NEEDED = ("pg", "pc", "mcg", "qlc", "qe", "pgen", *FORWARDS_G, *FORWARDS_E, "premg", "preme")
SHIFTS = ("nwg", "nwe")  # shocks: read from the path if given, otherwise zero
FIRMS = (1, 2, 3)
LAGS = 5


def generation_level(p: Mapping[str, float], pc: float, mcg: float, qlc: float, qe: float) -> float:
    """Log of the generation cost with its parts combined in price levels (the model's pgen in logs)."""
    wholesale = (p["omegag"] * math.exp(mcg) + (1 - p["omegag"]) * math.exp(pc)) * math.exp(-p["mo"] * (qlc - qe))
    return math.log(p["cfdt"] * math.exp(pc) + (1 - p["cfdt"]) * wholesale)


def log_average(weights: Sequence[float], logs: Sequence[float]) -> float:
    """ln sum_k w_k e^{x_k} (the weights sum to one)."""
    return math.log(sum(w * math.exp(x) for w, x in zip(weights, logs, strict=True)))


def wedges_at(p: Mapping[str, float], path: Mapping[str, Sequence[float]], t: int) -> dict[str, float]:
    """The wedges in period t (0-based) from the paths of NEEDED variables (zero before period 0)."""

    def at(v: str, k: int) -> float:
        series = path.get(v)
        return series[t - k] if series is not None and t - k >= 0 else 0.0

    def level(k: int) -> float:
        return generation_level(p, at("pc", k), at("mcg", k), at("qlc", k), at("qe", k)) if t - k >= 0 else 0.0

    fwd = p.get("fwd", 0.0)
    clw = [p[f"clw{k}"] for k in range(LAGS)]
    gap = level(0) - at("pgen", 0)  # generation cost: levels less logs, at delivery
    gas, gen_lin, gen_lev = [at("pg", 0)], [at("pgen", 0)], [level(0)]
    for k in range(1, LAGS):
        if t - k < 0:  # observed before the path starts: the steady state
            for series in (gas, gen_lin, gen_lev):
                series.append(0.0)
            continue
        expected_g, expected_e = at(FORWARDS_G[k - 1], k), at(FORWARDS_E[k - 1], k)
        gas.append(fwd * expected_g + (1 - fwd) * at("pg", k))
        gen_lin.append(fwd * expected_e + (1 - fwd) * at("pgen", k))
        gen_lev.append(fwd * (expected_e + gap) + (1 - fwd) * level(k))
    gas_lin = sum(w * x for w, x in zip(clw, gas, strict=True))
    gen_avg = sum(w * x for w, x in zip(clw, gen_lin, strict=True))
    nlpg = log_average(clw, gas) - gas_lin
    nlpe = log_average(clw, gen_lev) - gen_avg
    pgc = gas_lin + nlpg + at("premg", 0)
    pgenh = gen_avg + nlpe + at("preme", 0)
    nwg, nwe = at("nwg", 0), at("nwe", 0)
    wgh, weh = p["wgh"], p["weh"]
    out = {
        "nlgh": math.log(wgh * math.exp(pgc) + (1 - wgh) * math.exp(nwg)) - wgh * pgc - (1 - wgh) * nwg,
        "nlgb": math.log1p(p["wgb"] * math.expm1(at("pg", 0))) - p["wgb"] * at("pg", 0),
        "nleh": math.log1p(weh * math.expm1(pgenh) + (1 - weh) * math.expm1(nwe)) - weh * pgenh - (1 - weh) * nwe,
        "nlpg": nlpg,
        "nlpe": nlpe,
    }
    for g in FIRMS:
        ab = (1 - p[f"slev_{g}"]) * p["sgen"] / (1 - p["slev"])
        out[f"nleb_{g}"] = math.log1p(ab * math.expm1(level(0))) - ab * at("pgen", 0)
    return out


def wedge_paths(p: Mapping[str, float], path: Mapping[str, Sequence[float]]) -> dict[str, list[float]]:
    """The wedges in every period of a path."""
    periods = len(path["pg"])
    rows = [wedges_at(p, path, t) for t in range(periods)]
    return {w: [r[w] for r in rows] for w in WEDGES}


def measured_cpi(prices: Mapping[str, Sequence[float]], weights: Mapping[str, float], shares: Mapping[str, float],
                 pc: Sequence[float]) -> list[float]:  # fmt: skip
    """Diagnostic: log CPI relative to the numeraire, re-measured the ONS way.

    The model's CPI (``pc``) weights energy prices by its spending shares, in logs. ONS's CPI is a
    Laspeyres index of price levels with its own weights (which exclude owner-occupiers' housing).
    This swaps the energy part: pc - sum_i s_i x_i + ln(1 + sum_i w_i (e^{x_i} - 1)), for energy
    prices as paid x_i (log deviations), model shares s_i and ONS weights w_i.
    """
    out = []
    for t, base in enumerate(pc):
        model = sum(shares[i] * prices[i][t] for i in shares)
        laspeyres = math.log1p(sum(weights[i] * math.expm1(prices[i][t]) for i in weights))
        out.append(base - model + laspeyres)
    return out
