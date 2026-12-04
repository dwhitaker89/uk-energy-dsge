"""The fiscal risks of cheaper public finance (intervention 2), on the CBP model.

run_cbp.py runs cheaper finance centrally: markets look through the public lender's loans (they are matched by
assets), and expected losses sit in the lender's margin. This reruns finance.py's two risk cases on the CBP
model, with VAT steadying debt as in the central run:

- ``loan_book_counted``: markets count the loans as debt, so the gilt premium rises with the loan book (``lbk = 1``);
- ``stress``: 10% of the loan book is written off in 2035-36, news that year.

Writes ``review/finance_risks_cbp.csv``: each case's summary as run_cbp.py summarises its runs (``run_cbp.summary``),
with public debt in 2040-41 (points of GDP) and public borrowing in 2035-36 (£bn), and the central run's from
``outputs/cbp/years_central.csv`` for comparison; and ``review/finance_risks_years_cbp.csv``, the yearly paths
(the packages in ``review/packages_cbp.py`` read the loan-book case from it). About ten minutes.

    python -I models/levy-reform/review/finance_risks_cbp.py
"""

from __future__ import annotations

import functools
import importlib.util
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cbp", HERE / "run_cbp.py")
r = importlib.util.module_from_spec(spec)
sys.modules["run_cbp"] = r
spec.loader.exec_module(r)
from climate_dsge.modfile import read_mod  # noqa: E402  (run_cbp puts src on the path)

OUT = HERE / "review" / "finance_risks_cbp.csv"
YEARS_OUT = HERE / "review" / "finance_risks_years_cbp.csv"
ROUTE = "vat"
CASES = {
    "central": "Central: markets look through the loans",
    "loan_book_counted": "Markets count the public lender's loans as debt",
    "stress": "10% of the loan book written off in 2035-36",
}


def finance_case(name: str) -> pd.DataFrame:
    """run_cbp.cheaper_finance, with finance.py's scenario ``name`` in place of its central one."""
    fin = r.fin
    fin.MOD = r.MOD
    fin.read_mod = functools.partial(read_mod, defines={"gaprule": r.GAP})
    fin.FIN_REPORT = [*r.REPORT, *fin.ELECTRICITY]
    fin.CLOSURE = {
        **fin.CLOSURE,
        "sinc": 0,
        "svat": 0,
        "shr": 0,
        "sls": 0,
        **{k: v for k, v in r.ROUTES[ROUTE].switches.items() if k[0] == "s"},
    }
    inputs = r.levy.named(fin.INPUTS)
    scenario = next(s for s in fin.scenarios(inputs) if s.name == name)
    frame = fin.run_finance(scenario, pd.read_csv(fin.FINANCE_PATH), inputs)
    frame["scenario"] = f"cheaper_finance__{ROUTE}__{name}"
    for column in r.SHOCK_COLUMNS:
        frame[column] = 0.0
    return r.yearly(frame[["scenario", "quarter", *r.REPORT, *r.SHOCK_COLUMNS, "transfer"]], fin.PARAMS[name])


def row(name: str, years: pd.DataFrame) -> dict:
    y = years.set_index("fiscal_year")
    return {
        "case": name,
        "label": CASES[name],
        **r.summary(years).iloc[0].to_dict(),
        "run": f"cheaper_finance__{ROUTE}" + ("" if name == "central" else f"__{name}"),
        "debt_2040_41_pct_gdp": y.loc["2040-41", "debt_pct_gdp"],
        "psnb_2035_36_gbp_bn": y.loc["2035-36", "psnb_pct_gdp"] / 100 * r.levy.nominal_gdp("2035-36"),
    }


def main() -> None:
    shipped = pd.read_csv(r.OUT / "years_central.csv")
    central = shipped[shipped["scenario"] == f"cheaper_finance__{ROUTE}"]
    rows, paths = [row("central", central)], []
    for name in ("loan_book_counted", "stress"):
        years = finance_case(name)
        rows.append(row(name, years))
        paths.append(years)
        print(f"{name}: GDP 10 yrs {rows[-1]['gdp_10y_pct']:+.4f}%", flush=True)
    pd.DataFrame(rows).to_csv(OUT, index=False, float_format="%.6f")
    pd.concat(paths).to_csv(YEARS_OUT, index=False)
    print(f"wrote {OUT.relative_to(HERE.parents[1])} and {YEARS_OUT.relative_to(HERE.parents[1])}")


if __name__ == "__main__":
    main()
