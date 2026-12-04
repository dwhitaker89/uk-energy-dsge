"""Extract the calibration inputs from the raw files into tidy CSVs (run by `python cli.py build`).

Reads data/raw/<source>/ (see each manifest.md) and writes data/processed/calibration/:

    sut_2024.csv          2024 supply and use values used by the calibration (£ million), with the
                          source cell of each value
    dukes_gas.csv         DUKES Table 4.1.1: gas imports, exports and total consumption (GWh)
    dukes_oil.csv         DUKES Table 3.1.1: oil total net exports and inland deliveries (kt)
    capital_stocks.csv    ONS net capital stock (£ billion) and consumption of fixed capital
                          (£ million), total assets and dwellings
    dwellings_gfcf.csv    ONS DFDK: investment in new dwellings (£ million)
    electricity_generation.csv  DUKES 5.6: gas burned by generators, gas-fired and total generation (GWh)
    power_gas_price.csv   DESNZ QEP 3.2.1: price of gas bought by major power producers (pence per kWh)
    electricity_market.csv  hand-compiled market figures, each with its source (copied from raw)

Rows and columns are found by product code, industry code, CDID or label, never by fixed cell
position, so a re-issued workbook with a different layout still reads correctly or fails loudly.
"""

from __future__ import annotations

import csv
import logging
import re
from collections.abc import Sequence
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.utils import get_column_letter

DATA = Path(__file__).resolve().parent
RAW, OUT = DATA / "raw", DATA / "processed" / "calibration"
SUT_FILE = RAW / "ons-supply-use-tables-2026" / "supublicationtablesbb26.xlsx"
GAS_FILE = RAW / "desnz-dukes-2026" / "DUKES_4.1.1.xlsx"
OIL_FILE = RAW / "desnz-dukes-2026" / "DUKES_3.1.1.xlsx"
CAPITAL_FILE = RAW / "ons-capital-stocks-2025" / "capitalstockstables2025.xlsx"
DFDK_FILE = RAW / "ons-dfdk" / "dfdk_bb.csv"
GENERATION_FILE = RAW / "desnz-dukes-2026" / "DUKES_5.6.xlsx"
QEP_FILE = RAW / "desnz-quarterly-energy-prices" / "table_321.xlsx"
MARKET_FILE = RAW / "electricity-market-2026" / "electricity_market.csv"
SUT_YEAR = 2024

INDUSTRIES = ("B05 & B06", "C19", "D351", "D352_3", "L68A")
IC_PRODUCTS = ("CPA_B05 & B06", "CPA_C19", "CPA_D351", "CPA_D352_3")
IC_LABELS = {
    "taxes_less_subsidies_on_production": ("taxes less subsidies on production",),
    "compensation_of_employees": ("compensation of employees",),
    "gross_operating_surplus": ("gross operating surplus",),
    "gross_value_added": ("gross value added", "gross valued added"),
    "output": ("total output at basic prices",),
}
FD_PRODUCTS = ("CPA_C19", "CPA_D351", "CPA_D352_3", "CPA_L68A")
FD_COLUMNS = {
    "households": "households",
    "npish": "non-profit institutions",
    "central_government": "central government",
    "local_government": "local government",
    "gfcf": "gross fixed capital formation",
    "valuables": "valuables",
    "inventories": "changes in inventories",
    "exports": "total exports of goods and services",
}
SUPPLY_PRODUCTS = ("CPA_B05 & B06", "CPA_C19", "CPA_D352_3")
CAPITAL_CDIDS = {
    ("2.1.1", "MJI2"): ("net_stock_total_bn", "total assets"),
    ("2.1.1", "MJF8"): ("net_stock_dwellings_bn", "total dwellings"),
    ("3.1.1", "NQAE"): ("cfc_total_m", "total assets"),
    ("3.1.1", "MJF6"): ("cfc_dwellings_m", "total dwellings"),
}
log = logging.getLogger("build")

Rows = list[tuple[object, ...]]


def norm(value: object) -> str:
    """Lower-case header text with notes ([note 2]) and line breaks removed."""
    text = re.sub(r"\[[^\]]*\]", " ", str(value or ""))
    return " ".join(text.lower().split())


def number(value: object, where: str) -> float:
    try:
        return float(str(value).replace(",", ""))
    except ValueError as err:
        raise ValueError(f"{where}: expected a number, found {value!r}") from err


def sheet_rows(path: Path, sheet: str) -> Rows:
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run `python cli.py fetch` first")
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return [tuple(r) for r in workbook[sheet].iter_rows(values_only=True)]
    finally:
        workbook.close()


def cell(rows: Rows, i: int, j: int) -> object:
    return rows[i][j] if j < len(rows[i]) else None


def find_row(rows: Rows, column: int, wanted: Sequence[str], exact: bool = False) -> int:
    for i, r in enumerate(rows):
        text = norm(cell(rows, i, column)) if column < len(r) else ""
        if (text in wanted) if exact else any(text.startswith(w) for w in wanted):
            return i
    raise KeyError(f"no row matching {list(wanted)}")


def find_column(rows: Rows, row: int, wanted: str, exact: bool = False) -> int:
    for j, value in enumerate(rows[row]):
        text = norm(value)
        if text == wanted or (not exact and text.startswith(wanted)):
            return j
    raise KeyError(f"no column matching {wanted!r} in row {row + 1}")


def sut_values() -> pd.DataFrame:
    records: list[dict[str, object]] = []

    def add(table: str, rows: Rows, sheet: str, i: int, row_key: str, j: int, column_key: str) -> None:
        address = f"'{sheet}'!{get_column_letter(j + 1)}{i + 1}"
        value = number(cell(rows, i, j), address)
        records.append({"table": table, "row": row_key, "column": column_key, "value": value, "cell": address})

    sheet = f"Table 2 - Int Con {SUT_YEAR}"
    ic = sheet_rows(SUT_FILE, sheet)
    code_row = next(i for i, r in enumerate(ic) if {"c19", "d351"} <= {norm(v) for v in r})
    columns = {code: find_column(ic, code_row, code.lower(), exact=True) for code in INDUSTRIES}
    columns["total"] = find_column(ic, code_row + 1, "total intermediate demand")
    rows = {code: find_row(ic, 0, [code.lower()], exact=True) for code in IC_PRODUCTS}
    rows |= {key: find_row(ic, 1, labels) for key, labels in IC_LABELS.items()}
    for row_key, i in rows.items():
        for column_key, j in columns.items():
            add("intermediate", ic, sheet, i, row_key, j, column_key)

    sheet = f"Table 2 - Final Demand {SUT_YEAR}"
    fd = sheet_rows(SUT_FILE, sheet)
    header = next(i for i, r in enumerate(fd) if any(norm(v) == "households" for v in r))
    columns = {key: find_column(fd, header, label) for key, label in FD_COLUMNS.items()}
    rows = {code: find_row(fd, 0, [code.lower()], exact=True) for code in FD_PRODUCTS}
    rows["total"] = find_row(fd, 1, ["total consumption"])
    for row_key, i in rows.items():
        for column_key, j in columns.items():
            add("final_demand", fd, sheet, i, row_key, j, column_key)

    sheet = f"Table 1 - Supply {SUT_YEAR}"
    sp = sheet_rows(SUT_FILE, sheet)
    header = next(i for i, r in enumerate(sp) if any(norm(v) == "total imports of goods and services" for v in r))
    j = find_column(sp, header, "total imports of goods and services", exact=True)
    rows = {code: find_row(sp, 0, [code.lower()], exact=True) for code in SUPPLY_PRODUCTS}
    rows["total"] = find_row(sp, 1, ["total"], exact=True)
    for row_key, i in rows.items():
        add("supply", sp, sheet, i, row_key, j, "imports")
    return pd.DataFrame.from_records(records)


def dukes_table(path: Path, sheet: str, wanted: dict[str, str]) -> pd.DataFrame:
    rows = sheet_rows(path, sheet)
    header = find_row(rows, 0, ["year"], exact=True)
    columns = {key: find_column(rows, header, label, exact=True) for key, label in wanted.items()}
    records = []
    for i in range(header + 1, len(rows)):
        year = cell(rows, i, 0)
        if not isinstance(year, int):
            continue
        record: dict[str, object] = {"year": year}
        for key, j in columns.items():
            value = cell(rows, i, j)
            record[key] = float(value) if isinstance(value, (int, float)) else float("nan")
        records.append(record)
    return pd.DataFrame.from_records(records)


def capital_stocks() -> pd.DataFrame:
    series: dict[str, dict[int, float]] = {}
    for (table, cdid), (name, label) in CAPITAL_CDIDS.items():
        rows = sheet_rows(CAPITAL_FILE, table)
        years_row = next(i for i, r in enumerate(rows) if norm(cell(rows, i, 1)) == "cdid")
        i = find_row(rows, 1, [cdid.lower()], exact=True)
        if not norm(cell(rows, i, 0)).startswith(label):
            raise ValueError(f"table {table}: CDID {cdid} is labelled {cell(rows, i, 0)!r}, expected {label!r}")
        series[name] = {
            int(str(cell(rows, years_row, j))): number(cell(rows, i, j), f"{table} {cdid}")
            for j in range(2, len(rows[years_row]))
            if str(cell(rows, years_row, j) or "").isdigit()
        }
    frame = pd.DataFrame(series)
    frame.index.name = "year"
    return frame.reset_index()


def dwellings_gfcf() -> pd.DataFrame:
    if not DFDK_FILE.exists():
        raise FileNotFoundError(f"{DFDK_FILE} is missing: run `python cli.py fetch` first")
    with DFDK_FILE.open(newline="", encoding="utf-8") as f:
        records = [
            {"year": int(r[0]), "gfcf_dwellings_m": number(r[1], "DFDK")}
            for r in csv.reader(f)
            if len(r) > 1 and re.fullmatch(r"\d{4}", r[0])
        ]
    return pd.DataFrame.from_records(records)


def electricity_generation() -> pd.DataFrame:
    """Gas burned, gas-fired generation and total generation by all generating companies, by year (GWh)."""
    rows = sheet_rows(GENERATION_FILE, "5.6 Annual summaries")
    header = find_row(rows, 0, ["generator type"], exact=True)
    gas = find_column(rows, header, "gas (thermal)", exact=True)
    total = find_column(rows, header, "total all sources")
    records: dict[int, dict[str, float]] = {}
    year = None
    for i, r in enumerate(rows):
        if m := re.match(r"Table 5\.6\.J (\d{4}) summary", str(r[0] or "")):
            year = int(m.group(1))
        elif year and norm(r[0]).startswith("all generating companies"):
            indicator = norm(cell(rows, i, 1))
            where = f"DUKES 5.6 {year} {indicator}"
            if indicator == "fuel used":
                records.setdefault(year, {})["gas_fuel_used_gwh"] = number(cell(rows, i, gas), where)
            elif indicator == "generation":
                rec = records.setdefault(year, {})
                rec["gas_generation_gwh"] = number(cell(rows, i, gas), where)
                rec["total_generation_gwh"] = number(cell(rows, i, total), where)
    frame = pd.DataFrame.from_dict(records, orient="index").rename_axis("year").reset_index()
    return frame[["year", "gas_fuel_used_gwh", "gas_generation_gwh", "total_generation_gwh"]]


def power_gas_price() -> pd.DataFrame:
    """Annual price of natural gas bought by major power producers (pence per kWh)."""
    rows = sheet_rows(QEP_FILE, "3.2.1 (Annual)")
    header = find_row(rows, 0, ["year"], exact=True)
    j = find_column(rows, header, "major power producers: natural gas (pence per kwh)")
    records = [
        {"year": int(str(r[0])), "gas_price_p_per_kwh": float(r[j])}
        for r in rows[header + 1 :]
        if str(r[0] or "").isdigit() and isinstance(r[j], (int, float))
    ]
    return pd.DataFrame.from_records(records)


def electricity_market() -> pd.DataFrame:
    """Hand-compiled market figures; every row must carry a value, a source and a URL."""
    frame = pd.read_csv(MARKET_FILE)
    required = ["name", "value", "unit", "source", "url", "retrieved"]
    if list(frame.columns) != required or frame[required].isna().any().any():
        raise ValueError(f"{MARKET_FILE}: needs columns {required}, all filled in")
    return frame


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = {
        "sut_2024.csv": sut_values(),
        "dukes_gas.csv": dukes_table(
            GAS_FILE,
            "Methane",
            {"imports_gwh": "imports", "exports_gwh": "exports", "total_consumption_gwh": "total consumption"},
        ),
        "dukes_oil.csv": dukes_table(
            OIL_FILE,
            "3.1.1",
            {"inland_deliveries_kt": "inland deliveries", "total_net_exports_kt": "total net exports"},
        ),
        "capital_stocks.csv": capital_stocks(),
        "dwellings_gfcf.csv": dwellings_gfcf(),
        "electricity_generation.csv": electricity_generation(),
        "power_gas_price.csv": power_gas_price(),
        "electricity_market.csv": electricity_market(),
    }
    for name, frame in outputs.items():
        if frame.empty:
            raise ValueError(f"{name}: nothing extracted")
        frame.to_csv(OUT / name, index=False, lineterminator="\n")
        log.info("wrote data/processed/calibration/%s (%d rows)", name, len(frame))


if __name__ == "__main__":
    main()
