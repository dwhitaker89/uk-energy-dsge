"""Tests for the Dynare macro subset."""

from __future__ import annotations

from pathlib import Path

import pytest

from climate_dsge.macro import MacroError, expand_macros
from climate_dsge.modfile import parse_mod


def test_for_loop_and_substitution() -> None:
    text = "@#define n = 3\n@#for j in 1:n\nx_@{j} = @{j*2};\n@#endfor\n"
    assert expand_macros(text).split() == ["x_1", "=", "2;", "x_2", "=", "4;", "x_3", "=", "6;"]


def test_nested_loops_and_if() -> None:
    text = (
        "@#define flag = 1\n@#for i in 1:2\n@#for j in 1:2\n@#if flag == 1 && i != j\n"
        "a@{i}@{j}\n@#else\nb\n@#endif\n@#endfor\n@#endfor\n"
    )
    assert expand_macros(text).split() == ["b", "a12", "a21", "b"]


def test_ifdef_and_ifndef_with_nesting() -> None:
    text = "@#ifndef pf\n@#define pf = 0\n@#endif\n@#if pf\nA\n@#else\n@#ifdef pf\nB\n@#endif\n@#endif\n"
    assert expand_macros(text).split() == ["B"]
    assert expand_macros(text, defines={"pf": 1}).split() == ["A"]


def test_include_is_relative_to_the_including_file(tmp_path: Path) -> None:
    (tmp_path / "inc.mod").write_text("alpha = 0.5;\n", encoding="utf-8")
    text = 'parameters alpha;\n@#include "inc.mod"\nvar y; varexo e;\nmodel(linear);\ny = alpha*y(-1) + e;\nend;\n'
    mod = parse_mod(text, base_dir=tmp_path)
    assert mod.parameters["alpha"] == 0.5


@pytest.mark.parametrize(
    "text",
    ["@#for j in 1:2\nx\n", "@#endfor\n", "@#foo bar\n", "@{undefined}\n", "@#for j in a:b\n@#endfor\n"],
)
def test_unsupported_or_malformed_macros_fail_loudly(text: str) -> None:
    with pytest.raises(MacroError):
        expand_macros(text)


def test_text_without_macros_is_unchanged() -> None:
    text = "var y;\nmodel(linear);\ny = 0.5*y(-1);\nend;\n"
    assert expand_macros(text) == text
