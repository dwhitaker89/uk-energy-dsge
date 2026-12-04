"""Impulse responses, in the same layout as the Dynare run scripts' CSV files.

Responses are to a one-standard-deviation shock. Quarter 1 is the impact period, as in Dynare's
``oo_.irfs``. Values are in the model's own units (mostly log deviations from steady state).
The CSV layout is ``shock,variable,quarter,value``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from climate_dsge.modfile import ModFile
from climate_dsge.solver import Solution

COLUMNS = ["shock", "variable", "quarter", "value"]
KEY = ["shock", "variable", "quarter"]


def impulse_responses(solution: Solution, shock_variances: dict[str, float], periods: int) -> dict[str, np.ndarray]:
    """Responses of every model variable to each shock with a positive variance.

    Returns:
        ``{shock: array of shape (periods, number of variables)}``.
    """
    out: dict[str, np.ndarray] = {}
    for j, shock in enumerate(solution.shocks):
        variance = shock_variances.get(shock, 0.0)
        if variance <= 0.0:
            continue
        y = solution.q[:, j] * np.sqrt(variance)
        path = np.empty((periods, y.size))
        for t in range(periods):
            path[t] = y
            y = solution.p @ y
        out[shock] = path
    return out


def irf_frame(
    solution: Solution, responses: dict[str, np.ndarray], variables: tuple[str, ...] | list[str]
) -> pd.DataFrame:
    """Long table of responses for the listed variables, ordered by shock, variable and quarter."""
    index = {v: i for i, v in enumerate(solution.variables)}
    missing = [v for v in variables if v not in index]
    if missing:
        raise KeyError(f"not model variables: {missing}")
    parts = []
    for shock, path in responses.items():
        periods = path.shape[0]
        for v in variables:
            parts.append(
                pd.DataFrame(
                    {
                        "shock": shock,
                        "variable": v,
                        "quarter": np.arange(1, periods + 1),
                        "value": path[:, index[v]],
                    }
                )
            )
    return pd.concat(parts, ignore_index=True)[COLUMNS]


def model_irfs(mod: ModFile, solution: Solution) -> pd.DataFrame:
    """Responses for the ``stoch_simul`` variable list (all endogenous if it is empty), as Dynare reports them."""
    responses = impulse_responses(solution, mod.shock_variances, mod.irf_periods)
    return irf_frame(solution, responses, mod.irf_variables or mod.endogenous)


def write_irf_csv(frame: pd.DataFrame, path: str | Path) -> None:
    """Write responses as ``shock,variable,quarter,value`` (12 significant figures)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    frame[COLUMNS].to_csv(path, index=False, float_format="%.12g", lineterminator="\n")


def read_irf_csv(path: str | Path) -> pd.DataFrame:
    """Read a response CSV written by a run script or :func:`write_irf_csv`.

    Raises:
        ValueError: missing columns or duplicated (shock, variable, quarter) rows.
    """
    frame = pd.read_csv(path)
    if list(frame.columns) != COLUMNS:
        raise ValueError(f"{path}: expected columns {COLUMNS}, found {list(frame.columns)}")
    if frame.duplicated(KEY).any():
        raise ValueError(f"{path}: duplicated shock, variable and quarter rows")
    return frame


@dataclass(frozen=True)
class Comparison:
    """How closely two sets of impulse responses agree."""

    n_values: int
    max_abs_diff: float
    worst: tuple[str, str, int] | None
    only_in_first: list[tuple[str, str]]
    only_in_second: list[tuple[str, str]]

    def matches(self, atol: float = 1e-8) -> bool:
        """True if both cover the same series and every value agrees to within ``atol``."""
        return not self.only_in_first and not self.only_in_second and self.max_abs_diff <= atol


def compare(first: pd.DataFrame, second: pd.DataFrame) -> Comparison:
    """Compare two response tables on their common (shock, variable, quarter) rows."""
    merged = first.merge(second, on=KEY, how="outer", suffixes=("_1", "_2"), indicator=True)
    both = merged[merged["_merge"] == "both"]
    series = ["shock", "variable"]
    only_1 = merged.loc[merged["_merge"] == "left_only", series].drop_duplicates()
    only_2 = merged.loc[merged["_merge"] == "right_only", series].drop_duplicates()
    if both.empty:
        max_diff, worst = float("nan"), None
    else:
        diff = (both["value_1"] - both["value_2"]).abs()
        row = both.loc[diff.idxmax()]
        max_diff, worst = float(diff.max()), (str(row["shock"]), str(row["variable"]), int(row["quarter"]))
    return Comparison(
        n_values=len(both),
        max_abs_diff=max_diff,
        worst=worst,
        only_in_first=[tuple(r) for r in only_1.itertuples(index=False)],
        only_in_second=[tuple(r) for r in only_2.itertuples(index=False)],
    )
