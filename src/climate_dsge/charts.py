"""Small-multiple charts of impulse responses, matching the panels of the Dynare run scripts.

These are internal sense-check charts, not branded outputs. They use the house neutral colours
(navy text, no tick marks, a grey zero line) with the default matplotlib font.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from climate_dsge.report import PANELS, SHOCK_LABELS, Panel

NAVY = "#001d3b"
BASELINE = "#b3b3b3"
SERIES = (
    {"color": "#4d26f5", "linestyle": "-"},  # electric indigo
    {"color": "#3f598a", "linestyle": "--"},  # denim
    {"color": "#9ca7c3", "linestyle": ":"},  # midnight, light
)


def irf_grid(
    paths: dict[str, dict[str, np.ndarray]],
    shocks: Sequence[str],
    title: str,
    path: str | Path,
    panels: tuple[Panel, ...] = PANELS,
    labels: dict[str, str] | None = None,
) -> None:
    """Draw a 3 x 3 grid of responses (one line per series) and save it as a PNG.

    Args:
        paths: display-unit responses from :func:`climate_dsge.report.panel_paths`, keyed by series
            (shocks, or scenarios of one shock).
        shocks: the series to draw, at most three.
        title: chart title, shown top left.
        path: where to write the PNG.
        panels: the nine panels to draw.
        labels: legend labels by series (default: the shock labels).
    """
    labels = SHOCK_LABELS if labels is None else labels
    if not 1 <= len(shocks) <= len(SERIES):
        raise ValueError(f"draw between 1 and {len(SERIES)} shocks")
    fig = Figure(figsize=(11.5, 8.2), dpi=150, layout="constrained")
    axes = fig.subplots(3, 3, sharex=True)
    periods = len(next(iter(paths[shocks[0]].values())))
    quarters = np.arange(1, periods + 1)
    for ax, panel in zip(axes.flat, panels, strict=True):
        ax.axhline(0, color=BASELINE, linewidth=0.8)
        for shock, style in zip(shocks, SERIES, strict=False):
            ax.plot(quarters, paths[shock][panel.variable], linewidth=1.8, **style)
        ax.set_title(panel.title, loc="left", fontsize=10, color=NAVY)
        ax.set_xlim(1, periods)
        ax.set_xticks([1, *range(4, periods + 1, 4)])
        ax.tick_params(length=0, labelsize=8, labelcolor=NAVY)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(BASELINE)
    for ax in axes[-1]:
        ax.set_xlabel("Quarter", fontsize=9, color=NAVY)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=NAVY)
    if len(shocks) > 1:
        handles = [Line2D([], [], linewidth=1.8, **style) for style in SERIES[: len(shocks)]]
        fig.legend(
            handles,
            [labels.get(s, s) for s in shocks],
            loc="outside lower center",
            ncols=len(shocks),
            frameon=False,
            fontsize=9,
            labelcolor=NAVY,
        )
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
