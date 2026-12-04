"""Command line: solve any model(linear) .mod file in Python, without Dynare.

    climate-dsge info MODEL.mod                      solution diagnostics and steady-state shares
    climate-dsge irf MODEL.mod --out irfs.csv        impulse responses, Dynare's CSV layout
    climate-dsge irf MODEL.mod --set mg_share=0      ... with parameters changed
    climate-dsge compare FIRST.csv SECOND.csv        e.g. Python against a Dynare run

(`python -m climate_dsge ...` does the same.)
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from climate_dsge.irf import compare, model_irfs, read_irf_csv, write_irf_csv
from climate_dsge.modfile import ModFileError, read_mod
from climate_dsge.solver import SolveError, solve_mod
from climate_dsge.steady_state import great_ratios

log = logging.getLogger("climate_dsge")


def _overrides(pairs: Sequence[str]) -> dict[str, float]:
    out = {}
    for pair in pairs:
        name, sep, value = pair.partition("=")
        if not sep:
            raise argparse.ArgumentTypeError(f"--set needs name=value, got {pair!r}")
        out[name.strip()] = float(value)
    return out


def cmd_info(args: argparse.Namespace) -> int:
    mod = read_mod(args.model, _overrides(args.set))
    solution = solve_mod(mod)
    info = solution.info
    print(
        f"{Path(args.model).name}: {len(mod.endogenous)} variables, {len(mod.exogenous)} shocks, "
        f"{len(mod.equations)} equations"
    )
    print(
        f"Blanchard-Kahn satisfied: {info.n_stable} stable roots for {info.n_variables} variables "
        f"(largest stable {info.largest_stable_root:.4f}, smallest unstable {info.smallest_unstable_root:.4f}); "
        f"residual {info.residual:.1e}"
    )
    if {"ybar", "cbar", "Ibar", "Govbar", "qbar", "Xbar", "psie"} <= set(mod.parameters):
        r = great_ratios(mod.parameters)
        print(
            f"Steady state, shares of GDP: consumption {r.consumption:.3f}, investment {r.investment:.3f}, "
            f"government {r.government:.3f}, exports {r.exports:.3f}"
        )
    return 0


def cmd_irf(args: argparse.Namespace) -> int:
    mod = read_mod(args.model, _overrides(args.set))
    frame = model_irfs(mod, solve_mod(mod))
    out = Path(args.out or Path(args.model).with_suffix("").name + "_irfs.csv")
    write_irf_csv(frame, out)
    print(
        f"wrote {out}: {frame['shock'].nunique()} shocks, {frame['variable'].nunique()} variables, "
        f"{frame['quarter'].max()} quarters"
    )
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    result = compare(read_irf_csv(args.first), read_irf_csv(args.second))
    print(f"{result.n_values} values compared; max difference {result.max_abs_diff:.2e} at {result.worst}")
    if result.only_in_first:
        print(f"only in {args.first}: {result.only_in_first[:10]}")
    if result.only_in_second:
        print(f"only in {args.second}: {result.only_in_second[:10]}")
    ok = result.matches(args.atol)
    print("MATCH" if ok else f"DIFFERENT (tolerance {args.atol:g})")
    return 0 if ok else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="climate-dsge", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("info", cmd_info), ("irf", cmd_irf)):
        p = sub.add_parser(name)
        p.add_argument("model", help="path to a .mod file with a model(linear) block")
        p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="override a parameter")
        p.set_defaults(fn=fn)
        if name == "irf":
            p.add_argument("--out", help="CSV to write (default: <model>_irfs.csv)")
    p = sub.add_parser("compare")
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("--atol", type=float, default=1e-8)
    p.set_defaults(fn=cmd_compare)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        return args.fn(args)
    except (ModFileError, SolveError, OSError, ValueError) as err:
        log.error("error: %s", err)
        return 2


if __name__ == "__main__":
    sys.exit(main())
