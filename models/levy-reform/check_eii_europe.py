"""Energy-intensive output across Europe in the 2022 energy shock (Eurostat, ``data/raw/eurostat-eii-2026``).

How far did energy-intensive output (paper, chemicals, non-metallic minerals, basic metals) fall relative
to total manufacturing from 2021 to the end of 2024, and did it fall more where industrial gas or
electricity prices rose more? The mean relative fall across countries, 11%, is the target for plant
closures in ``calibrate_eii_cbp.py``; the UK's 27.4% is its bound.

Writes, in ``outputs/checks/``: ``eii_europe.csv`` (by country) and ``eii_europe_summary.csv`` (the
mean, slopes and correlations).

    python -I models/levy-reform/check_eii_europe.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW = ROOT / "data" / "raw" / "eurostat-eii-2026"
OUT = HERE / "outputs" / "checks"
EII = ("C17", "C20", "C23", "C24")
BASE, LATE = ("2021-Q1", "2021-Q2"), ("2024-Q3", "2024-Q4")  # ONS's window: 2021 to the end of 2024
PRICE_BASE, PRICE_PEAK = ("2021-S1",), ("2022-S2", "2023-S1")


def jsonstat(path: Path) -> pd.DataFrame:
    """A JSON-stat 2.0 dataset as a long table (one column per dimension, plus value)."""
    data = json.loads(path.read_text())
    dims, sizes = data["id"], data["size"]
    labels = [[k for k, _ in sorted(data["dimension"][d]["category"]["index"].items(), key=lambda kv: kv[1])]
              for d in dims]  # fmt: skip
    rows = []
    for flat, value in data["value"].items():
        position, index = int(flat), []
        for size in reversed(sizes):
            index.append(position % size)
            position //= size
        index.reverse()
        rows.append({**{d: labels[i][index[i]] for i, d in enumerate(dims)}, "value": value})
    return pd.DataFrame(rows)


def eii_europe() -> tuple[pd.DataFrame, pd.DataFrame]:
    prd = pd.concat([jsonstat(RAW / f"sts_inpr_q_{n}.json") for n in ("C", *EII, "C22")])
    prd = prd.pivot_table(index=["geo", "time"], columns="nace_r2", values="value").reset_index()

    def mean(times: tuple[str, ...]) -> pd.DataFrame:
        return prd[prd["time"].isin(times)].groupby("geo").mean(numeric_only=True)

    change = np.log(mean(LATE) / mean(BASE))

    def price(file: str) -> pd.Series:
        p = jsonstat(RAW / file).pivot_table(index="geo", columns="time", values="value")
        return np.log(p[list(PRICE_PEAK)].mean(axis=1) / p[list(PRICE_BASE)].mean(axis=1))

    countries = [g for g in change.index if len(g) == 2 and g != "UK"]
    out = change.loc[countries].copy()
    for s in (*EII, "C22"):
        out[f"rel_{s}"] = out[s] - out["C"]
    out["rel_eii"] = out[[f"rel_{s}" for s in EII]].mean(axis=1)
    out["gas_price_change"] = price("nrg_pc_203_gas.json")
    out["electricity_price_change"] = price("nrg_pc_205_electricity.json")
    out = out.dropna(subset=["rel_eii", "gas_price_change", "electricity_price_change"])
    rows = [{"statistic": "countries", "value": len(out)},
            {"statistic": "mean relative change, log points", "value": out["rel_eii"].mean()},
            {"statistic": "median relative change, log points", "value": out["rel_eii"].median()}]  # fmt: skip
    for col in ("gas_price_change", "electricity_price_change"):
        slope = np.polyfit(out[col], out["rel_eii"], 1)[0]
        correlation = np.corrcoef(out[col], out["rel_eii"])[0, 1]
        rows += [{"statistic": f"slope on {col}", "value": slope},
                 {"statistic": f"correlation with {col}", "value": correlation}]  # fmt: skip
    pool = out.reset_index().melt(id_vars=["geo", "gas_price_change"], value_vars=[f"rel_{s}" for s in EII],
                                  var_name="sector", value_name="rel").dropna()  # fmt: skip
    design = pd.get_dummies(pool["sector"], dtype=float)
    design["gas_price_change"] = pool["gas_price_change"]
    beta = np.linalg.lstsq(design.to_numpy(), pool["rel"].to_numpy(), rcond=None)[0]
    rows.append({"statistic": "pooled slope on gas_price_change, sector effects", "value": beta[-1]})
    return out, pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    countries, summary = eii_europe()
    countries.round(6).to_csv(OUT / "eii_europe.csv", index_label="geo")
    summary.to_csv(OUT / "eii_europe_summary.csv", index=False, float_format="%.6g")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
