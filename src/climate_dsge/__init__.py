"""Solve linear Dynare models in Python, and calibrate the Climate model to UK data."""

from climate_dsge.irf import compare, impulse_responses, model_irfs, read_irf_csv, write_irf_csv
from climate_dsge.modfile import ModFile, ModFileError, parse_mod, read_mod
from climate_dsge.solver import Solution, SolveError, build_system, solve, solve_mod

__version__ = "0.1.0"
__all__ = [
    "ModFile",
    "ModFileError",
    "Solution",
    "SolveError",
    "build_system",
    "compare",
    "impulse_responses",
    "model_irfs",
    "parse_mod",
    "read_irf_csv",
    "read_mod",
    "solve",
    "solve_mod",
    "write_irf_csv",
]
