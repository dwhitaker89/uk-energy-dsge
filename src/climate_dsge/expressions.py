"""Safe evaluation of Dynare expressions as constants or linear forms.

Dynare writes powers as ``^`` and leads and lags as ``x(+1)`` and ``x(-1)``. After ``^`` is
turned into ``**`` both are valid Python syntax, so expressions are parsed with :mod:`ast` and
walked here. Nothing is passed to ``eval``.

A linear form is a constant plus coefficients on ``(name, timing)`` terms, where timing is the
lead (positive) or lag (negative) of a model variable. Products and quotients of two terms
are rejected, which is how a non-linear equation is caught.
"""

from __future__ import annotations

import ast
import keyword
import math
import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field

Term = tuple[str, int]

_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "sqrt": math.sqrt,
    "abs": abs,
}
_KEYWORD_RE = re.compile(r"\b(" + "|".join(keyword.kwlist) + r")\b")


class ExpressionError(ValueError):
    """An expression could not be evaluated: unknown name, unsupported syntax or non-linearity."""


@dataclass(frozen=True)
class LinearForm:
    """``constant + sum(coefficient * term)`` for terms ``(variable, timing)``."""

    constant: float = 0.0
    terms: dict[Term, float] = field(default_factory=dict)

    def scaled(self, factor: float) -> LinearForm:
        return LinearForm(self.constant * factor, {k: v * factor for k, v in self.terms.items()})

    def plus(self, other: LinearForm, sign: float = 1.0) -> LinearForm:
        terms = dict(self.terms)
        for k, v in other.terms.items():
            terms[k] = terms.get(k, 0.0) + sign * v
        return LinearForm(self.constant + sign * other.constant, terms)


def to_python(expr: str) -> str:
    """Turn Dynare syntax into parseable Python: ``^`` to ``**``; keyword names renamed."""
    return _KEYWORD_RE.sub(r"\1__kw", expr.replace("^", "**"))


def _python_name(name: str) -> str:
    return f"{name}__kw" if keyword.iskeyword(name) else name


def _timing(node: ast.expr, source: str) -> int:
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant):
        value = node.operand.value
        if isinstance(value, int):
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value
    raise ExpressionError(f"lead or lag must be a whole number in: {source}")


class _Walker:
    def __init__(
        self,
        parameters: Mapping[str, float],
        variables: Collection[str],
        source: str,
    ) -> None:
        self.parameters = {_python_name(k): v for k, v in parameters.items()}
        self.variables = {_python_name(v): v for v in variables}
        self.source = source

    def walk(self, node: ast.expr) -> LinearForm:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            if isinstance(node.value, bool):
                raise ExpressionError(f"boolean in expression: {self.source}")
            return LinearForm(float(node.value))
        if isinstance(node, ast.Name):
            if node.id in self.parameters:
                return LinearForm(float(self.parameters[node.id]))
            if node.id in self.variables:
                return LinearForm(0.0, {(self.variables[node.id], 0): 1.0})
            name = node.id.removesuffix("__kw")
            raise ExpressionError(f"unknown name {name!r} in: {self.source}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            if len(node.args) != 1:
                raise ExpressionError(f"expected one argument to {node.func.id}: {self.source}")
            if node.func.id in self.variables:
                return LinearForm(0.0, {(self.variables[node.func.id], _timing(node.args[0], self.source)): 1.0})
            if node.func.id in _FUNCTIONS:
                arg = self.walk(node.args[0])
                if arg.terms:
                    raise ExpressionError(f"function of a model variable (non-linear): {self.source}")
                return LinearForm(_FUNCTIONS[node.func.id](arg.constant))
            raise ExpressionError(f"unknown function {node.func.id!r} in: {self.source}")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            inner = self.walk(node.operand)
            return inner if isinstance(node.op, ast.UAdd) else inner.scaled(-1.0)
        if isinstance(node, ast.BinOp):
            left, right = self.walk(node.left), self.walk(node.right)
            if isinstance(node.op, ast.Add):
                return left.plus(right)
            if isinstance(node.op, ast.Sub):
                return left.plus(right, sign=-1.0)
            if isinstance(node.op, ast.Mult):
                if left.terms and right.terms:
                    raise ExpressionError(f"product of model variables (non-linear): {self.source}")
                return right.scaled(left.constant) if not left.terms else left.scaled(right.constant)
            if isinstance(node.op, ast.Div):
                if right.terms:
                    raise ExpressionError(f"division by a model variable (non-linear): {self.source}")
                if right.constant == 0.0:
                    raise ExpressionError(f"division by zero in: {self.source}")
                return left.scaled(1.0 / right.constant)
            if isinstance(node.op, ast.Pow):
                if left.terms or right.terms:
                    raise ExpressionError(f"power of a model variable (non-linear): {self.source}")
                return LinearForm(left.constant**right.constant)
        raise ExpressionError(f"unsupported syntax {ast.unparse(node)!r} in: {self.source}")


def _parse(expr: str) -> ast.expr:
    try:
        return ast.parse(to_python(expr), mode="eval").body
    except SyntaxError as err:
        raise ExpressionError(f"cannot parse: {expr}") from err


def evaluate(expr: str, parameters: Mapping[str, float]) -> float:
    """Evaluate a parameter expression such as ``1/beta-(1-delta)``.

    Args:
        expr: Dynare expression containing numbers, parameter names and arithmetic.
        parameters: values of the parameters already defined.

    Returns:
        The value as a float.

    Raises:
        ExpressionError: on unknown names or unsupported syntax.
    """
    return _Walker(parameters, (), expr).walk(_parse(expr)).constant


def linear_form(expr: str, parameters: Mapping[str, float], variables: Collection[str]) -> LinearForm:
    """Evaluate an equation side (or ``lhs - rhs``) as a linear form in the model variables.

    Args:
        expr: Dynare expression.
        parameters: parameter values.
        variables: names of endogenous and exogenous variables.

    Returns:
        The constant and the coefficient on each ``(variable, timing)`` term.

    Raises:
        ExpressionError: on unknown names, unsupported syntax or a non-linear expression.
    """
    return _Walker(parameters, variables, expr).walk(_parse(expr))
