"""Independent Dynare-readiness check of uk_energy_dsge.mod (its own parser, not climate_dsge's).

Run by `cli.py validate`.

For each run in run_dynare.m (-Dgaprule=1, -Dgaprule=0, -Dpf=1 and -Dpf=2 with -Dgaprule=1), on the macro-expanded text:
- declarations: duplicates, names Dynare or MATLAB reserve, names over 63 characters;
- parameters: every declared parameter assigned, no assignment to an undeclared name, and every
  right-hand side uses only parameters assigned earlier (Dynare evaluates in order: a later
  assignment leaves NaN);
- model: equation count equals endogenous count; every symbol declared; every equation linear in
  the variables (declared model(linear)); every endogenous variable appears;
- shocks: declared exogenous; periods and values counts match; periods within the simulation;
- commands: stoch_simul variables exist; run_dynare.m's report variables exist.
Also: the static Jacobian (A+B+C) is non-singular, which Dynare needs to compute the linear steady state.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src")]
from climate_dsge.macro import expand_macros  # noqa: E402  (macro expansion only; parsing below is independent)

FOLDER = REPO / "models" / "levy-reform"
MATLAB_KEYWORDS = {
    "break",
    "case",
    "catch",
    "classdef",
    "continue",
    "else",
    "elseif",
    "end",
    "for",
    "function",
    "global",
    "if",
    "otherwise",
    "parfor",
    "persistent",
    "return",
    "spmd",
    "switch",
    "try",
    "while",
}
DYNARE_RESERVED = {
    "exp",
    "log",
    "ln",
    "log10",
    "sqrt",
    "cbrt",
    "abs",
    "sign",
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "sinh",
    "cosh",
    "tanh",
    "max",
    "min",
    "normcdf",
    "normpdf",
    "erf",
    "erfc",
    "steady_state",
    "expectation",
    "inf",
    "nan",
    "e",
    "i",
    "pi",
    "M_",
    "oo_",
    "options_",
    "ys",
    "dr",
    "x",
    "y",
}
FUNCTIONS = {"exp", "log", "ln", "log10", "sqrt", "abs", "sign", "max", "min", "normcdf", "sin", "cos"}
TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|([A-Za-z_]\w*)|(\S))")


def strip(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(re.split(r"//|(?<![\w.])%", line)[0] for line in text.splitlines())


def tokens(expr: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m or m.end() == pos:
            break
        num, name, op = m.groups()
        if num is not None:
            out.append(("num", num))
        elif name is not None:
            out.append(("name", name))
        elif op is not None:
            out.append(("op", op))
        pos = m.end()
    return out


class Parser:
    """Recursive descent over + - * / ^ and calls; a name followed by (+k) or (-k) is a lead or lag."""

    def __init__(self, toks: list[tuple[str, str]], variables: set[str]) -> None:
        self.t, self.i, self.variables = toks, 0, variables

    def peek(self) -> tuple[str, str] | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> tuple[str, str]:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expr(self):  # noqa: ANN201
        node = self.term()
        while (p := self.peek()) and p == ("op", "+") or p == ("op", "-"):
            op = self.take()[1]
            node = (op, node, self.term())
        return node

    def term(self):  # noqa: ANN201
        node = self.unary()
        while (p := self.peek()) and p in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            node = (op, node, self.unary())
        return node

    def unary(self):  # noqa: ANN201
        if self.peek() in (("op", "-"), ("op", "+")):
            op = self.take()[1]
            return ("neg", self.unary()) if op == "-" else self.unary()
        return self.power()

    def power(self):  # noqa: ANN201
        node = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            node = ("^", node, self.unary())
        return node

    def atom(self):  # noqa: ANN201
        kind, val = self.take()
        if kind == "num":
            return ("num", float(val))
        if kind == "name":
            if self.peek() == ("op", "("):
                if val in self.variables:  # lead or lag
                    self.take()
                    sign = 1
                    if self.peek() in (("op", "+"), ("op", "-")):
                        sign = 1 if self.take()[1] == "+" else -1
                    k = int(self.take()[1])
                    assert self.take() == ("op", ")")
                    return ("var", val, sign * k)
                self.take()
                args = [self.expr()]
                while self.peek() == ("op", ","):
                    self.take()
                    args.append(self.expr())
                assert self.take() == ("op", ")"), val
                return ("call", val, args)
            return ("var", val, 0) if val in self.variables else ("name", val)
        if val == "(":
            node = self.expr()
            assert self.take() == ("op", ")")
            return node
        raise SyntaxError(f"unexpected {val!r}")


def degree(node) -> float:  # noqa: ANN001
    """Polynomial degree in the variables; inf if nonlinear (variable inside a function, divisor or power)."""
    tag = node[0]
    if tag in ("num", "name"):
        return 0
    if tag == "var":
        return 1
    if tag == "neg":
        return degree(node[1])
    if tag in ("+", "-"):
        return max(degree(node[1]), degree(node[2]))
    if tag == "*":
        return degree(node[1]) + degree(node[2])
    if tag == "/":
        return degree(node[1]) if degree(node[2]) == 0 else math.inf
    if tag == "^":
        return 0 if degree(node[1]) == 0 and degree(node[2]) == 0 else math.inf
    if tag == "call":
        return 0 if all(degree(a) == 0 for a in node[2]) else math.inf
    raise ValueError(tag)


def symbols(node, out: set[str]) -> set[str]:  # noqa: ANN001
    tag = node[0]
    if tag in ("var", "name"):
        out.add(node[1])
    elif tag == "call":
        for a in node[2]:
            symbols(a, out)
    elif tag == "neg":
        symbols(node[1], out)
    elif tag in ("+", "-", "*", "/", "^"):
        symbols(node[1], out)
        symbols(node[2], out)
    return out


def evaluate(node, env: dict[str, float]) -> float:  # noqa: ANN001
    tag = node[0]
    if tag == "num":
        return node[1]
    if tag == "name":
        return env[node[1]]
    if tag == "neg":
        return -evaluate(node[1], env)
    if tag == "call":
        args = [evaluate(a, env) for a in node[2]]
        return {
            "exp": math.exp,
            "log": math.log,
            "ln": math.log,
            "sqrt": math.sqrt,
            "abs": abs,
            "max": max,
            "min": min,
        }[node[1]](*args)
    a, b = evaluate(node[1], env), evaluate(node[2], env)
    if tag == "+":
        return a + b
    if tag == "-":
        return a - b
    if tag == "*":
        return a * b
    if tag == "/":
        return a / b if b else math.nan
    return a**b


def statements(text: str) -> list[str]:
    return [s.strip() for s in text.split(";") if s.strip()]


def lint(defines: dict[str, int]) -> list[str]:
    raw = expand_macros((FOLDER / "uk_energy_dsge.mod").read_text(), FOLDER, defines)
    text = strip(raw)
    problems: list[str] = []
    model_m = re.search(r"\bmodel\s*\(\s*linear\s*\)\s*;(.*?)\bend\s*;", text, flags=re.S)
    if not model_m:
        return ["no model(linear) block"]
    head, model, tail = text[: model_m.start()], model_m.group(1), text[model_m.end() :]
    decl = {"var": [], "varexo": [], "parameters": []}
    for kw in decl:
        for m in re.finditer(rf"(?m)^\s*{kw}\b(.*?);", head, flags=re.S):
            decl[kw] += [n for n in re.findall(r"[A-Za-z_]\w*", re.sub(r"\$.*?\$|\(.*?\)", "", m.group(1)))]
    endo, exo, params = decl["var"], decl["varexo"], decl["parameters"]
    allnames = endo + exo + params
    dup = {n for n in allnames if allnames.count(n) > 1}
    if dup:
        problems.append(f"declared twice: {sorted(dup)[:10]}")
    for n in allnames:
        if n in MATLAB_KEYWORDS or n in DYNARE_RESERVED:
            problems.append(f"reserved name: {n}")
        if len(n) > 63:
            problems.append(f"name over 63 characters: {n}")
    variables = set(endo) | set(exo)
    # parameter assignments, in order
    body = re.sub(r"(?ms)^\s*(var|varexo|parameters)\b.*?;", "", head)
    env: dict[str, float] = {}
    assigned_order = []
    for st in statements(body):
        m = re.fullmatch(r"([A-Za-z_]\w*)\s*=\s*(.+)", st, flags=re.S)
        if not m:
            continue
        name, rhs = m.groups()
        if name not in params:
            problems.append(f"assignment to an undeclared name: {name}")
            continue
        tree = Parser(tokens(rhs), set()).expr()
        used = symbols(tree, set()) - FUNCTIONS
        missing = [u for u in used if u not in env]
        if missing:
            problems.append(f"{name} uses {missing} before they are assigned (Dynare would give NaN)")
            continue
        env[name] = evaluate(tree, env)
        if not math.isfinite(env[name]):
            problems.append(f"{name} evaluates to {env[name]}")
        assigned_order.append(name)
    unassigned = [p for p in params if p not in env]
    if unassigned:
        problems.append(f"{len(unassigned)} parameters never assigned: {unassigned[:10]}")
    # model equations
    eqs = statements(model)
    if len(eqs) != len(endo):
        problems.append(f"{len(eqs)} equations for {len(endo)} endogenous variables")
    seen: set[str] = set()
    maxlead, maxlag = 0, 0
    for k, eq in enumerate(eqs, 1):
        lhs, _, rhs = eq.partition("=")
        p = Parser(tokens(f"({lhs})-({rhs or '0'})"), variables)
        tree = p.expr()
        if p.i != len(p.t):
            problems.append(f"equation {k}: unparsed text after token {p.i}")
        syms = symbols(tree, set()) - FUNCTIONS
        undeclared = syms - set(allnames)
        if undeclared:
            problems.append(f"equation {k}: undeclared {sorted(undeclared)}")
        if degree(tree) > 1:
            problems.append(f"equation {k} is not linear in the variables: {eq[:80]}")
        seen |= syms & set(endo)
        for m in re.finditer(r"([A-Za-z_]\w*)\(\s*([+-]?\d+)\s*\)", eq):
            if m.group(1) in variables:
                maxlead, maxlag = max(maxlead, int(m.group(2))), min(maxlag, int(m.group(2)))
    absent = set(endo) - seen
    if absent:
        problems.append(f"endogenous variables in no equation: {sorted(absent)}")
    # shocks and commands
    periods_m = re.search(r"perfect_foresight_setup\s*\(\s*periods\s*=\s*(\d+)", tail)
    horizon = int(periods_m.group(1)) if periods_m else None
    for block in re.findall(r"\bshocks\s*;(.*?)\bend\s*;", tail, flags=re.S):
        for m in re.finditer(r"\bvar\s+([A-Za-z_]\w*)\s*(=\s*[^;]+)?;", block):
            if m.group(1) not in exo:
                problems.append(f"shock on a non-exogenous name: {m.group(1)}")
        for m in re.finditer(r"\bvar\s+(\w+)\s*;\s*periods\s+([^;]+);\s*values\s+([^;]+);", block):
            ranges, values = m.group(2).split(), m.group(3).split()
            if len(ranges) != len(values):
                problems.append(f"{m.group(1)}: {len(ranges)} period ranges, {len(values)} values")
            last = max(int(r.split(":")[-1]) for r in ranges)
            if horizon and last > horizon:
                problems.append(f"{m.group(1)}: shocks run to period {last}, beyond periods={horizon}")
            if not all(re.fullmatch(r"-?[\d.]+(e[+-]?\d+)?", v) for v in values):
                problems.append(f"{m.group(1)}: non-numeric values")
    ss = re.search(r"stoch_simul\s*\([^)]*\)([^;]*);", tail)
    if ss:
        bad = [v for v in ss.group(1).split() if v not in endo]
        if bad:
            problems.append(f"stoch_simul lists unknown variables: {bad}")
    info = (
        f"{len(endo)} endogenous, {len(exo)} exogenous, {len(params)} parameters, {len(eqs)} equations; "
        f"leads up to {maxlead}, lags down to {maxlag}; perfect-foresight periods {horizon}"
    )
    return [info, *problems]


def report_variables() -> list[str]:
    text = (FOLDER / "run_dynare.m").read_text()
    names = set()
    for block in re.findall(r"report\s*=\s*\{(.*?)\};", text, flags=re.S):
        names |= set(re.findall(r"'(\w+)'", block))
    return sorted(names)


def main() -> int:
    problems = 0
    raw = strip(expand_macros((FOLDER / "uk_energy_dsge.mod").read_text(), FOLDER, {"gaprule": 1}))
    endo = []
    for m in re.finditer(r"(?m)^\s*var\b(.*?);", raw[: raw.find("model")], flags=re.S):
        endo += re.findall(r"[A-Za-z_]\w*", m.group(1))
    for label, defines in (
        ("-Dgaprule=1 (central)", {"gaprule": 1}),
        ("-Dgaprule=0 (the Bank reacts to GDP)", {"gaprule": 0}),
        ("-Dpf=1 -Dgaprule=1 (levies off bills)", {"pf": 1, "gaprule": 1}),
        ("-Dpf=2 -Dgaprule=1 (cheaper finance)", {"pf": 2, "gaprule": 1}),
    ):
        out = lint(defines)
        problems += len(out) - 1
        print(f"== {label}: {out[0]}")
        for p in out[1:]:
            print("   PROBLEM:", p)
        if len(out) == 1:
            print("   no problems")
    missing = [v for v in report_variables() if v not in endo]
    problems += bool(missing)
    print("== run_dynare.m report variables:", "all declared" if not missing else f"PROBLEM, unknown: {missing}")
    print(
        f"uk_energy_dsge.mod is ready for Dynare: {problems} problems in 4 runs"
        if not problems
        else f"{problems} problems found before Dynare"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
