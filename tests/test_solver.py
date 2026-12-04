from __future__ import annotations

import numpy as np
import pytest

from climate_dsge.irf import impulse_responses
from climate_dsge.modfile import parse_mod, read_mod
from climate_dsge.solver import SolveError, solve_mod
from tests.conftest import MODEL

MODELS = {"central": {"gaprule": 1}, "gdp_rule": {"gaprule": 0}}

AR1 = """
var y;
varexo e;
parameters rho;
rho = 0.8;
model(linear);
y = rho*y(-1) + e;
end;
shocks;
var e = 0.01;
end;
"""


def test_ar1_matches_closed_form() -> None:
    mod = parse_mod(AR1)
    path = impulse_responses(solve_mod(mod), mod.shock_variances, 10)["e"][:, 0]
    np.testing.assert_allclose(path, 0.1 * 0.8 ** np.arange(10), rtol=1e-12)


def test_indeterminate_model_is_rejected() -> None:
    text = AR1.replace("y = rho*y(-1) + e;", "y = 2*y(+1) + e;")
    with pytest.raises(SolveError, match="Blanchard-Kahn"):
        solve_mod(parse_mod(text))


@pytest.mark.parametrize("model", MODELS)
def test_every_model_has_a_unique_stable_solution(model: str) -> None:
    info = solve_mod(read_mod(MODEL, defines=MODELS[model])).info
    assert info.n_stable == info.n_variables
    assert info.residual < 1e-10
