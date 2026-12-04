"""The 2025 economy: the model with 2025's calibrated inputs, for the two calibrations run in it.

``calibrate_switching.py`` sets how fast firms switch fuels from a 10% world gas price rise in this
economy, and ``backcast_2022.py`` runs 2022's gas shock in it (with 2021's electricity mix) for
``calibrate_eii_cbp.py`` and as a reported run. ``price_shocks.py`` runs world gas and oil price shocks in it
on the central set-up. Both use the model's equations (``uk_energy_dsge.mod``) with the 2025
economy's households, firm groups, levy and finance paths and electricity demand (``economy-2025/``,
copied into a temporary folder with the model), and without the 2035 economy's supply features (no
build period, learning or curtailment payments).

Both runs leave out what the policy runs add: the Bank's rule reacts to GDP rather than the gap from
potential, energy-intensive firms keep their uncalibrated settings and overseas ownership is off
(``calibrate_eii_cbp.py`` turns it on). There is no premium on government borrowing and debt is
brought back more slowly, because these runs are about prices and quantities, not public finances.
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path
from types import ModuleType

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]


def _sibling(name: str) -> ModuleType:
    """A script in this folder, loaded under a name unique to the folder."""
    key = f"{name}__{HERE.name.replace('-', '_')}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, HERE / f"{name}.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        spec.loader.exec_module(module)
    return sys.modules[key]


fin = _sibling("finance")
levels = _sibling("levels")
levy = fin.levy

from climate_dsge.modfile import read_mod  # noqa: E402

MODEL = HERE / "uk_energy_dsge.mod"
LARGE_SHOCK = {"psib": 0.0, "phif": 0.02}  # no premium on government borrowing; debt brought back slowly
ECONOMY_2025 = HERE / "economy-2025"  # the 2025 economy's calibrated includes and electricity mix
GENERATED = ("energy_2035.mod", "decile_params.mod", "quintile_params.mod", "sector_params.mod", "levy_path_shocks.mod",
             "finance_path_shocks.mod", "mix_2030s.mod")  # fmt: skip
SUPPLY_OFF = {
    "lrate": 0.0,
    "cbill": 0.0,
    "cgen": 0.0,
}  # with ttb = 0: no build period, learning or curtailment payments
ECONOMIES = {  # name -> (label, folder of calibrated includes, overrides, defines)
    "2025": ("2025 economy", ECONOMY_2025, SUPPLY_OFF, {"ttb": 0, "gaprule": 0, "eii": 0, "owners": 0}),
}
MIX_KEYS = ("mgen", "cfdt", "omegag", "alphaku", "dg")


def read_structure(file: Path, overrides: dict[str, object], defines: dict[str, int]):  # noqa: ANN201
    """The model in ``file`` with ``overrides`` and ``defines``."""
    return read_mod(file, overrides=overrides, defines=defines)


def model_folder(economy: str, target: Path) -> Path:
    """A folder holding the model with the economy's calibrated includes."""
    _, source, _, _ = ECONOMIES[economy]
    for name in (MODEL.name, "build_lag.mod", "supply.mod", "retail.mod", "switching.mod", "cbp_household_params.mod",
                 *GENERATED):  # fmt: skip
        shutil.copy(HERE / name, target / name)
    for name in GENERATED[1:6]:
        shutil.copy(source / name, target / name)
    if (HERE / "eii_2022.mod").exists():  # the 2022 recalibration, for economies run with -Deii=1
        shutil.copy(HERE / "eii_2022.mod", target / "eii_2022.mod")
    shutil.copy(source / "electricity_2025.mod", target / "energy_2035.mod")
    mix = pd.read_csv(source / "mix_2025.csv").set_index("name")
    line = " ".join(f"{k} = {float(mix.loc[k, 'value']):.10g};" for k in MIX_KEYS)
    (target / "mix_2030s.mod").write_text(line + "\n")
    return target / MODEL.name
