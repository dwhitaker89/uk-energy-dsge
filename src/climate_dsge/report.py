"""Summary panels of impulse responses in display units, used by :func:`climate_dsge.charts.irf_grid`
."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from climate_dsge.modfile import ModFile
from climate_dsge.solver import Solution


@dataclass(frozen=True)
class Panel:
    """A chart panel: model variable, title and the factor that turns model units into display units."""

    variable: str
    title: str
    scale: float


# Same order, titles and scaling as the run scripts. Most variables are log deviations (x100 = %)
# Bank Rate is quarterly (x400 = annualised percentage points); tb is a share of GDP.
PANELS = (
    Panel("ye", "GDP (%)", 100),
    Panel("c", "Consumption (%)", 100),
    Panel("pcdot4", "CPI inflation, annual (pp)", 100),
    Panel("rg", "Bank Rate, annualised (pp)", 400),
    Panel("s", "Real exchange rate (%, + = stronger)", 100),
    Panel("gas_hh", "Household gas price (%)", 100),
    Panel("pe", "Electricity price (%)", 100),
    Panel("tb", "Trade balance (% of GDP)", 100),
    Panel("h", "Employment (%)", 100),
)
# Electricity panels: prices, the macro response, and the electricity sector's own adjustment.
ELECTRICITY_PANELS = (
    Panel("pe", "Retail electricity price (%)", 100),
    Panel("pw", "Wholesale electricity price (%)", 100),
    Panel("pcdot4", "CPI inflation, annual (pp)", 100),
    Panel("rg", "Bank Rate, annualised (pp)", 400),
    Panel("ye", "GDP (%)", 100),
    Panel("c", "Consumption (%)", 100),
    Panel("klc", "Low-carbon capacity (%)", 100),
    Panel("qg", "Gas-fired generation (%)", 100),
    Panel("rente", "Low-carbon excess returns (% of GDP)", 100),
)
SHOCK_LABELS = {
    "eps_pgw": "World gas price +10%",
    "eps_ppw": "World oil price +10%",
    "eps_tauc": "Carbon tax (paper's shock)",
}


def panel_paths(
    mod: ModFile,
    solution: Solution,
    responses: dict[str, np.ndarray],
    panels: tuple[Panel, ...] = PANELS,
) -> dict[str, dict[str, np.ndarray]]:
    """Responses for each panel, in display units.

    ``gas_hh`` is the household gas price including the carbon tax: ``pg + varomegagc * tauc``.

    Returns:
        ``{shock: {panel variable: array over quarters}}``.
    """
    index = {v: i for i, v in enumerate(solution.variables)}
    out: dict[str, dict[str, np.ndarray]] = {}
    for shock, path in responses.items():
        out[shock] = {}
        for panel in panels:
            if panel.variable == "gas_hh":
                series = path[:, index["pg"]] + mod.parameters["varomegagc"] * path[:, index["tauc"]]
            else:
                series = path[:, index[panel.variable]]
            out[shock][panel.variable] = panel.scale * series
    return out


def summary_table(
    paths: dict[str, dict[str, np.ndarray]],
    quarters: tuple[int, ...] = (1, 4, 8),
    panels: tuple[Panel, ...] = PANELS,
) -> pd.DataFrame:
    """Display-unit responses in selected quarters, one row per shock and panel."""
    rows = []
    for shock, series in paths.items():
        for panel in panels:
            row: dict[str, object] = {"shock": shock, "variable": panel.variable, "label": panel.title}
            row |= {f"q{q}": float(series[panel.variable][q - 1]) for q in quarters}
            rows.append(row)
    return pd.DataFrame(rows)
