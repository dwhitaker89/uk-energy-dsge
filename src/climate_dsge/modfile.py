"""Read a Dynare ``.mod`` file that contains a ``model(linear)`` block.

Supported: Dynare macro directives (``@#define``, ``@#for``, ``@#if``, ``@#include`` and ``@{...}``;
see :mod:`climate_dsge.macro`); ``var``, ``varexo`` and ``parameters`` declarations; parameter
assignments (evaluated in order, as Dynare does); one ``model(linear)`` block; a ``shocks`` block with ``var e = v;`` or
``var e; stderr s;``; and the ``irf`` option and variable list of ``stoch_simul``. Commands such
as ``check;`` and ``steady;`` are ignored. Anything else raises :class:`ModFileError`, so a file
this reader does not understand fails loudly instead of being solved wrongly.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from climate_dsge.expressions import ExpressionError, LinearForm, evaluate, linear_form
from climate_dsge.macro import MacroError, MacroValue, expand_macros

_IGNORED_COMMANDS = {"check", "steady", "resid", "model_diagnostics", "write_latex_dynamic_model"}
_DYNARE_DEFAULT_IRF = 40


class ModFileError(ValueError):
    """The .mod file uses syntax this reader does not support, or is inconsistent."""


@dataclass(frozen=True)
class Equation:
    """One model equation, as written and as a linear form ``lhs - rhs``."""

    text: str
    form: LinearForm


@dataclass(frozen=True)
class ModFile:
    """The parts of a .mod file needed to solve and simulate a linear model.

    ``parameters`` holds every assigned parameter, in assignment order, after any overrides.
    ``shock_variances`` holds the variance of each shock in the ``shocks`` block.
    ``irf_variables`` is the ``stoch_simul`` variable list (empty means all endogenous).
    """

    source: str
    endogenous: tuple[str, ...]
    exogenous: tuple[str, ...]
    parameters: dict[str, float]
    equations: tuple[Equation, ...]
    shock_variances: dict[str, float]
    irf_periods: int
    irf_variables: tuple[str, ...]


def strip_comments(text: str) -> str:
    """Remove ``/* */``, ``//`` and ``%`` comments."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"(//|%)[^\n]*", " ", text)


def _names(declaration: str) -> list[str]:
    """Names in a declaration, dropping TeX names ($...$) and attributes (long_name=...)."""
    declaration = re.sub(r"\$[^$]*\$", " ", declaration)
    declaration = re.sub(r"\([^)]*\)", " ", declaration)
    names = declaration.replace(",", " ").split()
    for name in names:
        if not re.fullmatch(r"[A-Za-z_]\w*", name):
            raise ModFileError(f"unexpected token {name!r} in a declaration")
    return names


def _split_blocks(text: str) -> tuple[str, dict[str, tuple[str, str]]]:
    """Cut out ``name(options); ... end;`` blocks; return the remaining text and the blocks."""
    blocks: dict[str, tuple[str, str]] = {}
    pattern = re.compile(
        r"\b(model|shocks|initval|endval|steady_state_model|estimated_params)\b\s*"
        r"(\([^)]*\))?\s*;(.*?)\bend\s*;",
        flags=re.S,
    )

    def cut(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in blocks:
            raise ModFileError(f"more than one {name} block")
        blocks[name] = ((match.group(2) or "").strip("() \n\t"), match.group(3))
        return f" __{name}_block__; "

    return pattern.sub(cut, text), blocks


def _parse_shocks(body: str, exogenous: tuple[str, ...], parameters: Mapping[str, float]) -> dict[str, float]:
    variances: dict[str, float] = {}
    current: str | None = None
    for raw in body.split(";"):
        statement = " ".join(raw.split())
        if not statement:
            continue
        if m := re.fullmatch(r"var\s+(\w+)\s*=\s*(.+)", statement):
            name, value = m.group(1), evaluate(m.group(2), parameters)
            current = None
        elif m := re.fullmatch(r"var\s+(\w+)", statement):
            current = m.group(1)
            continue
        elif (m := re.fullmatch(r"stderr\s+(.+)", statement)) and current is not None:
            name, value = current, evaluate(m.group(1), parameters) ** 2
            current = None
        else:
            raise ModFileError(f"unsupported statement in shocks block: {statement!r}")
        if name not in exogenous:
            raise ModFileError(f"shock {name!r} is not declared in varexo")
        variances[name] = value
    return variances


def _parse_stoch_simul(statement: str) -> tuple[int, tuple[str, ...]]:
    m = re.fullmatch(r"stoch_simul\s*(\((.*?)\))?(.*)", statement, flags=re.S)
    if m is None:
        raise ModFileError(f"cannot read: {statement!r}")
    periods = _DYNARE_DEFAULT_IRF
    for option in (m.group(2) or "").split(","):
        key, _, value = option.partition("=")
        if key.strip() == "irf":
            periods = int(value)
    return periods, tuple(_names(m.group(3)))


def parse_mod(
    text: str,
    overrides: Mapping[str, float] | None = None,
    source: str = "<text>",
    base_dir: str | Path | None = None,
    defines: Mapping[str, MacroValue] | None = None,
    require_model: bool = True,
) -> ModFile:
    """Parse the text of a .mod file.

    Args:
        text: contents of the .mod file.
        overrides: parameter values that replace the file's assignments (by name). Parameters
            computed from an overridden one are recomputed, as they would be in Dynare.
        source: label for error messages.
        base_dir: folder that ``@#include`` paths are relative to.
        defines: macro names defined before the file is read (Dynare's ``-D`` option).
        require_model: if False, a file with no model block (a parameter file) is accepted and
            returned with no equations.

    Returns:
        The parsed model.

    Raises:
        ModFileError: unsupported syntax, undeclared names or an unknown override.
    """
    overrides = dict(overrides or {})
    try:
        text = expand_macros(text, base_dir, defines)
    except MacroError as err:
        raise ModFileError(f"{source}: {err}") from err
    body, blocks = _split_blocks(strip_comments(text))
    endogenous: list[str] = []
    exogenous: list[str] = []
    declared: list[str] = []
    assignments: list[tuple[str, str]] = []
    irf_periods, irf_variables = _DYNARE_DEFAULT_IRF, ()

    for raw in body.split(";"):
        statement = " ".join(raw.split())
        if not statement or re.fullmatch(r"__\w+_block__", statement):
            continue
        keyword = statement.split()[0].split("(")[0]
        if keyword == "var":
            endogenous += _names(statement[3:])
        elif keyword == "varexo":
            exogenous += _names(statement[6:])
        elif keyword == "parameters":
            declared += _names(statement[10:])
        elif keyword == "stoch_simul":
            irf_periods, irf_variables = _parse_stoch_simul(statement)
        elif keyword in _IGNORED_COMMANDS:
            continue
        elif m := re.fullmatch(r"([A-Za-z_]\w*)\s*=\s*(.+)", statement):
            if m.group(1) not in declared:
                raise ModFileError(f"assignment to undeclared parameter {m.group(1)!r}")
            assignments.append((m.group(1), m.group(2)))
        else:
            raise ModFileError(f"unsupported statement: {statement[:80]!r}")

    unknown = set(overrides) - set(declared)
    if unknown:
        raise ModFileError(f"overrides for names that are not parameters: {sorted(unknown)}")

    parameters: dict[str, float] = {}
    for name, expr in assignments:
        try:
            parameters[name] = float(overrides[name]) if name in overrides else evaluate(expr, parameters)
        except ExpressionError as err:
            raise ModFileError(f"parameter {name}: {err}") from err
    for name, value in overrides.items():
        parameters.setdefault(name, float(value))
    missing = [p for p in declared if p not in parameters]
    if missing:
        raise ModFileError(f"parameters without values: {missing}")

    if "model" not in blocks:
        if not require_model:
            return ModFile(source, tuple(endogenous), tuple(exogenous), parameters, (), {}, irf_periods, ())
        raise ModFileError("no model block")
    options, model_body = blocks["model"]
    if options != "linear":
        raise ModFileError("only model(linear) is supported")
    variables = (*endogenous, *exogenous)
    equations = []
    for raw in model_body.split(";"):
        text_eq = " ".join(raw.split())
        if not text_eq:
            continue
        if text_eq.startswith("#") or text_eq.startswith("["):
            raise ModFileError(f"model-local variables and equation tags are not supported: {text_eq[:60]!r}")
        lhs, _, rhs = text_eq.partition("=")
        expr = f"({lhs}) - ({rhs})" if rhs else lhs
        try:
            equations.append(Equation(text_eq, linear_form(expr, parameters, variables)))
        except ExpressionError as err:
            raise ModFileError(str(err)) from err

    shocks = _parse_shocks(blocks["shocks"][1], tuple(exogenous), parameters) if "shocks" in blocks else {}
    for name in irf_variables:
        if name not in endogenous:
            raise ModFileError(f"stoch_simul lists {name!r}, which is not an endogenous variable")
    return ModFile(
        source=source,
        endogenous=tuple(endogenous),
        exogenous=tuple(exogenous),
        parameters=parameters,
        equations=tuple(equations),
        shock_variances=shocks,
        irf_periods=irf_periods,
        irf_variables=irf_variables,
    )


def read_mod(
    path: str | Path,
    overrides: Mapping[str, float] | None = None,
    defines: Mapping[str, MacroValue] | None = None,
) -> ModFile:
    """Read and parse a .mod file. See :func:`parse_mod`."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return parse_mod(text, overrides, source=str(path), base_dir=path.parent, defines=defines)


def read_parameters(
    path: str | Path,
    overrides: Mapping[str, float] | None = None,
    defines: Mapping[str, MacroValue] | None = None,
) -> dict[str, float]:
    """The parameters of a .mod file, which need not have a model block (a parameter file such as
    ``models/levy-reform/base_2025.mod``). Overrides are recomputed through, as in :func:`parse_mod`."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return parse_mod(
        text, overrides, source=str(path), base_dir=path.parent, defines=defines, require_model=False
    ).parameters
