"""Steady-state ratios of the Climate model, from the values computed in the .mod parameter block.

The .mod files compute the steady state in their parameter block (``qbar``, ``Ibar``, ``Xbar``,
``ybar`` and so on, with ``cbar = 1``). These helpers read those values and solve the same
equations in closed form for the government spending ratio that hits a target share of GDP.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class GreatRatios:
    """Shares of steady-state GDP (``ybar = cbar + Ibar + Govbar * qbar``)."""

    consumption: float
    investment: float
    government: float
    exports: float
    goods_market_residual: float


def great_ratios(parameters: Mapping[str, float]) -> GreatRatios:
    """Consumption, investment, government and export shares of GDP, and a goods-market check.

    The residual is ``qbar - ((1 - psie) cbar + Ibar + Govbar qbar + Xbar)`` and should be zero.
    """
    p = parameters
    y = p["ybar"]
    residual = p["qbar"] - ((1 - p["psie"]) * p["cbar"] + p["Ibar"] + p["Govbar"] * p["qbar"] + p["Xbar"])
    return GreatRatios(
        consumption=p["cbar"] / y,
        investment=p["Ibar"] / y,
        government=p["Govbar"] * p["qbar"] / y,
        exports=p["Xbar"] / y,
        goods_market_residual=residual,
    )


def govbar_for_government_share(parameters: Mapping[str, float], target: float) -> float:
    """``Govbar`` (government spending as a share of non-energy output) that gives ``target``.

    Solves the base steady state in closed form. ``mcbar`` (firms' real
    marginal cost, ``(eta - 1) / eta`` with a markup) is taken from ``parameters`` and defaults to 1,
    which is the case with no markup.

    Args:
        parameters: beta, delta, psie, psip, psig, psinp, psing, alphaq, alphakq, alphab,
            alphaku, alphahu, mg_share, mo_share and optionally mcbar, and the wholesale
            shares of households' and businesses' gas bills ``wgh`` and ``wgb``, which value gas
            imports (default 1: imports valued at the whole bill).
        target: government consumption as a share of GDP.

    Returns:
        The value of Govbar (unrounded).
    """
    p = parameters
    mc = p.get("mcbar", 1.0)
    rk = 1 / p["beta"] - (1 - p["delta"])
    household_electricity = 1 - p["psip"] - p["psig"]
    firm_electricity = 1 - p["psinp"] - p["psing"]
    gas_in_electricity = 1 - p["alphaku"] - p["alphahu"]
    a = p["delta"] * p["alphaku"] * p["psie"] * household_electricity / rk
    b = mc * p["delta"] * ((1 - p["alphaq"]) * p["alphakq"] + p["alphaku"] * p["alphaq"] * firm_electricity) / rk
    a0 = (
        1
        - p["psie"]
        + a
        + p["mg_share"] * p["psie"] * (p.get("wgh", 1.0) * p["psig"] + gas_in_electricity * household_electricity)
        + p["mo_share"] * p["psie"] * p["psip"]
    )
    a1 = b + mc * (
        (1 - p["alphaq"]) * p["alphab"]
        + p["mg_share"] * p["alphaq"] * (p.get("wgb", 1.0) * p["psing"] + gas_in_electricity * firm_electricity)
        + p["mo_share"] * p["alphaq"] * p["psinp"]
    )
    qbar = (a0 + target * (1 + a) / (1 - target)) / ((1 - a1) - target * b / (1 - target))
    return (1 - a1) - a0 / qbar
