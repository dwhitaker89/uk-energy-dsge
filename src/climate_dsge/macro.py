"""A small subset of Dynare's macro processor, applied before a .mod file is parsed.

Supported, with Dynare's syntax:

- ``@#define NAME = EXPR``
- ``@#for VAR in START:END`` ... ``@#endfor`` (integer ranges, nesting allowed)
- ``@#if EXPR`` (or ``@#ifdef NAME``, ``@#ifndef NAME``) ... ``@#else`` ... ``@#endif``
- ``@#include "file.mod"`` (relative to the including file)
- ``@{EXPR}`` inside ordinary lines, replaced by the value of EXPR

Expressions may use defined names, numbers, strings, ``+ - * / //`` and comparisons (``==``,
``!=``, ``<``, ``>``, ``<=``, ``>=``), with ``&&``, ``||`` and ``!`` for logic. Anything else
raises :class:`MacroError`, so a file that relies on more of Dynare's macro language fails
loudly instead of being expanded wrongly.
"""

from __future__ import annotations

import ast
import operator
import re
from collections.abc import Mapping
from pathlib import Path

MacroValue = int | float | str | bool

_DIRECTIVE = re.compile(r"^\s*@#\s*(\w+)\s*(.*?)\s*$")
_SUBSTITUTION = re.compile(r"@\{([^{}]*)\}")
_FOR = re.compile(r"(\w+)\s+in\s+(.+?)\s*:\s*(.+)")
_MAX_INCLUDE_DEPTH = 10
_IF_KINDS = ("if", "ifdef", "ifndef")

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
_COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


class MacroError(ValueError):
    """A macro directive or expression this expander does not support, or a malformed block."""


def _to_python(expr: str) -> str:
    expr = expr.replace("&&", " and ").replace("||", " or ")
    return re.sub(r"!(?!=)", " not ", expr)


def evaluate_macro(expr: str, env: Mapping[str, MacroValue]) -> MacroValue:
    """Evaluate a macro expression against the defined names."""
    try:
        tree = ast.parse(_to_python(expr).strip(), mode="eval")
    except SyntaxError as err:
        raise MacroError(f"cannot read macro expression {expr!r}") from err

    def walk(node: ast.AST) -> MacroValue:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, str, bool)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise MacroError(f"macro name {node.id!r} is not defined")
            return env[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            return _BINARY[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not walk(node.operand)
        if isinstance(node, ast.BoolOp):
            values = [walk(v) for v in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _COMPARE:
            return _COMPARE[type(node.ops[0])](walk(node.left), walk(node.comparators[0]))
        raise MacroError(f"unsupported syntax in macro expression {expr!r}")

    return walk(tree)


def _format(value: MacroValue) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _block_end(
    lines: list[str], start: int, opener: str, closer: str, middle: str | None = None
) -> tuple[int, int | None]:
    """Index of the line that closes the block opened at ``start`` (and of a top-level ``middle``)."""
    depth, middle_at = 0, None
    for i in range(start + 1, len(lines)):
        m = _DIRECTIVE.match(lines[i])
        if not m:
            continue
        kind = m.group(1)
        if kind == opener or (closer == "endif" and kind in _IF_KINDS):
            depth += 1
        elif kind == closer:
            if depth == 0:
                return i, middle_at
            depth -= 1
        elif middle is not None and kind == middle and depth == 0:
            middle_at = i
    raise MacroError(f"@#{opener} on line {start + 1} has no matching @#{closer}")


def _expand(lines: list[str], env: dict[str, MacroValue], base_dir: Path, depth: int) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _DIRECTIVE.match(line)
        if m is None:
            out.append(_SUBSTITUTION.sub(lambda s: _format(evaluate_macro(s.group(1), env)), line))
            i += 1
            continue
        kind, rest = m.group(1), m.group(2)
        if kind == "define":
            name, equals, expr = rest.partition("=")
            if not equals or not re.fullmatch(r"\w+", name.strip()):
                raise MacroError(f"cannot read @#define {rest!r}")
            env[name.strip()] = evaluate_macro(expr, env)
            i += 1
        elif kind == "include":
            if depth >= _MAX_INCLUDE_DEPTH:
                raise MacroError("@#include nested too deeply")
            path = base_dir / rest.strip().strip("\"'")
            if not path.exists():
                raise MacroError(f"@#include file not found: {path}")
            included = path.read_text(encoding="utf-8").splitlines()
            out += _expand(included, env, path.parent, depth + 1)
            i += 1
        elif kind == "for":
            loop = _FOR.fullmatch(rest)
            if loop is None:
                raise MacroError(f"cannot read @#for {rest!r} (expected VAR in START:END)")
            end, _ = _block_end(lines, i, "for", "endfor")
            start_value, end_value = evaluate_macro(loop.group(2), env), evaluate_macro(loop.group(3), env)
            if not isinstance(start_value, int) or not isinstance(end_value, int):
                raise MacroError(f"@#for range must be integers: {rest!r}")
            for value in range(start_value, end_value + 1):
                inner = dict(env)
                inner[loop.group(1)] = value
                out += _expand(lines[i + 1 : end], inner, base_dir, depth)
            i = end + 1
        elif kind in _IF_KINDS:
            end, middle = _block_end(lines, i, kind, "endif", middle="else")
            if kind == "if":
                condition = bool(evaluate_macro(rest, env))
            else:
                condition = (rest.strip() in env) == (kind == "ifdef")
            if condition:
                body = lines[i + 1 : middle if middle is not None else end]
            else:
                body = lines[middle + 1 : end] if middle is not None else []
            out += _expand(body, env, base_dir, depth)
            i = end + 1
        else:
            raise MacroError(f"unsupported or unmatched macro directive @#{kind} on line {i + 1}")
    return out


def expand_macros(
    text: str, base_dir: str | Path | None = None, defines: Mapping[str, MacroValue] | None = None
) -> str:
    """Expand the macro directives in a .mod file's text.

    Args:
        text: contents of the .mod file.
        base_dir: folder that ``@#include`` paths are relative to (default: the working directory).
        defines: names defined before the file is read, as Dynare's ``-D`` option does.

    Returns:
        The text with every directive applied and every ``@{...}`` replaced.

    Raises:
        MacroError: unsupported directives or syntax, unknown names, unmatched blocks.
    """
    if "@" not in text:
        return text
    lines = _expand(text.splitlines(), dict(defines or {}), Path(base_dir or "."), 0)
    return "\n".join(lines) + "\n"
