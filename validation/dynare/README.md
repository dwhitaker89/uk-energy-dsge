# Dynare reference runs

Impulse responses and perfect-foresight paths saved by `models/levy-reform/run_dynare.m`, used to check the Python
solver (`validation/check_dynare.py`, run by `python cli.py validate`; `pytest` runs it too).

| File | Run of `models/levy-reform/uk_energy_dsge.mod` | Python vs Dynare |
|---|---|---|
| `irfs_central.csv` | `-Dgaprule=1`: impulse responses, the Bank reacting to the gap from potential (the central set-up) | 32,130 values, max difference 5.0e-11 |
| `irfs_gdp_rule.csv` | `-Dgaprule=0`: impulse responses, the Bank reacting to GDP | 32,130 values, max difference 4.9e-11 |
| `pf_levies.csv` | `-Dpf=1 -Dgaprule=1`: the RO and FiT levies off bills, income tax paying as it goes, perfect foresight over 400 periods (the path in `levy_path_shocks.mod`) | 4.9e-11 against Python with Dynare's end point |
| `pf_cheaper_finance.csv` | `-Dpf=2 -Dgaprule=1`: cheaper finance's central path, perfect foresight (`finance_path_shocks.mod`, written by `run_cbp.py`) | 5.0e-11 against Python with Dynare's end point |

Run on 4 December 2026 with Dynare 6.0 and GNU Octave 8.4.0 on Ubuntu 24.04 (about 45 seconds).

Impulse responses are `shock,variable,quarter,value` (model units, 10 significant figures, quarter 1 = impact).
Perfect-foresight files are `variable,quarter,value`. Dynare pins the period after the last to the steady state,
so `check_dynare.py` compares them with `climate_dsge.foresight.perfect_foresight_pinned` on Dynare's own set-up.

To rerun: open Octave with Dynare on the path, `cd` to `models/levy-reform` and type `run_dynare`. On Linux,
`apt-get install octave dynare` puts Dynare on Octave's path. The script writes its CSVs here; then
`python cli.py validate` and `pytest` check them. Dynare's build files (`+uk_energy_dsge/`, `uk_energy_dsge/`) are
not committed.
