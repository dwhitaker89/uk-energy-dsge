"""World gas and oil price shocks in the 2035 economy and in the 2025 economy, on the central set-up.

Each shock is to a world price (``eps_pgw`` for gas, ``eps_ppw`` for oil; UK prices follow it, adjusted for the
exchange rate). Paths, each known when it starts (perfect foresight):

    ten_percent    a 10% rise that fades at the price's persistence (0.9 a quarter)
    doubling       the price doubles for four quarters, then fades at the same rate: a stylised version of
                   2026, when UK wholesale gas prices more than doubled after the strikes on Iran at the end of
                   February
    doubling_fear  gas only: the same doubling, with markets fearing a shortage as in winter 2022-23. The
                   forward prices that set the price cap sit above expected costs by 2022's ratio: the average
                   of the 2022 back-cast's forward premia over expected costs from October 2022 to June 2023
                   (``backcast_2022.py``). A scenario lever, not a calibrated mechanism: in the 2026 shock forward
                   prices showed no such premium

Economies:

    2035   the economy of the interventions: Clean Power 2030 met, 2035 demand (the central set-up)
    2025   the economy a shock today hits: 2025's electricity mix, households, firm groups and demand
           (``economy-2025/``), without the 2035 economy's supply features (no build period, learning or
           curtailment payments)

Both use the central set-up of the interventions: the Bank's rule on the gap from potential (in the 2025 economy
the flexible-price copy is built for that economy), energy-intensive firms recalibrated to 2022, overseas owners
of generators and networks, the premium on government borrowing, and VAT steadying debt. Households' and
businesses' prices are computed from price levels: the wedges in ``levels.py``, iterated to a fixed point along
each path. No policy response (such as bill support) is modelled. The model is linear: a doubling is outside the
range where that is accurate. The price-level wedges correct retail prices, but quantities, spending and the import
bill stay linear, so those results are indicative.

Writes, in ``outputs/price_shocks/``: ``summary.csv`` (by economy, price and path: GDP, consumption, investment,
employment, real wage, prices, inflation, Bank Rate, borrowing and debt), ``deciles.csv``, ``firm_groups.csv`` and
``paths.csv`` (quarterly).

    python -I models/levy-reform/price_shocks.py
"""

from __future__ import annotations

import importlib.util
import math
import sys
import tempfile
from pathlib import Path
from types import ModuleType

import numpy as np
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


cbp = _sibling("run_cbp")
gs = _sibling("economies")
flex = _sibling("build_flex_block")
levels = _sibling("levels")
levy = gs.levy

from climate_dsge.foresight import perfect_foresight  # noqa: E402
from climate_dsge.modfile import read_mod  # noqa: E402
from climate_dsge.solver import build_system, solve  # noqa: E402

OUT = HERE / "outputs" / "price_shocks"
QUARTERS = 120
NQ, FIRMS = levy.NQ, levy.FIRMS
GDP_YEAR = "2026-27"  # £ figures for both economies at this year's GDP, so they compare like for like
CENTRAL = {**cbp.OFF, **cbp.COLUMNS, **cbp.ROUTES["vat"].switches}  # the interventions' set-up, VAT steadying debt
ECONOMIES = {  # name -> label
    "2035": "2035 economy (Clean Power 2030 met, 2035 demand)",
    "2025": "2025 economy",
}
DEFINES_2025 = {"ttb": 0, "eii": 1, "owners": 1}
PRICES = {"gas": ("eps_pgw", "pgw", "rhopgw"), "oil": ("eps_ppw", "ppw", "rhoppw")}
PATHS = {
    "ten_percent": "up 10%, fading",
    "doubling": "doubling for a year (2026-style)",
    "doubling_fear": "doubling for a year, with 2022's market fear",
}
RUNS = [(price, path) for price in PRICES for path in PATHS if not (price == "oil" and path == "doubling_fear")]
FEAR_WINDOW = ("2022Q4", "2023Q2")  # the back-cast quarters whose forward premia set the ratios
BACKCAST_PATHS = HERE / "outputs" / "backcast_2022" / "paths.csv"
MAX_ITERATIONS = 50
AGGREGATES = ["ye", "c", "I", "h", "w", "pe", "peh", "pg", "pp", "pgh", "pgb", "pcdot4", "rg", "psnb", "bg", "qg", "Mg",
              "Mo", "kinc", "pgc", "pgenh", "premg", "preme"]  # fmt: skip
GROUPS = [f"{v}_{g}" for v in ("q", "X", "pe", "hne") for g in FIRMS]
DECILES = [f"cq_{j}" for j in range(1, NQ + 1)] + [f"ydq_{j}" for j in range(1, NQ + 1)]


def world_path(name: str, rho: float) -> np.ndarray:
    """The shock series that gives the chosen path of the world price (log deviation)."""
    eps = np.zeros(QUARTERS)
    if name == "ten_percent":
        eps[0] = 0.1
        return eps
    level = np.array([math.log(2)] * 4 + [math.log(2) * rho ** (t - 3) for t in range(4, QUARTERS)])
    return level - rho * np.concatenate([[0.0], level[:-1]])


def fear_ratios(path: Path = BACKCAST_PATHS) -> tuple[float, float]:
    """2022's forward premia over expected costs (gas, generation), averaged over FEAR_WINDOW (central back-cast)."""
    frame = pd.read_csv(path)
    rows = frame[frame["variant"] == "central"].set_index("quarter").loc[FEAR_WINDOW[0] : FEAR_WINDOW[1]]
    gas = rows["premg"] / (rows["pgc"] - rows["premg"])
    gen = rows["preme"] / (rows["pgenh"] - rows["preme"])
    return float(gas.mean()), float(gen.mean())


def model(economy: str):  # noqa: ANN201
    """The economy's model, read with the central set-up."""
    if economy == "2035":
        return read_mod(cbp.MOD, overrides=CENTRAL, defines={"gaprule": cbp.GAP})
    _, _, supply_off, _ = gs.ECONOMIES["2025"]
    with tempfile.TemporaryDirectory() as folder:
        file = gs.model_folder("2025", Path(folder))
        flex.build(file, defines=DEFINES_2025, out=Path(folder))
        return read_mod(file, overrides={**CENTRAL, **supply_off}, defines={**DEFINES_2025, "gaprule": cbp.GAP})


def known_path_with_wedges(system, final, shocks: np.ndarray, p: dict[str, float],  # noqa: ANN001, ANN201
                           fear: tuple[float, float] | None = None):  # fmt: skip
    """Perfect-foresight path with the price-level wedges iterated to a fixed point.

    With ``fear`` (gas and generation ratios), the forward premia are set each quarter to those ratios times
    the cap's expected costs (its wholesale cost less the premium), iterated with the wedges.
    """
    result = perfect_foresight(system, system, 1, shocks, QUARTERS, final)
    columns = [system.shocks.index(w) for w in levels.WEDGES]
    premia = [("eps_premg", "pgc", "premg"), ("eps_preme", "pgenh", "preme")]
    for _ in range(MAX_ITERATIONS):
        wedges = levels.wedge_paths(p, {v: result.series(v) for v in levels.NEEDED})
        new = np.column_stack([wedges[w] for w in levels.WEDGES])
        change = float(np.abs(new - shocks[:, columns]).max())
        shocks[:, columns] = new
        if fear is not None:
            for ratio, (shock, cost, premium) in zip(fear, premia, strict=True):
                target = ratio * (np.asarray(result.series(cost)) - np.asarray(result.series(premium)))
                eps = target - p["rhoprem"] * np.concatenate([[0.0], target[:-1]])
                col = system.shocks.index(shock)
                change = max(change, float(np.abs(eps - shocks[:, col]).max()))
                shocks[:, col] = eps
        result = perfect_foresight(system, system, 1, shocks, QUARTERS, final)
        if change < 1e-10:
            return result
    raise RuntimeError(f"price-level wedges did not converge (last change {change:.2e})")


def run(economy: str, mod, solution, price: str, path: str) -> pd.DataFrame:  # noqa: ANN001
    system = solution.system
    shock, world, rho = PRICES[price]
    shocks = np.zeros((QUARTERS, len(system.shocks)))
    shocks[:, system.shocks.index(shock)] = world_path(path, mod.parameters[rho])
    fear = fear_ratios() if path == "doubling_fear" else None
    result = known_path_with_wedges(system, solution.final, shocks, mod.parameters, fear)
    frame = pd.DataFrame({v: result.series(v) for v in [*AGGREGATES, *GROUPS, *DECILES, "pgw", "ppw"]})
    frame.insert(0, "quarter", np.arange(1, QUARTERS + 1))
    frame.insert(0, "path", path)
    frame.insert(0, "price", price)
    frame.insert(0, "economy", economy)
    return frame


def year(frame: pd.DataFrame, k: int) -> pd.Series:
    """Average over the k-th year after the shock (quarters 4k-3 to 4k)."""
    return frame[(frame["quarter"] > 4 * (k - 1)) & (frame["quarter"] <= 4 * k)].mean(numeric_only=True)


def summary_row(frame: pd.DataFrame, p: dict[str, float], economy: str, price: str, path: str) -> dict[str, object]:
    gdp = levy.nominal_gdp(GDP_YEAR)
    y1, y2 = year(frame, 1), year(frame, 2)
    end = frame[frame["quarter"] == 8].iloc[0]
    two = frame[frame["quarter"] <= 8].mean(numeric_only=True)
    world = PRICES[price][1]
    return {
        "economy": economy,
        "economy_label": ECONOMIES[economy],
        "price": price,
        "path": path,
        "path_label": f"World {price} prices {PATHS[path]}",
        "world_price_year_1_pct": round(100 * (math.exp(y1[world]) - 1), 1),
        "gdp_year_1_pct": round(100 * y1["ye"], 4),
        "gdp_year_2_pct": round(100 * y2["ye"], 4),
        "gdp_two_years_bn": round(two["ye"] * gdp, 2),
        "consumption_quarter_1_pct": round(100 * frame["c"].iloc[0], 4),
        "consumption_year_1_pct": round(100 * y1["c"], 4),
        "consumption_year_2_pct": round(100 * y2["c"], 4),
        "consumption_two_years_bn": round(two["c"] * p["cbar"] / p["ybar"] * gdp, 2),
        "investment_two_years_pct": round(100 * two["I"], 4),
        "employment_two_years_pct": round(100 * two["h"], 4),
        "real_wage_two_years_pct": round(100 * two["w"], 4),
        # prices as true percentage changes (the model's variables are log points)
        "household_electricity_price_quarter_1_pct": round(100 * (math.exp(frame["peh"].iloc[0]) - 1), 2),
        "household_electricity_price_year_1_pct": round(100 * (math.exp(y1["peh"]) - 1), 2),
        "household_gas_price_year_1_pct": round(100 * (math.exp(y1["pgh"]) - 1), 2),
        "business_gas_price_year_1_pct": round(100 * (math.exp(y1["pgb"]) - 1), 2),
        "wholesale_gas_price_year_1_pct": round(100 * (math.exp(y1["pg"]) - 1), 2),
        "oil_price_year_1_pct": round(100 * (math.exp(y1["pp"]) - 1), 2),
        "gas_generation_year_1_pct": round(100 * y1["qg"], 2),
        "gas_imports_year_1_pct": round(100 * y1["Mg"], 2),
        "oil_imports_year_1_pct": round(100 * y1["Mo"], 2),
        "cpi_inflation_peak_pp": round(100 * frame["pcdot4"].max(), 3),
        "bank_rate_peak_pp": round(400 * frame["rg"].max(), 3),
        "borrowing_two_years_bn": round(float(frame[frame["quarter"] <= 8]["psnb"].mean()) / p["ybar"] * gdp, 2),
        "debt_ratio_end_year_2_pp": round(100 * (end["bg"] / (4 * p["ybar"]) - p["debty"] * end["ye"]), 3),
    }


def decile_rows(frame: pd.DataFrame, economy: str, price: str, path: str) -> list[dict[str, object]]:
    cal = pd.read_csv(levy.CALIBRATION, index_col="group")
    two = frame[frame["quarter"] <= 8].mean(numeric_only=True)
    rows = []
    for j in range(1, NQ + 1):
        spend = cal.loc[j, "spending_bn"] * 1e9 / (cal.loc[j, "households_thousands"] * 1e3)
        rows.append(
            {
                "economy": economy,
                "price": price,
                "path": path,
                "decile": j,
                "consumption_two_years_pct": round(100 * two[f"cq_{j}"], 4),
                "consumption_two_years_gbp": round(two[f"cq_{j}"] * spend, 1),
                "real_income_two_years_pct": round(100 * two[f"ydq_{j}"], 4),
            }
        )
    return rows


def group_rows(frame: pd.DataFrame, economy: str, price: str, path: str) -> list[dict[str, object]]:
    two = frame[frame["quarter"] <= 8].mean(numeric_only=True)
    return [
        {
            "economy": economy,
            "price": price,
            "path": path,
            "group": g,
            "label": levy.FIRM_LABELS[g],
            "output_two_years_pct": round(100 * two[f"q_{g}"], 4),
            "exports_two_years_pct": round(100 * two[f"X_{g}"], 4),
            "employment_two_years_pct": round(100 * two[f"hne_{g}"], 4),
            "electricity_price_two_years_pct": round(100 * two[f"pe_{g}"], 3),
        }
        for g in FIRMS
    ]


class _Solved:
    def __init__(self, system, final) -> None:  # noqa: ANN001
        self.system, self.final = system, final


def main() -> None:
    frames, summary, deciles, groups, checks = [], [], [], [], []
    for economy in ECONOMIES:
        mod = model(economy)
        system = build_system(mod)
        final = solve(system)
        stable = final.info.n_stable == len(system.variables)
        checks.append({"economy": economy, "variables": len(system.variables), "stable": final.info.n_stable})
        if not stable:
            raise RuntimeError(f"Blanchard-Kahn fails in the {economy} economy")
        solved = _Solved(system, final)
        for price, path in RUNS:
            frame = run(economy, mod, solved, price, path)
            frames.append(frame)
            summary.append(summary_row(frame, mod.parameters, economy, price, path))
            deciles += decile_rows(frame, economy, price, path)
            groups += group_rows(frame, economy, price, path)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(OUT / "paths.csv", index=False, float_format="%.8g")
    table = pd.DataFrame(summary)
    base = table[table["economy"] == "2025"].set_index(["price", "path"])
    table["consumption_loss_vs_2025"] = [
        round(r["consumption_two_years_bn"] / base.loc[(r["price"], r["path"]), "consumption_two_years_bn"], 3)
        for _, r in table.iterrows()
    ]
    table.to_csv(OUT / "summary.csv", index=False)
    pd.DataFrame(deciles).to_csv(OUT / "deciles.csv", index=False)
    pd.DataFrame(groups).to_csv(OUT / "firm_groups.csv", index=False)
    pd.DataFrame(checks).to_csv(OUT / "stability.csv", index=False)
    cols = ["economy", "price", "path", "gdp_year_1_pct", "consumption_year_1_pct", "consumption_two_years_bn",
            "household_gas_price_year_1_pct", "household_electricity_price_year_1_pct", "cpi_inflation_peak_pp",
            "bank_rate_peak_pp"]  # fmt: skip
    with pd.option_context("display.width", 200):
        print(table[cols].to_string(index=False))


if __name__ == "__main__":
    main()
