"""The interventions together, as packages: what the suggested policies would do between them.

The model is linear, so a package is the sum of its parts, except where they overlap. The network on time and storage
claim some of the same curtailed power. In the packages storage delivers its low bound of curtailed power, 4 TWh a
year rather than 8, at the same cost, because the network on time removes much of the constrained-off power it would
otherwise absorb. Netting was agreed on 3 December 2026; its size is a judgement, as no published run nets the two.

The network on time and storage are simulated together, in one run with VAT steadying debt. Cheaper finance and the
levy reform are added from their own runs: ``outputs/cbp/years_central.csv``, and the loan-book case from
``review/finance_risks_years_cbp.csv`` (run ``finance_risks_cbp.py`` first). A check simulates the network and storage
together at full size and compares the result with the sum of their separate runs.

Packages:

- ``package_system_costs``: cheaper finance (2), the network on time (3) and storage, netted (4);
- ``package_system_costs__loans_counted``: the same, with markets counting the public lender's loans as debt;
- ``package_all``: the system-cost package plus the levies off bills, paid by VAT (1);
- ``package_all__loans_counted``.

Left out: second-order overlaps (cheaper finance would also cut the cost of financing the network a year early), and
each run keeps its own debt rule (cheaper finance's closure is finance.py's). Writes
``review/packages_cbp.csv`` (``run_cbp.summary`` for each package, plus ten-year investment, real wage and five-year
gas imports for power) and ``review/packages_years_cbp.csv``. About five minutes.

    python -I models/levy-reform/review/packages_cbp.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cbp", HERE / "run_cbp.py")
r = importlib.util.module_from_spec(spec)
sys.modules["run_cbp"] = r
spec.loader.exec_module(r)

OUT = HERE / "review" / "packages_cbp.csv"
YEARS_OUT = HERE / "review" / "packages_years_cbp.csv"
RISKS = HERE / "review" / "finance_risks_years_cbp.csv"
STORAGE_IN_PACKAGE = 0.5  # storage's curtailed power in a package: its low bound, 4 TWh, of 8 TWh alone
LABELS = {
    "package_system_costs": "Cut what the system costs: 2, 3 and 4 together",
    "package_system_costs__loans_counted": "The same, if markets count the public lender's loans as debt",
    "package_all": "All four: 2, 3 and 4, and the levies off bills paid by VAT",
    "package_all__loans_counted": "The same, if markets count the public lender's loans as debt",
    "check_network_and_storage_joint": "Check: network on time and storage at full size, one run",
    "check_network_and_storage_sum": "Check: the sum of their separate runs",
}


def network_and_storage(storage_share: float) -> pd.DataFrame:
    """The network on time and storage simulated together, storage's curtailed power scaled by ``storage_share``."""
    s, _ = r.sizes()
    items = {i.name: i for i in r.interventions(s)}
    net, sto = items["network_on_time"], items["storage"]
    shocks = {**net.shocks, **sto.shocks}
    size, quarters = shocks["fstor"]
    shocks["fstor"] = (size * storage_share, quarters)
    joint = r.Intervention(
        "network_and_storage", "Network on time and storage together", shocks, {**net.overrides, **sto.overrides}
    )
    return r.yearly(*r.simulate(joint, "vat"))


def add(name: str, *parts: pd.DataFrame) -> pd.DataFrame:
    """Sum yearly paths (the model is linear), fiscal year by fiscal year."""
    numeric = [p.drop(columns="scenario").set_index("fiscal_year").select_dtypes("number") for p in parts]
    total = numeric[0]
    for part in numeric[1:]:
        total = total.add(part, fill_value=0.0)
    total = total.reset_index()
    total.insert(0, "scenario", name)
    return total


def extras(years: pd.DataFrame) -> dict[str, float]:
    """Ten-year investment and real wage, five-year gas imports for power (a fall is negative), as in the tables."""
    y = years.set_index("fiscal_year")
    ten, five = y.loc[r.levy.FIRST_TEN].mean(numeric_only=True), y.loc[r.levy.FIRST_FIVE].mean(numeric_only=True)
    return {
        "investment_10y_pct": ten["I"],
        "real_wage_10y_pct": ten["w"],
        "gas_imports_for_power_change_5y_gbp_m": -five["gas_imports_for_power"],
    }


def main() -> None:
    shipped = pd.read_csv(r.OUT / "years_central.csv")
    risks = pd.read_csv(RISKS)

    def run(name: str) -> pd.DataFrame:
        frame = shipped if name in set(shipped["scenario"]) else risks
        return frame[frame["scenario"] == name]

    netted = network_and_storage(STORAGE_IN_PACKAGE)
    full = network_and_storage(1.0)
    finance, finance_counted = run("cheaper_finance__vat"), run("cheaper_finance__vat__loan_book_counted")
    levies = run("levies_off_bills__vat")
    packages = [
        add("package_system_costs", finance, netted),
        add("package_system_costs__loans_counted", finance_counted, netted),
        add("package_all", finance, netted, levies),
        add("package_all__loans_counted", finance_counted, netted, levies),
        add("check_network_and_storage_joint", full),
        add("check_network_and_storage_sum", run("network_on_time__vat"), run("storage__vat")),
    ]
    rows = []
    for years in packages:
        row = r.summary(years).iloc[0].to_dict()
        row["gdp_per_pound_10y_pence"] = float("nan")  # a package's GDP per £1 of one tax is not meaningful
        rows.append({"label": LABELS[row["run"]], **row, **extras(years)})
    table = pd.DataFrame(rows)
    gap = (
        table.set_index("run").loc["check_network_and_storage_joint", ["gdp_10y_pct", "consumption_10y_pct"]]
        - table.set_index("run").loc["check_network_and_storage_sum", ["gdp_10y_pct", "consumption_10y_pct"]]
    )
    print(f"linearity check, joint run less the sum of separate runs (points): {gap.abs().max():.2e}")
    table.to_csv(OUT, index=False, float_format="%.6f")
    pd.concat(packages).to_csv(YEARS_OUT, index=False)
    print(table[["run", "gdp_10y_pct", "consumption_10y_pct", "bill_2029_30_gbp", "bill_2040_41_gbp"]].round(4))


if __name__ == "__main__":
    main()
