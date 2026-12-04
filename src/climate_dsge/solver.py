"""Solve a linear rational-expectations model by ordered QZ (generalised Schur) decomposition.

The model is ``A E[y(t+1)] + B y(t) + C y(t-1) + D e(t) = 0``. Lags longer than one period are
handled with auxiliary variables, as Dynare does. The solution is ``y(t) = P y(t-1) + Q e(t)``.
Stable roots are those with modulus below ``qz_criterium`` (Dynare's default, 1.000001), and the
Blanchard-Kahn condition is that there are exactly as many stable roots as variables.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import linalg

from climate_dsge.modfile import ModFile

QZ_CRITERIUM = 1.000001


class SolveError(RuntimeError):
    """The model has no unique stable solution (Blanchard-Kahn condition fails)."""


@dataclass(frozen=True)
class LinearSystem:
    """Matrices of ``A E[y(t+1)] + B y(t) + C y(t-1) + D e(t) = 0``."""

    variables: tuple[str, ...]
    shocks: tuple[str, ...]
    a: np.ndarray
    b: np.ndarray
    c: np.ndarray
    d: np.ndarray


@dataclass(frozen=True)
class SolveInfo:
    """Diagnostics from the QZ step."""

    n_variables: int
    n_stable: int
    n_unstable: int
    n_forward_looking: int
    residual: float
    largest_stable_root: float
    smallest_unstable_root: float


@dataclass(frozen=True)
class Solution:
    """``y(t) = P y(t-1) + Q e(t)`` over ``variables`` (endogenous, then auxiliary lags)."""

    variables: tuple[str, ...]
    shocks: tuple[str, ...]
    p: np.ndarray
    q: np.ndarray
    info: SolveInfo


def _aux_name(variable: str, lag: int) -> str:
    return f"AUX_LAG_{variable}_{lag}"


def build_system(mod: ModFile) -> LinearSystem:
    """Turn the parsed equations into the matrices A, B, C and D.

    Raises:
        ValueError: leads beyond one period, shocks with leads or lags, a constant term, or
            a different number of equations and variables.
    """
    endogenous, shocks = list(mod.endogenous), list(mod.exogenous)
    max_lag = dict.fromkeys(endogenous, 0)
    for eq in mod.equations:
        for (name, timing), coef in eq.form.terms.items():
            if coef == 0.0:
                continue
            if name in mod.exogenous and timing != 0:
                raise ValueError(f"shocks with leads or lags are not supported: {eq.text}")
            if timing > 1:
                raise ValueError(f"leads beyond t+1 are not supported: {eq.text}")
            if name in max_lag and timing < 0:
                max_lag[name] = max(max_lag[name], -timing)
        if abs(eq.form.constant) > 1e-12:
            raise ValueError(f"equation has a constant term (model must be in deviations): {eq.text}")

    variables = list(endogenous)
    aux_rows: list[dict[tuple[str, int], float]] = []
    for name, lag in max_lag.items():
        for j in range(1, lag):
            variables.append(_aux_name(name, j))
            previous = (name, -1) if j == 1 else (_aux_name(name, j - 1), -1)
            aux_rows.append({(_aux_name(name, j), 0): 1.0, previous: -1.0})

    rows = [dict(eq.form.terms) for eq in mod.equations] + aux_rows
    n, n_shocks = len(variables), len(shocks)
    if len(rows) != n:
        raise ValueError(f"{len(rows)} equations for {n} variables")
    index = {v: i for i, v in enumerate(variables)}
    shock_index = {s: j for j, s in enumerate(shocks)}
    a, b, c = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    d = np.zeros((n, n_shocks))
    for i, row in enumerate(rows):
        for (name, timing), coef in row.items():
            if coef == 0.0:  # a lag whose coefficient is zero has no auxiliary variable (see max_lag above)
                continue
            if name in shock_index:
                d[i, shock_index[name]] += coef
            elif timing == 1:
                a[i, index[name]] += coef
            elif timing == 0:
                b[i, index[name]] += coef
            elif timing == -1:
                c[i, index[name]] += coef
            else:  # lag of two or more: the previous period's auxiliary variable
                c[i, index[_aux_name(name, -timing - 1)]] += coef
    return LinearSystem(tuple(variables), tuple(shocks), a, b, c, d)


def solve(system: LinearSystem, qz_criterium: float = QZ_CRITERIUM) -> Solution:
    """Solve the system for the stable policy function.

    Raises:
        SolveError: if the Blanchard-Kahn condition fails.
    """
    a, b, c, d = system.a, system.b, system.c, system.d
    n = a.shape[0]
    eye, zero = np.eye(n), np.zeros((n, n))
    # State x(t) = [y(t-1); y(t)]: lhs x(t+1) = rhs x(t)
    lhs = np.block([[eye, zero], [zero, a]])
    rhs = np.block([[zero, eye], [-c, -b]])

    def is_stable(alpha: np.ndarray, beta: np.ndarray) -> np.ndarray:
        return np.abs(alpha) < qz_criterium * np.abs(beta)

    _, _, alpha, beta, _, z = linalg.ordqz(rhs, lhs, sort=is_stable, output="complex")
    stable = is_stable(alpha, beta)
    n_stable = int(stable.sum())
    finite = np.abs(beta) > 1e-12
    moduli = np.sort(np.abs(alpha[finite] / beta[finite]))
    stable_moduli, unstable_moduli = moduli[moduli < qz_criterium], moduli[moduli >= qz_criterium]
    n_forward = int(np.any(np.abs(a) > 0, axis=0).sum())
    if n_stable != n:
        raise SolveError(
            f"Blanchard-Kahn condition fails: {n_stable} stable roots for {n} variables "
            f"({2 * n - n_stable} unstable; {n_forward} forward-looking variables)"
        )
    p = np.real(z[n:, :n] @ np.linalg.inv(z[:n, :n]))
    q = -np.linalg.solve(a @ p + b, d)
    info = SolveInfo(
        n_variables=n,
        n_stable=n_stable,
        n_unstable=2 * n - n_stable,
        n_forward_looking=n_forward,
        residual=float(np.max(np.abs(a @ p @ p + b @ p + c))),
        largest_stable_root=float(stable_moduli.max()) if stable_moduli.size else 0.0,
        smallest_unstable_root=float(unstable_moduli.min()) if unstable_moduli.size else float("inf"),
    )
    return Solution(system.variables, system.shocks, p, q, info)


def solve_mod(mod: ModFile, qz_criterium: float = QZ_CRITERIUM) -> Solution:
    """Build and solve the model in a parsed .mod file."""
    return solve(build_system(mod), qz_criterium)
