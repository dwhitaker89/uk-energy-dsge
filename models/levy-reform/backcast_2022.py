"""The 2022 gas shock run through the model: the engine behind the energy-intensive calibration.

``calibrate_eii_cbp.py`` uses it to set two parameters so that, in this run, industrial gas use falls as
it did in 2022 and energy-intensive output falls relative to the rest of the economy as it did across
Europe. Run on its own, it reports the back-cast against the outturns (``main``, below).

Gas path. Quarterly averages of the System Average Price of gas (SAP, a spot price; ONS from National
Gas Transmission), in logs relative to the 2018-19 average. Each quarter's change is a surprise: agents
expect the price to fade at the model's persistence (0.9 a quarter) and are surprised again next
quarter. The world gas price shock is chosen each quarter so that the model's UK wholesale gas price (in
sterling) equals the data exactly. After 2024 Q4 no further surprises arrive and the shock fades.

The price cap. Ofgem prices the cap from forward prices for the delivery period, observed over a window
before it: the six-monthly cap (6-2-12 [6]) until 2022 Q3 and the quarterly cap (3-1.5-12 [3]) from 2022
Q4, an unannounced switch. In the model a forward price is the expected wholesale price plus a premium;
the premia are chosen each quarter so that the cap's wholesale costs equal Ofgem's wholesale allowances
(direct fuel; the capacity market is non-wholesale), relative to 2018-19. Non-wholesale costs (network,
policy, operating and adjustment allowances) follow Ofgem's allowances; EBIT and headroom scale with
costs. Households pay the cap less the Energy Price Guarantee (EPG) discounts of October 2022 to June
2023, which government pays.

The run is in the 2021-22 economy: the 2025 economy (``economies/2025``, the supply features of the 2035
economy off) with 2021's electricity mix (gas 39.9% of generation, DUKES 5.6; CfDs 7.4%, LCCC; gas
setting the price 98% of the time, UCL). Household wholesale shares are 2018-19's (Ofgem), because
prices are measured against their 2018-19 average. No business support is modelled. There is no premium
on government borrowing and the Bank's rule reacts to GDP; the fiscal closure is the cheaper-finance
runs'. Quantities, spending and the import bill stay linear, so a shock of this size (6 times the
2018-19 price at the peak) is still indicative.
"""

from __future__ import annotations

import importlib.util
import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import numpy as np
import openpyxl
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


gs = _sibling("economies")
fin, levy, levels = gs.fin, gs.levy, gs.levels
retail = _sibling("calibrate_retail")

from climate_dsge.solver import Solution, build_system, solve  # noqa: E402

RAW = ROOT / "data" / "raw"
SAP = RAW / "ons-sap-gas-2026" / "systemaveragepriceofgasdataset261126.xlsx"
DUKES = RAW / "desnz-dukes-2026" / "DUKES_5.6.xlsx"
MM23 = RAW / "ons-mm23-2026" / "mm23.csv"
BENCH = RAW / "backcast-2022" / "benchmarks.csv"
BRENT = RAW / "backcast-2022" / "brent_quarterly.csv"
CAP_INPUTS = RAW / "cap-and-switching-2026" / "inputs.csv"
MIX_2025 = HERE / "economy-2025" / "mix_2025.csv"

END = pd.Timestamp("2024-10-01")  # last quarter of surprises
LAST = pd.Timestamp("2030-10-01")  # last quarter simulated
BASE_YEARS = ("2018", "2019")
SWITCH = pd.Timestamp("2022-10-01")  # Ofgem's quarterly cap from October 2022
EPG_QUARTERS = ("2022q4", "2023q1", "2023q2")
NQ, FIRMS = levy.NQ, levy.FIRMS
CPI_CODES = {"gas": "D7DU", "electricity": "D7DT"}
CPI_WEIGHT_CODES = {"pghp": "CJXB", "pehp": "CJXA", "pp": "CJXR"}  # gas, electricity, fuels and lubricants


@dataclass(frozen=True)
class Variant:
    label: str
    oil: bool
    structure: str  # "central": the cap on forward prices, fed Ofgem's non-wholesale costs and the EPG
    forwards: str  # "data": forward premia matched to Ofgem's wholesale allowances


VARIANTS = {
    "central": Variant("Forward premia matched to Ofgem's wholesale allowances", False, "central", "data"),
    "with_oil": Variant("The same, with Brent oil prices", True, "central", "data"),
    "own_forwards": Variant("The model's own forward prices (no premia)", False, "central", "own"),
}
REPORTED_VARIANTS = ("central", "with_oil", "own_forwards")
OUT = HERE / "outputs" / "backcast_2022"
START = "2020Q1"  # the cap's 2021 level reflected the 2020 slump, so runs start before it
AGGREGATES = ["ye", "c", "I", "h", "w", "pg", "pgw", "ppw", "pp", "pgh", "pgb", "peh", "pe", "pghp", "pehp", "pgc",
              "pgenh", "cg", "Igq", "Mg", "pcdot4", "rg", "psnb", "s", "epgcost"]  # fmt: skip
GROUPS = [f"q_{g}" for g in FIRMS]
DECILES = [f"cq_{j}" for j in range(1, NQ + 1)]
REPORTED = list(dict.fromkeys([*AGGREGATES, *GROUPS, *DECILES, *levels.NEEDED]))
FIXED = ("nwg", "nwe", "epgg", "epge")  # shocks set from data, not targeted


def q(text: str) -> pd.Timestamp:
    """'2023Q1' -> first day of the quarter."""
    return pd.Period(text, freq="Q").start_time


# ---------------------------------------------------------------- inputs


def sap_quarterly() -> pd.Series:
    """SAP of gas, pence per kWh, quarterly averages of the monthly series."""
    book = openpyxl.load_workbook(SAP, read_only=True, data_only=True)
    rows = book["2.Monthly SAP Gas"].iter_rows(min_row=6, values_only=True)
    monthly = pd.Series({pd.Timestamp(r[0]): float(r[1]) for r in rows if usable(r)})
    return monthly.resample("QS").mean()


def usable(row: tuple) -> bool:
    """A data row of the SAP table: a date and a number ([x] marks a missing value)."""
    return row[0] is not None and row[1] not in (None, "[x]")


def brent_quarterly() -> pd.Series:
    frame = pd.read_csv(BRENT, parse_dates=["quarter"])
    return frame.set_index("quarter")["brent_usd_per_barrel"]


def base_mean(series: pd.Series) -> float:
    return float(series[BASE_YEARS[0] : BASE_YEARS[1] + "-12-31"].mean())


def log_path(series: pd.Series, start: pd.Timestamp, end: pd.Timestamp = END) -> pd.Series:
    """Log deviation from the 2018-19 average, start to end."""
    return np.log(series[start:end] / base_mean(series))


def named(path: Path) -> dict[str, float]:
    frame = pd.read_csv(path)
    values = pd.to_numeric(frame["value"], errors="coerce")
    return {n: float(v) for n, v in zip(frame["name"], values, strict=True) if not np.isnan(v)}


def benchmarks() -> dict[str, float]:
    return named(BENCH)


def cap_table() -> pd.DataFrame:
    """Ofgem's cap components by quarter and fuel (calibrate_retail.py), indexed by quarter start."""
    frame = retail.cap_components(retail.ofgem_levels())
    frame["date"] = [q(x) for x in frame["quarter"]]
    return frame


def cap_series(caps: pd.DataFrame, fuel: str, column: str) -> pd.Series:
    rows = caps[caps["fuel"] == fuel]
    return pd.Series(rows[column].to_numpy(), index=pd.DatetimeIndex(rows["date"])).sort_index()


def epg_discounts(caps: pd.DataFrame, bench: dict[str, float]) -> dict[str, pd.Series]:
    """EPG discounts by fuel: ln(bill at the cap / bill under the EPG) for Ofgem's typical consumer."""
    use = retail.typical_consumption()
    out = {}
    for fuel in ("gas", "electricity"):
        bill = cap_series(caps, fuel, "total_inc_vat")
        values = {}
        for quarter in EPG_QUARTERS:
            date = q(quarter.upper())
            discount = 1.05 * bench[f"epg_discount_{fuel}_{quarter}"] / 100 * use[fuel]  # discounts are before VAT
            values[date] = math.log(bill[date] / (bill[date] - discount))
        out[fuel] = pd.Series(values)
    return out


_MM23: pd.DataFrame | None = None


def mm23(codes: list[str], annual: bool = False) -> pd.DataFrame:
    """Monthly (or annual) values of the chosen MM23 series."""
    global _MM23
    if _MM23 is None:
        frame = pd.read_csv(MM23, header=1, low_memory=False)  # the second row holds the series IDs
        _MM23 = frame.rename(columns={frame.columns[0]: "date"})
    pattern, form = (r"^\d{4}$", "%Y") if annual else (r"^\d{4} [A-Z]{3}$", "%Y %b")
    rows = _MM23[_MM23["date"].astype(str).str.match(pattern)].copy()
    rows["date"] = pd.to_datetime(rows["date"], format=form)
    return rows.set_index("date")[codes].apply(pd.to_numeric, errors="coerce")


def cpi_quarterly() -> pd.DataFrame:
    """CPI all items (index, annual rate), gas and electricity indices: quarterly averages."""
    return mm23(["D7BT", "D7G7", "D7DT", "D7DU"]).resample("QS").mean()


def cpi_weights() -> dict[str, float]:
    """ONS CPI weights, 2021 (shares): gas, electricity, fuels and lubricants."""
    w = mm23(list(CPI_WEIGHT_CODES.values()), annual=True).loc["2021"].iloc[0]
    return {v: float(w[c]) / 1000 for v, c in CPI_WEIGHT_CODES.items()}


def mix_2021() -> dict[str, float]:
    """The 2021 electricity mix for the back-cast economy, in calibrate_mix.py's terms."""
    book = openpyxl.load_workbook(DUKES, read_only=True, data_only=True)
    rows = list(book["5.6 Annual summaries"].iter_rows(values_only=True))
    start = next(i for i, r in enumerate(rows) if r[0] and str(r[0]).startswith("Table 5.6.J 2021"))
    header = rows[start + 1]
    gen = next(
        r for r in rows[start : start + 18]
        if r[0] and str(r[0]).startswith("All generating") and r[1] and str(r[1]).strip().startswith("Generation")
    )  # fmt: skip
    col = {str(h): k for k, h in enumerate(header)}
    gas = float(gen[col["Gas (thermal)"]])
    total = float(gen[next(k for h, k in col.items() if h.startswith("Total All Sources"))])
    inputs = named(CAP_INPUTS)
    mix = pd.read_csv(MIX_2025).set_index("name")["value"].astype(float)
    mgen = gas / total
    fuel_share = mix["fuel_share"] / mix["mgen"] * mgen  # the 2025 fuel bill per unit of gas generation
    return {
        "mgen": mgen,
        "cfdt": inputs["cfd_generation_twh"] * 1000 / total,
        "omegag": inputs["gas_sets_price_2021"],
        "alphaku": 1 - mix["alphahu"] - fuel_share,
        "dg": 1.0,
    }


# ---------------------------------------------------------------- model


def solved(overrides: dict[str, object]) -> tuple[dict[str, float], Solution]:
    """The 2021-22 economy: the 2025 economy with 2021's electricity mix."""
    _, _, economy_overrides, defines = gs.ECONOMIES["2025"]
    with tempfile.TemporaryDirectory() as folder:
        file = gs.model_folder("2025", Path(folder))
        line = " ".join(f"{k} = {v:.10g};" for k, v in mix_2021().items())
        (Path(folder) / "mix_2030s.mod").write_text(line + "\n")
        mod = gs.read_structure(file, {**fin.CLOSURE, **gs.LARGE_SHOCK, **economy_overrides, **overrides}, defines)
    system = build_system(mod)
    solution = solve(system)
    if solution.info.n_stable != len(system.variables):
        raise RuntimeError("Blanchard-Kahn fails in the 2021-22 economy")
    return mod.parameters, solution


def regimes(variant: Variant) -> list[tuple[pd.Timestamp, dict[str, float], Solution]]:
    """The cap regimes in force: (first quarter, parameters, solution), switching in 2022 Q4."""
    base = named(HERE / "outputs" / "retail_calibration.csv")
    shares = {"wgh": base["wgh_base"], "weh": base["weh_base"]}
    cap = named(retail.CAP)
    out = []
    for first, regime in ((q(START), "six_monthly"), (SWITCH, "quarterly")):
        w = retail.regime_weights(cap, regime)
        p, s = solved({**shares, **{f"clw{k}": float(w[k]) for k in range(retail.LAGS)}})
        out.append((first, p, s))
    return out


def simulate(variant: Variant, targets: dict[str, tuple[str, pd.Series]],
             fixed: dict[str, pd.Series]) -> tuple[pd.DataFrame, dict[str, float]]:  # fmt: skip
    """Surprise each quarter: y(t) = P y(t-1) + Q e(t), with e(t) chosen so each target variable hits its path.

    ``targets`` maps a variable to (shock, path); ``fixed`` sets shocks directly from data. The
    price-level wedges for quarter t are solved with it (a fixed point within the quarter, as they
    depend on its prices). When the cap regime switches, the state carries over by variable name
    (the switch is unannounced).
    """
    dates = pd.date_range(q(START), LAST, freq="QS")
    schedule = regimes(variant)
    tracked = [*levels.NEEDED, *levels.SHIFTS]
    history: dict[str, list[float]] = {v: [] for v in tracked}
    rows, y, current = [], None, None
    for t, date in enumerate(dates):
        active = max((r for r in schedule if r[0] <= date), key=lambda r: r[0])
        p, sol = active[1], active[2]
        var = {v: i for i, v in enumerate(sol.variables)}
        shk = {e: i for i, e in enumerate(sol.shocks)}
        if current is not sol:
            old = {} if y is None else dict(zip(current.variables, y, strict=True))
            y = np.array([old.get(v, 0.0) for v in sol.variables])
            current = sol
        base = sol.p @ y
        live = [(v, s, x[date]) for v, (s, x) in targets.items() if date in x.index and not np.isnan(x[date])]
        e = np.zeros(len(shk))
        for s, x in fixed.items():
            if date in x.index:
                e[shk[s]] = x[date]
        for _ in range(50):
            free = base + sol.q @ e
            if live:
                r, c = [var[v] for v, _, _ in live], [shk[s] for _, s, _ in live]
                free = free - sol.q[:, c] @ e[c]
                e[c] = np.linalg.solve(sol.q[np.ix_(r, c)], np.array([x for _, _, x in live]) - free[r])
            trial = base + sol.q @ e
            path = {v: [*history[v], trial[var[v]]] for v in levels.NEEDED}
            path.update({s: [*history[s], e[shk[s]]] for s in levels.SHIFTS})
            new = levels.wedges_at(p, path, t)
            change = max(abs(new[w] - e[shk[w]]) for w in levels.WEDGES)
            for w in levels.WEDGES:
                e[shk[w]] = new[w]
            if change < 1e-12:
                break
        else:
            raise RuntimeError(f"price-level wedges did not converge in {date.date()}")
        y = base + sol.q @ e
        for v in levels.NEEDED:
            history[v].append(y[var[v]])
        for s in levels.SHIFTS:
            history[s].append(e[shk[s]])
        rows.append({**{v: y[var[v]] for v in REPORTED}, **{s: e[shk[s]] for s in FIXED}})
    return pd.DataFrame(rows, index=dates), schedule[-1][1]


def run(variant_name: str, prices: dict[str, pd.Series], caps: pd.DataFrame,
        epg: dict[str, pd.Series]) -> tuple[pd.DataFrame, dict[str, float]]:  # fmt: skip
    variant = VARIANTS[variant_name]
    start = q(START)
    targets = {"pg": ("eps_pgw", log_path(prices["sap"], start))}
    if variant.oil:
        targets["ppw"] = ("eps_ppw", log_path(prices["brent"], start))
    fixed: dict[str, pd.Series] = {}
    if variant.structure == "central":
        fixed = {"nwg": log_path(cap_series(caps, "gas", "non_wholesale"), start),
                 "nwe": log_path(cap_series(caps, "electricity", "non_wholesale"), start),
                 "epgg": epg["gas"], "epge": epg["electricity"]}  # fmt: skip
    if variant.forwards == "data":
        targets["pgc"] = ("eps_premg", log_path(cap_series(caps, "gas", "wholesale"), start))
        targets["pgenh"] = ("eps_preme", log_path(cap_series(caps, "electricity", "wholesale"), start))
    return simulate(variant, targets, fixed)


# ---------------------------------------------------------------- scorecard


def pct(x: float) -> float:
    """Log points -> per cent."""
    return 100 * (math.exp(x) - 1)


def energy_weights() -> tuple[float, float]:
    """Gas and electricity shares of household energy spending: CPI weights, 2021 (parts per 1,000)."""
    w = mm23(["CJXB", "CJXA"], annual=True).loc["2021"].iloc[0]
    return float(w["CJXB"] / w.sum()), float(w["CJXA"] / w.sum())


def outturn_paths(caps: pd.DataFrame, cpi: pd.DataFrame) -> dict[str, pd.Series]:
    """The targets in logs relative to 2018-19: bills (Ofgem's totals before VAT) and CPI indices."""
    out = {f"{fuel}_bill": np.log(cap_series(caps, fuel, "total") / base_mean(cap_series(caps, fuel, "total")))
           for fuel in ("gas", "electricity")}  # fmt: skip
    for fuel, code in CPI_CODES.items():
        out[f"cpi_{fuel}"] = np.log(cpi[code] / base_mean(cpi[code]))
    return out


MODEL_PATHS = {"gas_bill": "pgh", "electricity_bill": "peh", "cpi_gas": "pghp", "cpi_electricity": "pehp"}


def change(series: pd.Series, a: str = "2021Q1", b: str = "2023Q1") -> float:
    return pct(series[q(b)] - series[q(a)])


def rmse(model: pd.Series, outturn: pd.Series) -> float:
    """Root mean squared gap, 2021 Q1 to 2023 Q4, in log points x 100, after aligning 2021 Q1."""
    window = pd.date_range(q("2021Q1"), q("2023Q4"), freq="QS")
    gap = (model[window] - model[window[0]]) - (outturn[window] - outturn[window[0]])
    return 100 * float(np.sqrt((gap**2).mean()))


def year_mean(f: pd.DataFrame, v: str, year: str) -> float:
    """Average log level of a variable over a calendar year."""
    return float(f.loc[year, v].mean())


def obr_gas_rule(gas_rise: float) -> float:
    """OBR's rule of thumb (up to -0.1% of potential output per 10% rise in gas prices), applied in log points."""
    return benchmarks()["obr_gas_potential_output"] * 100 * gas_rise / 10


def measured(f: pd.DataFrame, p: dict[str, float]) -> pd.Series:
    """CPI inflation (annual, log points) re-measured the ONS way (levels.measured_cpi)."""
    shares = {
        "pghp": p["psie"] * p["psig"],
        "pehp": p["psie"] * (1 - p["psip"] - p["psig"]),
        "pp": p["psie"] * p["psip"],
    }
    prices = {v: f[v].to_numpy() for v in shares}
    level = levels.measured_cpi(prices, cpi_weights(), shares, f["pc"].to_numpy())
    gap = pd.Series(level, index=f.index) - f["pc"]
    return f["pcdot4"] + gap - gap.shift(4).fillna(0.0)


def model_values(f: pd.DataFrame, p: dict[str, float], weights: tuple[float, float], gas: pd.Series,
                 paths: dict[str, pd.Series]) -> dict:  # fmt: skip
    """The model's side of each scorecard row (``gas``: the log gas price path fed in)."""
    wg, we = weights
    bill = wg * f["pgh"] + we * f["peh"]
    window = f.loc[q("2021Q1") : q("2023Q4")]
    two = f.loc[q("2022Q1") : q("2023Q4")]
    q3 = f.loc[q("2022Q3")]
    cpi_measured = measured(f, p).loc[q("2021Q1") : q("2023Q4")]
    out = {key: change(f[v]) for key, v in MODEL_PATHS.items()}
    out.update({f"{key}_rmse": rmse(f[v], paths[key]) for key, v in MODEL_PATHS.items()})
    out.update({
        "household_bill": pct(bill[q("2023Q1")] - bill[q("2021Q1")]),
        "business_gas": change(f["pgb"]),
        "household_gas_demand_q4": change(f["cg"], "2021Q4", "2022Q4"),
        "industrial_gas_demand_q4": change(f["Igq"], "2021Q4", "2022Q4"),
        "household_gas_demand_2022": pct(year_mean(f, "cg", "2022") - year_mean(f, "cg", "2021")),
        "industrial_gas_demand_2022": pct(year_mean(f, "Igq", "2022") - year_mean(f, "Igq", "2021")),
        "eii_output": change(f["q_1"], "2021Q1", "2024Q4"),
        "eii_output_relative": change(f["q_1"], "2021Q1", "2024Q4") - change(f["q_3"], "2021Q1", "2024Q4"),
        "cpi_energy": 100 * float(window["pcdot4"].max()),
        "cpi_peak_excess": 100 * float(window["pcdot4"].max()),
        "bank_rate_rise": 400 * float(window["rg"].max()),
        "gdp_2022_23": 100 * float(two["ye"].mean()),
        "gdp_trough": 100 * float(window["ye"].min()),
        "obr_gas_rule": obr_gas_rule(float(gas[q("2022Q1") : q("2023Q4")].mean())),
        "consumption_2022_23": 100 * float(two["c"].mean()),
        "import_bill_2022q3": 100 * (p["Mgbar"] * q3["pg"] + p["Mobar"] * q3["pp"]) / p["ybar"],
        "import_bill_levels_2022q3": 100
        * (p["Mgbar"] * math.expm1(q3["pg"]) + p["Mobar"] * math.expm1(q3["pp"]))
        / p["ybar"],
        "cpi_peak_quarter": str(window["pcdot4"].idxmax().to_period("Q")),
        "cpi_measured_peak": 100 * float(cpi_measured.max()),
        "cpi_measured_peak_quarter": str(cpi_measured.idxmax().to_period("Q")),
        "premium_gas_peak": 100 * float(window["premg"].abs().max()),
        "premium_electricity_peak": 100 * float(window["preme"].abs().max()),
        "decile_1_2022_23": 100 * float(two["cq_1"].mean()),
        "decile_10_2022_23": 100 * float(two[f"cq_{NQ}"].mean()),
    })  # fmt: skip
    return out


def cpi_peak() -> float:
    """Highest monthly CPI annual rate, 2021 to 2023."""
    return float(mm23(["D7G7"]).loc["2021":"2023", "D7G7"].max())


def dual_fuel_cap(bench: dict[str, float]) -> pd.Series:
    """Ofgem cap for a typical dual fuel bill (before the EPG), by quarter, as published."""
    spans = [("cap_oct2020_mar2021", "2021Q1", "2021Q1"), ("cap_apr_sep_2021", "2021Q2", "2021Q3"),
             ("cap_oct2021_mar2022", "2021Q4", "2022Q1"), ("cap_apr_sep_2022", "2022Q2", "2022Q3"),
             ("cap_oct_dec_2022", "2022Q4", "2022Q4"), ("cap_jan_mar_2023", "2023Q1", "2023Q1"),
             ("cap_apr_jun_2023", "2023Q2", "2023Q2"), ("cap_jul_sep_2023", "2023Q3", "2023Q3"),
             ("cap_oct_dec_2023", "2023Q4", "2023Q4")]  # fmt: skip
    out = {}
    for name, first, last in spans:
        for d in pd.date_range(q(first), q(last), freq="QS"):
            out[d] = bench[name]
    return pd.Series(out)


def outturns(cpi: pd.DataFrame, paths: dict[str, pd.Series], bench: dict[str, float]) -> dict[str, float]:
    """The outturns each scorecard row compares with."""
    dual = dual_fuel_cap(bench)
    return {
        "gas_bill": change(paths["gas_bill"]),
        "electricity_bill": change(paths["electricity_bill"]),
        "cpi_gas": change(paths["cpi_gas"]),
        "cpi_electricity": change(paths["cpi_electricity"]),
        "household_bill": pct(math.log(dual[q("2023Q1")] / dual[q("2021Q1")])),
        "business_gas": pct(math.log(bench["nondomestic_gas_price_2023q1"] / bench["nondomestic_gas_price_2021q1"])),
        "household_gas_demand_q4": bench["domestic_gas_demand_q4"],
        "industrial_gas_demand_q4": bench["industrial_gas_demand_q4"],
        "household_gas_demand_2022": bench["domestic_gas_demand_2022"],
        "industrial_gas_demand_2022": bench["industrial_gas_demand_2022"],
        "eii_output": bench["eii_output_change"],
        "eii_output_relative": bench["eii_output_change"] - bench["other_manufacturing_output_change"],
        "cpi_energy": bench["energy_direct_cpi_contribution"] + bench["energy_indirect_cpi_contribution"],
        "cpi_peak_excess": cpi_peak() - 2.0,
        "bank_rate_rise": bench["bank_rate_peak"] - bench["bank_rate_start"],
    }


ROWS = [  # key, label, outturn label, kind (sets the verdict), role in the central run
    ("gas_bill", "Household gas bill, 2021 Q1 to 2023 Q1 (%)", "Ofgem cap, gas, before support (target)", "target",
     "calibration"),
    ("gas_bill_rmse", "Household gas bill, path gap 2021-23 (log points x 100)", "Ofgem cap, gas", "gap",
     "calibration"),
    ("electricity_bill", "Household electricity bill, 2021 Q1 to 2023 Q1 (%)",
     "Ofgem cap, electricity, before support (target)", "target", "calibration"),
    ("electricity_bill_rmse", "Household electricity bill, path gap 2021-23 (log points x 100)",
     "Ofgem cap, electricity", "gap", "calibration"),
    ("cpi_gas", "CPI gas, 2021 Q1 to 2023 Q1 (%)", "ONS CPI gas index, as paid (target)", "target", "calibration"),
    ("cpi_gas_rmse", "CPI gas, path gap 2021-23 (log points x 100)", "ONS CPI gas index", "gap", "calibration"),
    ("cpi_electricity", "CPI electricity, 2021 Q1 to 2023 Q1 (%)", "ONS CPI electricity index, as paid", "test",
     "consistency"),
    ("cpi_electricity_rmse", "CPI electricity, path gap 2021-23 (log points x 100)", "ONS CPI electricity index",
     "gap", "consistency"),
    ("household_bill", "Dual fuel bill, 2021 Q1 to 2023 Q1 (%)", "Ofgem headline cap before the EPG (£1,042 to £4,279)",
     "test", "consistency"),
    ("business_gas", "Business gas price, 2021 Q1 to 2023 Q1 (%)", "DESNZ non-domestic average (2.50p to 7.18p)",
     "test", "test"),
    ("household_gas_demand_q4", "Household gas use, 2022 Q4 on a year earlier (%)", "Energy Trends: -15%", "test",
     "test"),
    ("industrial_gas_demand_q4", "Industrial gas use, 2022 Q4 on a year earlier (%)", "Energy Trends: -7.1%", "test",
     "test"),
    ("household_gas_demand_2022", "Household gas use, 2022 on 2021 (%)",
     "Energy Trends: -19% (record warm year as well as prices)", "test", "test"),
    ("industrial_gas_demand_2022", "Industrial gas use, 2022 on 2021 (%)", "Energy Trends: -8.2% (target)", "target",
     "calibration"),
    ("eii_output", "Energy-intensive output, 2021 Q1 to 2024 Q4 (%)", "ONS real GVA, four EII groups", "test", "test"),
    ("eii_output_relative", "Energy-intensive output less other output (pp)",
     "ONS: EII less other manufacturing (UK; the calibration targets the European mean, -11%)", "test", "test"),
    ("cpi_energy", "CPI inflation, peak effect (pp)",
     "BoE: energy direct (~4pp) and indirect (~0.75pp), 2022 Q3 (context)", "context", "context"),
    ("cpi_peak_excess", "CPI inflation, peak effect (pp)", "CPI peak less the 2% target (all causes)", "share",
     "share of all causes"),
    ("bank_rate_rise", "Bank Rate, peak rise (pp)", "0.1% to 5.25% (all causes)", "share", "share of all causes"),
    ("gdp_2022_23", "GDP, 2022-23 average (%)", "OBR rule of thumb: up to -0.1% per 10% gas rise (potential output)",
     "upper", "test"),
]  # fmt: skip
EXTRA = [("consumption_2022_23", "Consumption, 2022-23 average (%)"), ("gdp_trough", "GDP, trough (%)"),
         ("import_bill_2022q3", "Extra gas and oil import bill, 2022 Q3 (% of GDP)"),
         ("import_bill_levels_2022q3", "Same, at price levels rather than logs (% of GDP)"),
         ("decile_1_2022_23", "Consumption, poorest tenth, 2022-23 (%)"),
         ("decile_10_2022_23", "Consumption, richest tenth, 2022-23 (%)"),
         ("cpi_peak_quarter", "CPI effect peaks in"),
         ("cpi_measured_peak", "CPI inflation, peak effect, measured the ONS way (pp, diagnostic)"),
         ("cpi_measured_peak_quarter", "Same, peaks in"),
         ("premium_gas_peak", "Forward premium on the cap's gas cost, largest 2021-23 (log points x 100)"),
         ("premium_electricity_peak", "Same, generation cost")]  # fmt: skip


def verdict(kind: str, model: float, outturn: float) -> str:
    """How close the model comes, by the row's kind."""
    if kind == "gap":
        return "" if math.isnan(model) else ("close" if model < 10 else "same order" if model < 30 else "far off")
    if outturn == 0 or math.isnan(model):
        return ""
    ratio = model / outturn
    if kind == "share":
        return f"explains {100 * ratio:.0f}%"
    if kind == "upper":
        return f"{100 * ratio:.0f}% of the upper end"
    if ratio < 0:
        return "wrong sign"
    if 2 / 3 <= ratio <= 1.5:
        return "close"
    if 1 / 3 <= ratio <= 3:
        return "same order"
    return "far off"


def main() -> None:
    """The back-cast as a reported run, on the model as calibrated (the 2022 recalibration and overseas owners on).

    Writes ``outputs/backcast_2022/scorecard.csv`` (model against outturn, by variant), ``paths.csv`` (quarterly,
    by variant) and ``inputs.csv`` (the price and cap paths fed in)."""
    label, folder, overrides, defines = gs.ECONOMIES["2025"]
    gs.ECONOMIES["2025"] = (label, folder, overrides, {**defines, "eii": 1, "owners": 1})
    bench = benchmarks()
    prices = {"sap": sap_quarterly(), "brent": brent_quarterly()}
    caps = cap_table()
    epg = epg_discounts(caps, bench)
    cpi = cpi_quarterly()
    paths = outturn_paths(caps, cpi)
    weights = energy_weights()
    out = outturns(cpi, paths, bench)
    frames, values, params = {}, {}, {}
    for name in REPORTED_VARIANTS:
        frames[name], params[name] = run(name, prices, caps, epg)
        values[name] = model_values(frames[name], params[name], weights, log_path(prices["sap"], q(START)), paths)
    out["gdp_2022_23"] = values["central"]["obr_gas_rule"]  # the OBR benchmark depends on the gas path fed in
    rows = []
    for key, label_, source, kind, role in ROWS:
        outturn = 0.0 if kind == "gap" else round(out[key], 2)
        row = {"measure": label_, "outturn_source": source, "outturn": outturn, "kind": kind, "role": role}
        for name in REPORTED_VARIANTS:
            benchmark = values[name]["obr_gas_rule"] if key == "gdp_2022_23" else out.get(key, 0.0)
            row[name] = round(values[name][key], 2)
            row[f"{name}_verdict"] = verdict(kind, values[name][key], benchmark)
        rows.append(row)
    for key, label_ in EXTRA:
        row = {"measure": label_, "outturn_source": "", "outturn": np.nan, "kind": "extra", "role": "diagnostic"}
        for name in REPORTED_VARIANTS:
            v = values[name][key]
            row[name] = v if isinstance(v, str) else round(v, 3)
            row[f"{name}_verdict"] = ""
        rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    score = pd.DataFrame(rows)
    score.to_csv(OUT / "scorecard.csv", index=False)
    for name, f in frames.items():
        f["pcdot4_measured"] = measured(f, params[name])
    long = pd.concat(dict(frames.items()), names=["variant", "quarter"]).reset_index()
    long["quarter"] = long["quarter"].dt.to_period("Q").astype(str)
    long.to_csv(OUT / "paths.csv", index=False, float_format="%.8g")
    start = q(START)
    inputs = pd.DataFrame({
        "sap_log": log_path(prices["sap"], start), "brent_log": log_path(prices["brent"], start),
        "cap_gas_wholesale_log": log_path(cap_series(caps, "gas", "wholesale"), start),
        "cap_electricity_wholesale_log": log_path(cap_series(caps, "electricity", "wholesale"), start),
        "cap_gas_non_wholesale_log": log_path(cap_series(caps, "gas", "non_wholesale"), start),
        "cap_electricity_non_wholesale_log": log_path(cap_series(caps, "electricity", "non_wholesale"), start),
        "epg_gas_log": epg["gas"], "epg_electricity_log": epg["electricity"],
    })  # fmt: skip
    inputs.index = inputs.index.to_period("Q").astype(str)
    inputs.to_csv(OUT / "inputs.csv", index_label="quarter", float_format="%.6g")
    show = ["measure", "outturn", *REPORTED_VARIANTS]
    with pd.option_context("display.width", 220, "display.max_colwidth", 60):
        print(score[show].to_string(index=False))


if __name__ == "__main__":
    main()
