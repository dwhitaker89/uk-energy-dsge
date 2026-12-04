"""Sensitivity of each CBP intervention's GDP and consumption effects to its drivers (crux-finder pass).

Shock sizes enter linearly, so each shock is run alone at its central size and ranges_cbp.py scales it to its
bounds. Parameters (ownership shares, plant closures, the Bank's rule, the 2022 recalibration and public lending's
assumptions) are rerun at their bounds. Writes review/sensitivity_runs_cbp.csv; about half an hour."""

import functools
import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_cbp", HERE / "run_cbp.py")
r = importlib.util.module_from_spec(spec)
sys.modules["run_cbp"] = r
spec.loader.exec_module(r)
OUT = HERE / "review" / "sensitivity_runs_cbp.csv"
# Closures and fuel switching solved together for the UK's 27.4% fall (eii_calibration.csv, last row)
UK_BOUND = {"kplant_1": 1.2272443919617075, **{k: 0.0882822 for k in ("sigman", "sigman_1", "sigman_2", "sigman_3")}}
rows: list[dict] = []


def keep(intervention: str, case: str, frame: pd.DataFrame, params: dict) -> None:
    """Summarise one run and save the table so far."""
    sm = r.summary(r.yearly(frame, params)).iloc[0]
    rows.append(
        {
            "intervention": intervention,
            "case": case,
            "gdp_5y": sm.gdp_5y_pct,
            "c_5y": sm.consumption_5y_pct,
            "gdp_10y": sm.gdp_10y_pct,
            "c_10y": sm.consumption_10y_pct,
        }
    )
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(intervention, case, round(sm.gdp_10y_pct, 4), round(sm.consumption_10y_pct, 4), flush=True)


def network_and_storage(s: dict[str, float]) -> None:
    """Interventions 3 and 4: components at central size, then parameter reruns."""
    items = {i.name: i for i in r.interventions(s)}
    net = items["network_on_time"]
    for shock, size in net.shocks.items():
        component = r.Intervention(shock, shock, {shock: size}, net.overrides)
        keep("network_on_time", f"component {shock}", *r.simulate(component, "vat"))
    for name, val in [("fown", 0.6), ("fown", 0.9), ("fownn", 0.4), ("fownn", 0.8)]:
        bound = replace(net, overrides={**net.overrides, name: val})
        keep("network_on_time", f"{name}={val}", *r.simulate(bound, "vat"))
    keep("network_on_time", "gdp rule", *r.simulate(net, "vat", 0))
    per_unit = replace(net, overrides={**net.overrides, "nfix": 0.0})  # Cbp1's treatment, a modelling choice
    keep("network_on_time", "network charges per unit", *r.simulate(per_unit, "vat"))
    for ov, lab in [(UK_BOUND, "closures at UK bound"), ({"kplant_1": 0.0}, "no closures")]:
        keep("network_on_time", lab, *r.simulate(replace(net, overrides={**net.overrides, **ov}), "vat"))
    sto = items["storage"]
    keep(
        "storage",
        "component fstor",
        *r.simulate(r.Intervention("f", "f", {"fstor": sto.shocks["fstor"]}, sto.overrides), "vat"),
    )
    keep(
        "storage",
        "component dstor (fstorf 0.6)",
        *r.simulate(r.Intervention("d", "d", {"dstor": sto.shocks["dstor"]}, sto.overrides), "vat"),
    )
    keep(
        "storage",
        "component dstor (fstorf 1)",
        *r.simulate(r.Intervention("d", "d", {"dstor": sto.shocks["dstor"]}, {"fstorf": 1.0}), "vat"),
    )
    for val in (0.6, 0.9):
        keep("storage", f"fown={val}", *r.simulate(replace(sto, overrides={**sto.overrides, "fown": val}), "vat"))
    keep("storage", "gdp rule", *r.simulate(sto, "vat", 0))
    for ov, lab in [(UK_BOUND, "closures at UK bound"), ({"kplant_1": 0.0}, "no closures")]:
        keep("storage", lab, *r.simulate(replace(sto, overrides={**sto.overrides, **ov}), "vat"))


def levy_run(dlev: object, case: str, overrides: dict | None = None, defines: dict | None = None) -> None:
    """Intervention 1, VAT route."""
    r.levy.MOD = r.MOD
    r.levy.read_mod = functools.partial(r.read_mod, defines={"gaprule": 1, **(defines or {})})
    frame, params = r.levy.run_scenario(r.ROUTES["vat"], dlev, overrides or {})
    frame["scenario"] = case
    for c in r.SHOCK_COLUMNS:
        frame[c] = 0.0
    keep("levies_off_bills", case, frame, params)


def fin_run(case: str, scenario_name: str, gap: int = 1) -> None:
    """Intervention 2, VAT steadying debt."""
    fin = r.fin
    fin.MOD = r.MOD
    fin.read_mod = functools.partial(r.read_mod, defines={"gaprule": gap})
    fin.FIN_REPORT = [*r.REPORT, *fin.ELECTRICITY]
    vat = {k: v for k, v in r.ROUTES["vat"].switches.items() if k[0] == "s"}
    fin.CLOSURE = {**fin.CLOSURE, "sinc": 0, "svat": 0, **vat}
    inputs = r.levy.named(fin.INPUTS)
    sc = next(x for x in fin.scenarios(inputs) if x.name == scenario_name)
    frame = fin.run_finance(sc, pd.read_csv(fin.FINANCE_PATH), inputs)
    frame["scenario"] = case
    for c in r.SHOCK_COLUMNS:
        frame[c] = 0.0
    columns = ["scenario", "quarter", *r.REPORT, *r.SHOCK_COLUMNS, "transfer"]
    keep("cheaper_finance", case, frame[columns], fin.PARAMS[scenario_name])


def main() -> None:
    s, _ = r.sizes()
    network_and_storage(s)
    dlev = pd.read_csv(r.levy.LEVY_PATH)["dlev"].to_numpy()
    levy_run(dlev, "gdp rule", defines={"gaprule": 0})
    levy_run(dlev, "no 2022 recalibration", defines={"eii": 0})
    levy_run(dlev, "closures at UK bound", UK_BOUND)
    levy_run(dlev, "no closures", {"kplant_1": 0.0})
    levy_run(dlev, "fown=0.6", {"fown": 0.6})
    levy_run(dlev, "fown=0.9", {"fown": 0.9})
    fin_run("central (check)", "central")
    for case, name in [
        ("cut 0.25pp", "cut_0p25"),
        ("cut 1pp", "cut_1"),
        ("none of the saving real", "real_none"),
        ("all of the saving real", "real_all"),
        ("capacity responds half as much", "capacity_low"),
        ("capacity responds twice as much", "capacity_high"),
    ]:
        fin_run(case, name)
    fin_run("gdp rule", "central", 0)


if __name__ == "__main__":
    main()
