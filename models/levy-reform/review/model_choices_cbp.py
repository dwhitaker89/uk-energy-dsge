"""Each headline under the model choices it rests on.

Beside each headline, its ten-year GDP effect
- under a Bank rule that reacts to GDP rather than the gap from potential;
- with half the hours response (the income tax routes);
- with markets counting the public lender's loans as debt (cheaper finance and the packages);
- with the grid catching up in 2032 (LCP Delta's accelerated build), or never, rather than in the mid-2030s (the
  network and the packages): the curtailment (``fcon``), the constraint premium (``dcon``) and the cost of delay
  (``rdel``) are held for 12 quarters or for good; the network built sooner (``dnet``) is paid for as in the central
  run.

New runs: the network's two catch-up cases, the network and storage (netted, as in the packages) under the
rule on GDP,
and the levy reform under the rule on GDP for VAT, the basic and the higher rate. The rest is read from the shipped
outputs: ``outputs/cbp/summary_central.csv``, ``review/sensitivity_runs_cbp.csv`` (cheaper finance and storage
under the rule on GDP), ``review/financing_matrix.csv`` (half the hours response), ``review/finance_risks_cbp.csv`` and
``review/packages_cbp.csv``. Packages are sums of their parts (the model is linear; ``packages_cbp.py`` checks it).
Writes ``review/model_choices_cbp.csv`` (ten-year GDP, %) and ``review/persistence_cbp.csv`` (the network's
catch-up cases in full). About ten minutes.

    python -I models/levy-reform/review/model_choices_cbp.py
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
REVIEW = HERE / "review"
OUT = REVIEW / "model_choices_cbp.csv"
PERSISTENCE = REVIEW / "persistence_cbp.csv"
PERSIST = {"catch_up_2032": (2032, "Grid catches up in 2032"), "never": (None, "Grid never catches up")}


def items() -> dict[str, r.Intervention]:
    s, _ = r.sizes()
    return {i.name: i for i in r.interventions(s)}


def network_held(year: int | None) -> pd.DataFrame:
    """The network on time if the grid would catch up in April of ``year`` (None: never)."""
    net, quarters = items()["network_on_time"], r.catch_up_quarters(year)
    shocks = {k: ((v[0], quarters) if k in ("fcon", "dcon", "rdel") else v) for k, v in net.shocks.items()}
    name = f"network_catch_up_{year or 'never'}"
    return r.yearly(*r.simulate(r.Intervention(name, "", shocks, net.overrides), "vat"))


def network_and_storage_gdp() -> float:
    """The packages' network and storage (storage's curtailed power halved), under the Bank rule on GDP."""
    i = items()
    net, sto = i["network_on_time"], i["storage"]
    shocks = {**net.shocks, **sto.shocks}
    shocks["fstor"] = (shocks["fstor"][0] * 0.5, shocks["fstor"][1])
    joint = r.Intervention("network_and_storage", "", shocks, {**net.overrides, **sto.overrides})
    return float(r.summary(r.yearly(*r.simulate(joint, "vat", 0))).iloc[0].gdp_10y_pct)


def levies_gdp(route: str) -> float:
    gap, r.GAP = r.GAP, 0
    try:
        return float(r.summary(r.yearly(*r.levy_reform(route))).iloc[0].gdp_10y_pct)
    finally:
        r.GAP = gap


def main() -> None:
    central = pd.read_csv(r.OUT / "summary_central.csv").set_index("run")["gdp_10y_pct"]
    runs = pd.read_csv(REVIEW / "sensitivity_runs_cbp.csv").set_index(["intervention", "case"])["gdp_10y"]
    fm = pd.read_csv(REVIEW / "financing_matrix.csv").set_index(["intervention", "route", "case"])["gdp_10y_pct"]
    risks = pd.read_csv(REVIEW / "finance_risks_cbp.csv").set_index("case")["gdp_10y_pct"]
    packages = pd.read_csv(REVIEW / "packages_cbp.csv").set_index("run")["gdp_10y_pct"]

    persistence, net = [], {}
    for key, (year, label) in PERSIST.items():
        row = r.summary(network_held(year)).iloc[0].to_dict()
        persistence.append({"case": key, "label": label, **row})
        net[key] = row["gdp_10y_pct"]
        print(f"network, {label}: {net[key]:+.4f}%", flush=True)
    pd.DataFrame(persistence).to_csv(PERSISTENCE, index=False, float_format="%.6f")

    joint_gdp = network_and_storage_gdp()
    lev_gdp = {route: levies_gdp(route) for route in ("vat", "income_tax", "higher_rate")}
    fin_gdp = float(runs.loc[("cheaper_finance", "gdp rule")])
    network = float(central["network_on_time__vat"])
    nan = float("nan")
    rows = [
        (
            "network_on_time__vat",
            "3 Network on time",
            network,
            float(runs.loc[("network_on_time", "gdp rule")]),
            nan,
            nan,
            net["catch_up_2032"],
            net["never"],
        ),
        (
            "cheaper_finance__vat",
            "2 Cheaper finance",
            float(central["cheaper_finance__vat"]),
            fin_gdp,
            nan,
            float(risks["loan_book_counted"]),
            nan,
            nan,
        ),
        (
            "storage__vat",
            "4 Storage",
            float(central["storage__vat"]),
            float(runs.loc[("storage", "gdp rule")]),
            nan,
            nan,
            nan,
            nan,
        ),
        (
            "levies_off_bills__vat",
            "1 Levies (VAT)",
            float(central["levies_off_bills__vat"]),
            lev_gdp["vat"],
            nan,
            nan,
            nan,
            nan,
        ),
        (
            "levies_off_bills__income_tax",
            "1 Levies (basic rate)",
            float(central["levies_off_bills__income_tax"]),
            lev_gdp["income_tax"],
            float(fm.loc[("levies_off_bills", "income_tax", "half the basic rate's exposure")]),
            nan,
            nan,
            nan,
        ),
        (
            "levies_off_bills__higher_rate",
            "1 Levies (higher rate)",
            float(central["levies_off_bills__higher_rate"]),
            lev_gdp["higher_rate"],
            float(fm.loc[("levies_off_bills", "higher_rate", "half the higher rate's exposure")]),
            nan,
            nan,
            nan,
        ),
    ]
    system = float(packages["package_system_costs"])
    every = {k: system - network + v for k, v in net.items()}
    rows.append(
        (
            "package_system_costs",
            "Package: cut what the system costs",
            system,
            fin_gdp + joint_gdp,
            nan,
            float(packages["package_system_costs__loans_counted"]),
            every["catch_up_2032"],
            every["never"],
        )
    )
    levy = float(central["levies_off_bills__vat"])
    rows.append(
        (
            "package_all",
            "Package: all four (levies paid by VAT)",
            float(packages["package_all"]),
            fin_gdp + joint_gdp + lev_gdp["vat"],
            nan,
            float(packages["package_all__loans_counted"]),
            every["catch_up_2032"] + levy,
            every["never"] + levy,
        )
    )
    columns = [
        "run",
        "label",
        "central",
        "gdp_bank_rule",
        "half_hours_response",
        "loans_counted_as_debt",
        "grid_catches_up_2032",
        "grid_never_catches_up",
    ]
    pd.DataFrame(rows, columns=columns).to_csv(OUT, index=False, float_format="%.6f")
    print(pd.DataFrame(rows, columns=columns).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
