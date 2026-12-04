"""Check the Python solver against the Dynare runs of uk_energy_dsge.mod saved by run_dynare.m.

Run by `python cli.py validate` and by pytest. Impulse responses are compared value by value. Each
perfect-foresight run is compared with Python solving the same set-up (the .mod's own parameters and
shock include) with Dynare's end point (period T+1 pinned to the steady state). Exit code 1 if a saved
run differs by more than its tolerance or covers different series, or if no run has been saved.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "src")]

from climate_dsge.foresight import perfect_foresight_pinned  # noqa: E402
from climate_dsge.irf import Comparison, compare, model_irfs, read_irf_csv  # noqa: E402
from climate_dsge.modfile import read_mod  # noqa: E402
from climate_dsge.solver import build_system, solve_mod  # noqa: E402

DYNARE = REPO / "validation" / "dynare"
FOLDER = REPO / "models" / "levy-reform"
MOD = FOLDER / "uk_energy_dsge.mod"
ATOL = 1e-8  # impulse responses
PF_ATOL = 1e-6  # perfect-foresight paths (Dynare's Newton solver stops at its own tolerance)
IRF_RUNS = {  # Dynare output -> the macro switches it was run with
    "irfs_central.csv": {"gaprule": 1},
    "irfs_gdp_rule.csv": {"gaprule": 0},
}
PF_RUNS = {  # Dynare output (run with -Dpf=1 or -Dpf=2) -> (switches, parameters -Dpf sets, shock include)
    "pf_levies.csv": ({"gaprule": 1}, {}, "levy_path_shocks.mod"),
    "pf_cheaper_finance.csv": ({"gaprule": 1}, {"fownf": 0.5}, "finance_path_shocks.mod"),
}


def check(csv_name: str) -> Comparison:
    """Solve the model behind a saved Dynare impulse-response run and compare the responses."""
    mod = read_mod(MOD, defines=IRF_RUNS[csv_name])
    return compare(model_irfs(mod, solve_mod(mod)), read_irf_csv(DYNARE / csv_name))


def _shock_paths(file: Path, shocks: tuple[str, ...], periods: int) -> np.ndarray:
    """The ``periods ... values`` lists of a generated shocks include, as an array (periods x shocks)."""
    out = np.zeros((periods, len(shocks)))
    text = re.sub(r"//.*", "", file.read_text())
    for m in re.finditer(r"var\s+(\w+)\s*;\s*periods\s+([^;]+);\s*values\s+([^;]+);", text):
        k = shocks.index(m.group(1))
        for span, value in zip(m.group(2).split(), m.group(3).split(), strict=True):
            first, _, last = span.partition(":")
            out[int(first) - 1 : int(last or first), k] = float(value)
    return out


def check_foresight(csv_name: str) -> float:
    """The largest gap between a Dynare perfect-foresight run and Python on the same set-up."""
    defines, overrides, include = PF_RUNS[csv_name]
    match = re.search(r"perfect_foresight_setup\(periods=(\d+)\)", MOD.read_text())
    periods = int(match.group(1)) if match else 400
    system = build_system(read_mod(MOD, overrides=overrides or None, defines=defines))
    pinned = perfect_foresight_pinned(system, _shock_paths(FOLDER / include, system.shocks, periods), periods)
    dynare = pd.read_csv(DYNARE / csv_name)
    gap = 0.0
    for variable, group in dynare.groupby("variable"):
        quarters = group["quarter"].to_numpy()
        gap = max(gap, float(abs(pinned.series(variable)[quarters - 1] - group["value"].to_numpy()).max()))
    return gap


def main() -> int:
    failed, checked = [], 0
    for name in IRF_RUNS:
        if not (DYNARE / name).exists():
            print(f"{name}: not saved yet (run run_dynare.m in Octave from models/levy-reform)")
            continue
        result = check(name)
        checked += 1
        verdict = "ok" if result.matches(ATOL) else "MISMATCH"
        print(f"{name}: {result.n_values} values, max difference {result.max_abs_diff:.1e} -> {verdict}")
        if verdict != "ok":
            failed.append(name)
    for name in PF_RUNS:
        if not (DYNARE / name).exists():
            print(f"{name}: not saved yet (run run_dynare.m in Octave from models/levy-reform)")
            continue
        gap = check_foresight(name)
        checked += 1
        verdict = "ok" if gap <= PF_ATOL else "MISMATCH"
        print(f"{name}: Dynare v Python with Dynare's end point, max difference {gap:.1e} -> {verdict}")
        if verdict != "ok":
            failed.append(name)
    print(f"{checked - len(failed)}/{checked} saved Dynare runs match the Python solver")
    return 1 if failed or checked == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
