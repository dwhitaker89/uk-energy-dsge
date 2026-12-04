"""Ranges and drivers for each CBP intervention's ten-year GDP and consumption effects.

Reads review/sensitivity_runs_cbp.csv (from sensitivity_cbp.py), review/persistence_cbp.csv (from
model_choices_cbp.py: the network on time if the grid would catch up in 2032, or never, rather than in the
mid-2030s) and outputs/cbp/summary_central.csv. Drivers
within their signed-off bounds are combined as independent: low is central minus the root-sum-square of the
downward swings, high is central plus that of the upward swings. Structural choices (the Bank rule on GDP, no 2022
recalibration, no plant closures) are shown separately, not combined. Writes review/ranges_cbp.csv and
review/drivers_cbp.csv."""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
CENTRAL = {
    "network_on_time": "network_on_time__vat",
    "storage": "storage__vat",
    "levies_off_bills": "levies_off_bills__vat",
    "cheaper_finance": "cheaper_finance__vat",
}
STRUCTURAL = ("gdp rule", "no closures", "no 2022 recalibration", "network charges per unit")
# Curtailment avoided by the network on time, TWh a year (cbp_sizes.csv, fcon = 0.0176 of 388 TWh), from NESO's
# runs of each of the six key projects not delivered by 2030 (Annex 2, Tables 1 and 2). Central (3 December, after the
# follow-up to the source check): a uniform one-year slip on NESO's convention that a project counts for the year it is
# delivered, so the projects due in 2030 (Norwich to Tilbury, Sealink, Eastern Green Link 1) miss 2030:
# (2.04 + 1.65) / 2 points x 369 TWh = 6.8 TWh. Low: every project commissions at the end of its year, so the two due in
# 2029 miss 2030 instead, 1.70 points in both pathways x 369 = 6.28 TWh. High: all six miss 2030, as for longer slips,
# (4.14 + 3.85) / 2 x 369 = 14.76 TWh
FCON_TWH, FCON_LOW, FCON_HIGH = 0.0176 * 388, 6.28, 14.76


def swings_for(
    iv: str, r: pd.DataFrame, key: str, c0: float, catch_up: tuple[float, float] | None = None
) -> dict[str, tuple[float, float]]:
    """Each driver's (low-bound, high-bound) result as a level."""

    def comp(name: str) -> float:
        return r.loc[f"component {name}", key]

    sw: dict[str, tuple[float, float]] = {}
    if iv == "network_on_time":
        volume = comp("fcon") + comp("dcon")  # the replacement power's premium scales with the volume
        sw["Curtailment avoided (6 to 15 TWh)"] = (
            c0 - (1 - FCON_LOW / FCON_TWH) * volume,
            c0 + (FCON_HIGH / FCON_TWH - 1) * volume,
        )
        sw["Constraint premium (15% to 45%)"] = (c0 - 0.5 * comp("dcon"), c0 + 0.5 * comp("dcon"))
        sw["Cost of delay (0% to 8.2%)"] = (c0 - comp("rdel"), c0 + comp("rdel"))
        sw["Network financing on bills (half to five times)"] = (c0 - 0.5 * comp("dnet"), c0 + 4 * comp("dnet"))
        sw["Generators overseas (60% to 90%)"] = (r.loc["fown=0.6", key], r.loc["fown=0.9", key])
        sw["Network owners overseas (40% to 80%)"] = (r.loc["fownn=0.4", key], r.loc["fownn=0.8", key])
        if catch_up is not None:  # The grid catches up in 2032 (low) or never (high)
            sw["Grid catches up (2032 to never)"] = catch_up
    if iv == "storage":
        f06, f1 = r.loc["component dstor (fstorf 0.6)", key], r.loc["component dstor (fstorf 1)", key]
        sw["Curtailed power delivered (4 to 12 TWh)"] = (c0 - 0.5 * comp("fstor"), c0 + 0.5 * comp("fstor"))
        sw["Storage cost (£70k to £100k/MW)"] = (c0, c0 + (1.4 / 0.98 - 1) * f06)
        sw["Storage costs abroad (40% to 100%)"] = (c0 - 0.5 * (f1 - f06), c0 + (f1 - f06))
        sw["Generators overseas (60% to 90%)"] = (r.loc["fown=0.6", key], r.loc["fown=0.9", key])
    if iv == "levies_off_bills":
        sw["Generators overseas (60% to 90%)"] = (r.loc["fown=0.6", key], r.loc["fown=0.9", key])
    if iv == "cheaper_finance":
        sw["Cost of capital cut (0.25pp to 1pp)"] = (r.loc["cut 0.25pp", key], r.loc["cut 1pp", key])
        sw["Share of the saving that is a real resource saving (none to all)"] = (
            r.loc["none of the saving real", key],
            r.loc["all of the saving real", key],
        )
        sw["Capacity response (half to double)"] = (
            r.loc["capacity responds half as much", key],
            r.loc["capacity responds twice as much", key],
        )
    if iv != "cheaper_finance":
        sw["Plant closures (European mean to UK outturn)"] = (c0, r.loc["closures at UK bound", key])
    return sw


def main() -> None:
    runs = pd.read_csv(HERE / "review" / "sensitivity_runs_cbp.csv")
    s = pd.read_csv(HERE / "outputs" / "cbp" / "summary_central.csv").set_index("run")
    persist = pd.read_csv(HERE / "review" / "persistence_cbp.csv").set_index("case")
    out, tornado = [], []
    for iv, run in CENTRAL.items():
        r = runs[runs.intervention == iv].set_index("case")
        for m, col in (("gdp", "gdp_10y_pct"), ("c", "consumption_10y_pct")):
            c0 = s.loc[run, col]
            key = f"{m}_10y"
            catch_up = (
                (persist.loc["catch_up_2032", col], persist.loc["never", col]) if iv == "network_on_time" else None
            )
            sw = swings_for(iv, r, key, c0, catch_up)
            down = np.sqrt(sum(min(a - c0, b - c0, 0) ** 2 for a, b in sw.values()))
            up = np.sqrt(sum(max(a - c0, b - c0, 0) ** 2 for a, b in sw.values()))
            structural = {f"if {k}": r.loc[k, key] for k in STRUCTURAL if k in r.index}
            out.append(
                {"intervention": iv, "measure": m, "central": c0, "low": c0 - down, "high": c0 + up, **structural}
            )
            for d, (a, b) in sw.items():
                tornado.append(
                    {
                        "intervention": iv,
                        "measure": m,
                        "driver": d,
                        "low_value": min(a, b),
                        "high_value": max(a, b),
                        "swing": abs(b - a),
                    }
                )
    res = pd.DataFrame(out)
    tor = pd.DataFrame(tornado).sort_values(["intervention", "measure", "swing"], ascending=[True, True, False])
    res.to_csv(
        HERE / "review" / "ranges_cbp.csv", index=False, float_format="%.7f"
    )  # Enough places that the tables round once
    tor.to_csv(
        HERE / "review" / "drivers_cbp.csv", index=False, float_format="%.7f"
    )  # Enough places that the tables round once
    print(res.round(3).to_string(index=False))
    print(tor.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
