from __future__ import annotations

import pytest

from climate_dsge.modfile import ModFileError, parse_mod, read_mod, read_parameters
from tests.conftest import BASE, MODEL

TOY = """
var y pi;
varexo e;
parameters rho kappa phi;
rho = 0.5;
kappa = rho/2;  // depends on rho
phi = 1.5;
model(linear);
y = rho*y(-1) + e;
pi = kappa*y + 0.1*pi(+1);
end;
shocks;
var e; stderr 0.2;
end;
check;
stoch_simul(irf=12) y;
"""


def test_reads_the_model_declarations() -> None:
    mod = read_mod(MODEL)
    assert (len(mod.endogenous), len(mod.exogenous), len(mod.equations)) == (354, 34, 354)
    assert {"eps_tauc", "eps_pgw", "eps_ppw"} <= set(mod.exogenous)
    assert mod.shock_variances["eps_pgw"] == pytest.approx(0.01)
    assert mod.irf_periods == 21
    assert mod.parameters["mcbar"] == pytest.approx(10 / 11)


def test_overrides_flow_through_to_dependent_parameters() -> None:
    mod = read_mod(MODEL, {"eta": 6.0})
    assert mod.parameters["mcbar"] == pytest.approx(5 / 6)


def test_parameter_file_without_a_model_block() -> None:
    p = read_parameters(BASE)
    assert p["mcbar"] == pytest.approx(10 / 11)
    assert read_parameters(BASE, {"eta": 6.0})["mcbar"] == pytest.approx(5 / 6)
    with pytest.raises(ModFileError, match="no model block"):
        read_mod(BASE)


def test_toy_model_options() -> None:
    mod = parse_mod(TOY)
    assert mod.parameters["kappa"] == 0.25
    assert mod.shock_variances == pytest.approx({"e": 0.04})
    assert (mod.irf_periods, mod.irf_variables) == (12, ("y",))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (TOY.replace("check;", "estimation(datafile=x);"), "unsupported statement"),
        (TOY.replace("model(linear);", "model;"), r"only model\(linear\)"),
        (TOY.replace("phi = 1.5;", ""), "without values"),
        (TOY.replace("stoch_simul(irf=12) y;", "stoch_simul(irf=12) z;"), "not an endogenous"),
    ],
)
def test_fails_loudly(text: str, message: str) -> None:
    with pytest.raises(ModFileError, match=message):
        parse_mod(text)


def test_unknown_override_is_an_error() -> None:
    with pytest.raises(ModFileError, match="not parameters"):
        read_mod(MODEL, {"not_a_parameter": 1.0})
