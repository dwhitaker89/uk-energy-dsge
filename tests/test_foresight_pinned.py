"""perfect_foresight_pinned reproduces Dynare's perfect-foresight end point (y(T+1) = 0).

The checks: every period's equations hold with the end point pinned; with a long horizon the path
matches the stable-path solution in early periods; with a short one the end point pulls it away.
"""

from __future__ import annotations

import numpy as np

from climate_dsge.foresight import perfect_foresight, perfect_foresight_pinned
from climate_dsge.modfile import parse_mod
from climate_dsge.solver import build_system, solve

MODEL = """
var y x;
varexo e;
parameters rho beta;
rho = 0.98;
beta = 0.95;
model(linear);
y = rho*y(-1) + e;
x = beta*x(+1) + y;
end;
shocks;
var e = 0.01;
end;
"""


def system_and_solution():  # noqa: ANN201
    system = build_system(parse_mod(MODEL))
    return system, solve(system)


def test_every_equation_holds_with_the_end_point_pinned() -> None:
    system, _ = system_and_solution()
    shocks = np.zeros((3, 1))
    shocks[0, 0] = 0.1
    path = perfect_foresight_pinned(system, shocks, 40).values
    padded = np.vstack([np.zeros((1, path.shape[1])), path, np.zeros((1, path.shape[1]))])
    for t in range(1, 41):
        e = shocks[t - 1] if t <= 3 else np.zeros(1)
        residual = system.a @ padded[t + 1] + system.b @ padded[t] + system.c @ padded[t - 1] + system.d @ e
        assert np.abs(residual).max() < 1e-12, t


def test_a_long_horizon_matches_the_stable_path_early_on() -> None:
    system, solution = system_and_solution()
    shocks = np.array([[0.1]])
    pinned = perfect_foresight_pinned(system, shocks, 1200).values
    exact = perfect_foresight(system, system, 1, shocks, 1200, solution).values
    assert np.abs(pinned[:100] - exact[:100]).max() < 1e-12


def test_a_short_horizon_is_pulled_by_the_end_point() -> None:
    system, solution = system_and_solution()
    shocks = np.array([[0.1]])
    pinned = perfect_foresight_pinned(system, shocks, 30).values
    exact = perfect_foresight(system, system, 1, shocks, 30, solution).values
    assert np.abs(pinned[-1] - exact[-1]).max() > 1e-3
