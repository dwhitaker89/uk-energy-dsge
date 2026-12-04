"""Recalibrate industrial gas use and energy-intensive output to the 2022 evidence.

Signed off (docs/evidence-note.md, section 3, revised twice on 2 December 2026). In the 2022
back-cast (backcast_2022.py, its central variant, here on uk_energy_dsge.mod with
the Bank's rule on GDP and the recalibration switched off, so the values below are the only changes):

- industrial gas use falls 8.2% in 2022 on 2021 (Energy Trends): ``sigman``, how easily firms
  substitute between energy inputs (common to the three groups, since the target is all industry),
  is solved for (uncalibrated: 0.5).
- energy-intensive output falls 11% relative to the rest of the economy, 2021 Q1 to 2024 Q4 (the
  European mean; the UK's 27.4% is the bound): ``kplant_1``, how far energy-intensive plants close
  when energy costs squeeze their margins, is solved for. The export price elasticity ``etax_1`` goes
  kept at 3, so closures, not export demand, carry the fall.

The two are solved together: a secant on ``kplant_1`` outside, a secant on ``sigman`` inside. The
bound (the UK outturn) is solved the same way and recorded, not used.

Writes ``eii_2022.mod`` (included by uk_energy_dsge.mod unless -Deii=0) and
``outputs/cbp/eii_calibration.csv``.

    python -I models/levy-reform/calibrate_eii_cbp.py
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from types import ModuleType

import pandas as pd

HERE = Path(__file__).resolve().parent
GAS_TARGET = -8.2  # industrial gas use, 2022 on 2021 (%)
REL_TARGET = -11.0  # energy-intensive output less other output, 2021 Q1 to 2024 Q4 (pp): European mean
REL_BOUND = -27.4  # the UK outturn (bound)
ETAX_1 = 3.0  # signed off: kept at 3, so closures carry the fall
MODEL = HERE / "uk_energy_dsge.mod"
REPORTED = ("eii_output_relative", "industrial_gas_demand_2022")
INCLUDE = HERE / "eii_2022.mod"
OUT = HERE / "outputs" / "cbp"


def _sibling(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bc = _sibling("backcast_2022")
_solved = bc.solved
# the back-cast with the Bank's rule on GDP, overseas owners on and without the include being calibrated
_label, _folder, _overrides, _defines = bc.gs.ECONOMIES["2025"]
bc.gs.ECONOMIES["2025"] = (_label, _folder, _overrides, {**_defines, "gaprule": 0, "eii": 0, "owners": 1})


def _inputs() -> dict[str, object]:
    bench = bc.benchmarks()
    prices = {"sap": bc.sap_quarterly(), "brent": bc.brent_quarterly()}
    caps = bc.cap_table()
    cpi = bc.cpi_quarterly()
    return {
        "prices": prices,
        "caps": caps,
        "epg": bc.epg_discounts(caps, bench),
        "paths": bc.outturn_paths(caps, cpi),
        "weights": bc.energy_weights(),
    }


def evaluate(params: dict[str, float], inputs: dict[str, object]) -> dict[str, float]:
    """The two scorecard rows in the central back-cast with ``params`` overriding the model's values."""
    bc.solved = lambda overrides: _solved({**overrides, **params})
    frame, p = bc.run("central", inputs["prices"], inputs["caps"], inputs["epg"])
    gas = bc.log_path(inputs["prices"]["sap"], bc.q(bc.START))
    values = bc.model_values(frame, p, inputs["weights"], gas, inputs["paths"])
    return {k: float(values[k]) for k in REPORTED}


def _params(sigman: float, kplant: float) -> dict[str, float]:
    return {"sigman": sigman, **{f"sigman_{g}": sigman for g in (1, 2, 3)}, "etax_1": ETAX_1, "kplant_1": kplant}


def _secant(f: Callable[[float], float], a: float, b: float, tol: float, steps: int, floor: float) -> float:
    fa, fb = f(a), f(b)
    for _ in range(steps):
        if abs(fb) < tol:
            return b
        a, b, fa = b, max(b - fb * (b - a) / (fb - fa), floor), fb
        fb = f(b)
    raise RuntimeError("did not converge")


def calibrate(target: float, inputs: dict[str, object], log: list[dict], tol: float = 0.01) -> dict[str, float]:
    """``kplant_1`` for the relative-output target, with ``sigman`` re-solved for gas use at each step."""
    solved_sigman: dict[float, float] = {}

    def gas_gap(kplant: float) -> Callable[[float], float]:
        def f(sigman: float) -> float:
            out = evaluate(_params(sigman, kplant), inputs)
            log.append({"target": target, "sigman": sigman, "kplant_1": kplant, "etax_1": ETAX_1, **out})
            print(log[-1], flush=True)
            return out["industrial_gas_demand_2022"] - GAS_TARGET

        return f

    def rel_gap(kplant: float) -> float:
        sigman = _secant(gas_gap(kplant), 0.09, 0.11, tol, 12, 0.01)
        solved_sigman[kplant] = sigman
        return log[-1]["eii_output_relative"] - target

    kplant = _secant(rel_gap, 0.5, 1.0, tol, 12, 0.0)
    return _params(solved_sigman[kplant], kplant)


def write_include(values: dict[str, float], bound: dict[str, float]) -> None:
    lines = [
        f"// Generated by models/levy-reform/calibrate_eii_cbp.py on {date.today().isoformat()}.",
        "// Do not edit by hand. In the central 2022 back-cast, industrial gas use falls 8.2% and",
        "// energy-intensive output 11% relative to other output (European mean), through plant closures;",
        "// Export elasticity back to 3.",
        f"// The UK outturn (-27.4%) would need kplant_1 = {bound['kplant_1']:.4g} (bound, not used).",
        *(f"sigman_{g} = {values['sigman']:.10g};" for g in (1, 2, 3)),
        f"etax_1 = {values['etax_1']:.10g};",
        f"kplant_1 = {values['kplant_1']:.10g};",
    ]
    INCLUDE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    inputs = _inputs()
    log: list[dict] = []
    values = calibrate(REL_TARGET, inputs, log)
    bound = calibrate(REL_BOUND, inputs, log)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT / "eii_calibration.csv", index=False, float_format="%.6g")
    write_include(values, bound)
    print("calibrated:", values, "bound:", bound)


if __name__ == "__main__":
    main()
