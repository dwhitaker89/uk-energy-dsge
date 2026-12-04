"""Deterministic (perfect-foresight) paths of a linear model, with rules that change on known dates.

The model is ``A_t E[y(t+1)] + B_t y(t) + C_t y(t-1) + D_t e(t) = 0``, where the matrices are those
of one regime before a switch date and another from that date on, and the exogenous path ``e(t)``
is known in full from period 1 (everything is anticipated). From the last period in which either
the regime or the exogenous path still changes, the economy follows the final regime's stable
solution ``y(t) = P y(t-1)``. Before that, the solution is found backwards:

    y(t) = P_t y(t-1) + c_t,   P_t = -(A_t P_{t+1} + B_t)^-1 C_t,
    c_t = -(A_t P_{t+1} + B_t)^-1 (D_t e(t) + A_t c_{t+1}).

This is the standard piecewise-linear method (as in OccBin with a known regime sequence). With a
single regime and a single shock in period 1 it reproduces the impulse response from
:func:`climate_dsge.solver.solve`, which the tests check.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from climate_dsge.solver import LinearSystem, Solution, solve


@dataclass(frozen=True)
class Path:
    """A deterministic path: ``values[t-1]`` is y(t) for t = 1..periods, by solution variable."""

    variables: tuple[str, ...]
    values: np.ndarray

    def series(self, name: str) -> np.ndarray:
        return self.values[:, self.variables.index(name)]


def perfect_foresight(
    before: LinearSystem,
    after: LinearSystem,
    switch: int,
    exogenous: np.ndarray,
    periods: int,
    final: Solution | None = None,
) -> Path:
    """Simulate a known exogenous path with the rules of ``before`` until ``switch`` and ``after`` from then.

    Args:
        before: the model's matrices before the switch.
        after: the matrices from period ``switch`` on (same variables and shocks as ``before``).
        switch: first period of the ``after`` regime (1 means ``after`` throughout).
        exogenous: known exogenous values, shape ``(T, number of shocks)``, for periods 1..T.
        periods: number of periods to return.
        final: the ``after`` regime's solution, if already computed.

    Returns:
        The path of every solution variable (endogenous and auxiliary) for periods 1..periods.

    Raises:
        ValueError: the two regimes do not share variables and shocks, or the inputs are malformed.
    """
    if before.variables != after.variables or before.shocks != after.shocks:
        raise ValueError("the two regimes must have the same variables and shocks")
    exogenous = np.atleast_2d(np.asarray(exogenous, dtype=float))
    if exogenous.shape[1] != len(after.shocks):
        raise ValueError(f"exogenous path has {exogenous.shape[1]} columns for {len(after.shocks)} shocks")
    if switch < 1:
        raise ValueError("switch must be 1 or later")
    final = final or solve(after)
    n = len(after.variables)
    last = max(switch - 1, exogenous.shape[0])  # last period that is not the final regime's steady path

    policies: list[np.ndarray] = [np.zeros((n, n))] * (last + 2)
    constants: list[np.ndarray] = [np.zeros(n)] * (last + 2)
    policies[last + 1] = final.p
    for t in range(last, 0, -1):
        system = before if t < switch else after
        shock = exogenous[t - 1] if t <= exogenous.shape[0] else np.zeros(len(after.shocks))
        m = system.a @ policies[t + 1] + system.b
        policies[t] = -np.linalg.solve(m, system.c)
        constants[t] = -np.linalg.solve(m, system.d @ shock + system.a @ constants[t + 1])

    values = np.empty((periods, n))
    y = np.zeros(n)
    for t in range(1, periods + 1):
        if t <= last:
            y = policies[t] @ y + constants[t]
        else:
            y = final.p @ y
        values[t - 1] = y
    return Path(after.variables, values)


def perfect_foresight_pinned(system: LinearSystem, exogenous: np.ndarray, periods: int) -> Path:
    """A known exogenous path solved as Dynare's ``perfect_foresight_solver`` does: y(0) = 0 and y(periods+1) = 0.

    Unlike :func:`perfect_foresight`, which follows the stable solution after the shocks end, this pins the
    period after the last to the steady state, so it reproduces Dynare's ``perfect_foresight_setup(periods=T)``
    exactly; with slow dynamics the two differ near (and, through expectations, before) the end point.

    Args:
        system: the model's matrices (one regime).
        exogenous: known exogenous values, shape ``(T0, number of shocks)`` with ``T0 <= periods``; zero after.
        periods: the number of simulated periods (Dynare's ``periods``).

    Returns:
        The path of every solution variable for periods 1..periods.

    Raises:
        ValueError: the exogenous path is longer than ``periods`` or has the wrong number of columns.
    """
    exogenous = np.atleast_2d(np.asarray(exogenous, dtype=float))
    if exogenous.shape[1] != len(system.shocks):
        raise ValueError(f"exogenous path has {exogenous.shape[1]} columns for {len(system.shocks)} shocks")
    if exogenous.shape[0] > periods:
        raise ValueError("the exogenous path is longer than the simulation")
    n = len(system.variables)
    shocks = np.zeros((periods, len(system.shocks)))
    shocks[: exogenous.shape[0]] = exogenous
    policies: list[np.ndarray] = [np.zeros((n, n))] * (periods + 2)
    constants: list[np.ndarray] = [np.zeros(n)] * (periods + 2)
    for t in range(periods, 0, -1):
        m = system.a @ policies[t + 1] + system.b
        policies[t] = -np.linalg.solve(m, system.c)
        constants[t] = -np.linalg.solve(m, system.d @ shocks[t - 1] + system.a @ constants[t + 1])
    values = np.empty((periods, n))
    y = np.zeros(n)
    for t in range(1, periods + 1):
        y = policies[t] @ y + constants[t]
        values[t - 1] = y
    return Path(system.variables, values)
