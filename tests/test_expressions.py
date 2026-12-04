from __future__ import annotations

import pytest

from climate_dsge.expressions import ExpressionError, evaluate, linear_form


def test_evaluates_dynare_arithmetic() -> None:
    assert evaluate("1/beta-(1-delta)", {"beta": 0.9925, "delta": 0.025}) == pytest.approx(1 / 0.9925 - 0.975)
    assert evaluate("0.081^2", {}) == pytest.approx(0.081**2)
    assert evaluate("sqrt(4)+exp(0)", {}) == pytest.approx(3.0)


def test_linear_form_collects_leads_and_lags() -> None:
    form = linear_form("(y) - (a*y(+1) + 0.5*y(-1) - x(-2)/b + e)", {"a": 0.9, "b": 4.0}, ["y", "x", "e"])
    assert form.constant == 0.0
    assert form.terms == {
        ("y", 0): 1.0,
        ("y", 1): -0.9,
        ("y", -1): -0.5,
        ("x", -2): pytest.approx(0.25),
        ("e", 0): -1.0,
    }


@pytest.mark.parametrize(
    "expr",
    ["y*x", "y/x", "y^2", "exp(y)", "unknown + y", "y(0.5)", "().__class__", "__import__('os')"],
)
def test_rejects_non_linear_unknown_or_unsafe_input(expr: str) -> None:
    with pytest.raises(ExpressionError):
        linear_form(expr, {}, ["y", "x"])


def test_python_keywords_can_be_names() -> None:
    assert evaluate("lambda*2", {"lambda": 1.5}) == 3.0
