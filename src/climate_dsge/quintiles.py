"""Household quintile and decile calibration (the distributional block of the model).

Reads the ONS Effects of Taxes and Benefits (ETB) reference tables, FYE 2024, and the ONS
Family Spending workbook 1, FYE 2025, and turns them into the shares the household block
needs: each income quintile's share of spending, labour income, capital income, transfers and
taxes; its energy budget shares; its exposure to VAT and to a basic-rate income tax change; and
its effective marginal tax rate.

Quintiles are of individuals ranked by equivalised household disposable income (ETB) and of
households ranked by equivalised disposable income (Family Spending). The two rankings differ
slightly; both are the ONS's standard quintiles.

The basic-rate incidence and marginal rates come from a small simulation on the ETB deciles,
not from microdata: each decile's taxable income is split equally between a number of
taxpayers chosen so that the 2023-24 income tax schedule reproduces the decile's income tax,
with log-normal dispersion around that income. It is an approximation, flagged as such.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

QUINTILES = ("Bottom", "2nd", "3rd", "4th", "Top")
DECILES = ("Bottom", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "Top")

# 2023-24 income tax and employee NICs (rest of the UK); Scottish rates are not modelled.
PERSONAL_ALLOWANCE = 12_570.0
BASIC_BAND = 37_700.0
ADDITIONAL_THRESHOLD = 125_140.0
TAPER_START = 100_000.0
MARGINAL_RATES = {"none": 0.0, "basic": 0.28, "higher": 0.42, "taper": 0.62, "additional": 0.47}
UC_TAPER = 0.55
UC_AWARD = 9_000.0  # assumed average annual UC award per claimant household, £
UC_IN_WORK = 0.4  # assumed share of UC households in work
DISPERSION = 0.5  # assumed log-normal dispersion of taxable income within an ETB decile
TAIL_CUT = 0.9  # Where a decile's Pareto tail, if it has one, starts (quantile within the decile)
_GRID = np.linspace(0.5 / 200, 1 - 0.5 / 200, 200)


def _number(value: object) -> float:
    """A table cell as a number; ONS suppression marks ('..', '-', '[x]') count as zero."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    try:
        return float(text)
    except ValueError:
        return 0.0


def read_etb(path: str | Path, sheet: str, columns: Sequence[str]) -> pd.DataFrame:
    """An ETB reference table as rows ``"section | item"`` by quintile or decile column.

    Raises:
        ValueError: the header row or a column is missing.
    """
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)[sheet].iter_rows(values_only=True))
    header = next(
        (i for i, r in enumerate(rows) if r and "Bottom" in [str(v).strip() for v in r if v is not None]),
        None,
    )
    if header is None:
        raise ValueError(f"{sheet}: no header row with 'Bottom'")
    names = [str(v).strip() if v is not None else "" for v in rows[header]]
    missing = [c for c in columns if c not in names]
    if missing:
        raise ValueError(f"{sheet}: columns not found: {missing}")
    index = [names.index(c) for c in columns]
    first_data = min(index)
    records: dict[str, list[float]] = {}
    section = ""
    for row in rows[header + 1 :]:
        if not row:
            continue
        labels = [str(v).strip() if v is not None else "" for v in row[:first_data]]
        if labels and labels[0]:
            section = labels[0]
        item = next((text for text in reversed(labels[1:]) if text), "")
        if not item:
            continue
        records[f"{section} | {item}"] = [_number(row[i]) for i in index]
    return pd.DataFrame.from_dict(records, orient="index", columns=list(columns))


def etb_row(table: pd.DataFrame, item: str, section: str | None = None) -> pd.Series:
    """The one row whose item label starts with ``item`` (and whose section starts with ``section``)."""
    hits = [
        key
        for key in table.index
        if key.split(" | ", 1)[1].lower().startswith(item.lower())
        and (section is None or key.split(" | ", 1)[0].lower().startswith(section.lower()))
    ]
    if len(hits) != 1:
        raise KeyError(f"expected one row for {item!r} (section {section!r}), found {hits}")
    return table.loc[hits[0]]


def read_family_spending_energy(path: str | Path, sheet: str = "3.1E5", groups: int = 5) -> pd.DataFrame:
    """Weekly spending per household by income group: electricity, gas, other fuels, road fuel, total.

    Reads the left-hand table of Family Spending table 3.1E5 (equivalised disposable income
    quintiles, ``groups=5``) or 3.1E (deciles, ``groups=10``). ``total`` is COICOP groups 1-12.
    """
    wanted = {"4.4.1": "electricity", "4.4.2": "gas", "4.4.3": "other_fuels", "7.2.2": "road_fuel", "1-12": "total"}
    rows = openpyxl.load_workbook(path, read_only=True, data_only=True)[sheet].iter_rows(values_only=True)
    out: dict[str, list[float]] = {}
    for row in rows:
        cells = list(row)
        codes = [str(c).strip() for c in cells[:3] if c is not None]
        code = next((c for c in codes if c in wanted), None)
        if code is None or wanted[code] in out:
            continue
        numbers = [
            _number(c)
            for c in cells[3:]
            if isinstance(c, (int, float)) or str(c).strip().replace(",", "").replace(".", "", 1).isdigit()
        ]
        if len(numbers) < groups + 1:
            raise ValueError(f"{sheet}: row {code} has fewer than {groups + 1} numbers")
        out[wanted[code]] = numbers[:groups]
    missing = set(wanted.values()) - set(out)
    if missing:
        raise ValueError(f"{sheet}: rows not found: {sorted(missing)}")
    return pd.DataFrame(out, index=pd.Index(range(1, groups + 1), name="group"))


def _tax_and_band(income: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Income tax, basic-band income and marginal rate (with employee NICs) per taxpayer."""
    tax, basic, _, rate = _tax_and_bands(income)
    return tax, basic, rate


def _tax_and_bands(income: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Income tax, basic-band and higher-band income, and marginal rate (with employee NICs) per taxpayer."""
    allowance = np.maximum(0.0, PERSONAL_ALLOWANCE - np.maximum(0.0, income - TAPER_START) / 2.0)
    taxable = np.maximum(0.0, income - allowance)
    basic = np.minimum(taxable, BASIC_BAND)
    higher = np.clip(taxable - BASIC_BAND, 0.0, ADDITIONAL_THRESHOLD - BASIC_BAND)
    additional = np.maximum(0.0, taxable - ADDITIONAL_THRESHOLD)
    tax = 0.20 * basic + 0.40 * higher + 0.45 * additional
    rate = np.select(
        [
            taxable <= 0,
            taxable <= BASIC_BAND,
            (income > TAPER_START) & (income < ADDITIONAL_THRESHOLD),
            taxable <= ADDITIONAL_THRESHOLD,
        ],
        [MARGINAL_RATES["none"], MARGINAL_RATES["basic"], MARGINAL_RATES["taper"], MARGINAL_RATES["higher"]],
        MARGINAL_RATES["additional"],
    )
    return tax, basic, higher, rate


def _grid(points: int = 200) -> np.ndarray:
    return _GRID if points == 200 else np.linspace(0.5 / points, 1 - 0.5 / points, points)


def _tail_shape(points: int, dispersion: float, tail: float) -> np.ndarray:
    """Log-normal body up to the ``TAIL_CUT`` quantile, Pareto (exponent ``tail``) above, before scaling."""
    from scipy.stats import norm

    grid = _grid(points)
    body = np.exp(dispersion * np.minimum(norm.ppf(grid), norm.ppf(TAIL_CUT)))
    return np.where(grid > TAIL_CUT, body * ((1 - TAIL_CUT) / (1 - grid)) ** (1 / tail), body)


def _draws(
    mean_income: float, dispersion: float = DISPERSION, points: int = 200, tail: float | None = None
) -> np.ndarray:
    """Incomes at ``points`` quantiles with the given mean: log-normal with log standard deviation ``dispersion``
    or, if ``tail`` is given, log-normal up to the ``TAIL_CUT`` quantile and Pareto with exponent ``tail``
    above it, scaled so that the mean on the grid is ``mean_income``."""
    from scipy.stats import norm

    if tail is None:
        return mean_income * np.exp(dispersion * norm.ppf(_grid(points)) - dispersion**2 / 2.0)
    shape = _tail_shape(points, dispersion, tail)
    return mean_income * shape / shape.mean()


def _taxable(income: np.ndarray) -> np.ndarray:
    """Taxable income after the (tapered) personal allowance."""
    allowance = np.maximum(0.0, PERSONAL_ALLOWANCE - np.maximum(0.0, income - TAPER_START) / 2.0)
    return np.maximum(0.0, income - allowance)


def _share_above(
    threshold: float, mean_income: float, dispersion: float, points: int = 200, tail: float | None = None
) -> float:
    """Share of the distribution behind ``_draws`` above ``threshold``: exact, so smooth in the parameters (a count
    of draws moves in steps, which a calibration cannot use). With a tail, the scale is the grid's, as in
    ``_draws``."""
    from scipy.stats import norm

    if tail is None:
        return float(norm.sf((np.log(threshold / mean_income) + dispersion**2 / 2.0) / dispersion))
    scale = mean_income / _tail_shape(points, dispersion, tail).mean()
    cut = scale * np.exp(dispersion * norm.ppf(TAIL_CUT))
    if threshold > cut:
        return float((1 - TAIL_CUT) * (cut / threshold) ** tail)
    return float(norm.sf(np.log(threshold / scale) / dispersion))


@dataclass(frozen=True)
class DecileTax:
    """Simulated income tax facts for one ETB decile (per household, £ a year)."""

    taxpayers: float
    income_tax: float
    basic_rate_1p: float
    basic_marginal_share: float
    marginal_rate: float
    higher_rate_1p: float = 0.0  # Static cost of 1p on the higher rate, £ a household a year
    higher_marginal_share: float = 0.0  # Income-weighted exposure of the margin to the higher rate
    # For checks against HMRC (per household, no Universal Credit adjustment): taxpayers by the highest rate
    # they pay, and the income in each band
    taxpayers_any: float = 0.0
    taxpayers_higher: float = 0.0
    taxpayers_additional: float = 0.0
    basic_band_income: float = 0.0
    higher_band_income: float = 0.0
    additional_band_income: float = 0.0


def simulate_decile(
    taxable_income: float,
    income_tax: float,
    uc: float,
    dispersion: float = DISPERSION,
    points: int = 200,
    tail: float | None = None,
) -> DecileTax:
    """Taxpayers per household, the static cost of 1p on the basic rate, and marginal rates.

    Taxpayers per household are chosen so that the simulated income tax matches ``income_tax``.
    Marginal rates are income-weighted. Households on Universal Credit in work (estimated from
    the decile's UC receipts) keep 45p of each pound, so their marginal rate rises and their
    exposure to a basic-rate change falls by the UC taper. ``dispersion`` is the log standard
    deviation of taxable income within the decile (0.5, an assumption, unless calibrated); ``tail``,
    if given, is the exponent of a Pareto tail above the decile's ``TAIL_CUT`` quantile.
    """

    def simulated_tax(n: float) -> float:
        tax, _, _ = _tax_and_band(_draws(taxable_income / n, dispersion, points, tail))
        return n * float(tax.mean())

    lo, hi = 0.3, 4.0
    if simulated_tax(lo) <= income_tax:
        n = lo
    elif simulated_tax(hi) >= income_tax:
        n = hi
    else:
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if simulated_tax(mid) > income_tax else (lo, mid)
        n = 0.5 * (lo + hi)
    incomes = _draws(taxable_income / n, dispersion, points, tail)
    tax, basic, higher, rate = _tax_and_bands(incomes)

    def above(threshold: float) -> float:
        return _share_above(threshold, taxable_income / n, dispersion, points, tail)

    taxable = _taxable(incomes)
    weights = incomes / incomes.sum()
    in_basic = (rate == MARGINAL_RATES["basic"]).astype(float)
    # 1p on the higher rate raises the marginal rate by 1p in the higher band and by 1.5p in the
    # personal allowance taper (where each pound also withdraws 50p of allowance taxed at the higher rate)
    on_higher = (rate == MARGINAL_RATES["higher"]) + 1.5 * (rate == MARGINAL_RATES["taper"])
    uc_share = min(uc / UC_AWARD, 1.0) * UC_IN_WORK
    marginal = float(weights @ rate)
    marginal = (1 - uc_share) * marginal + uc_share * (1 - (1 - marginal) * (1 - UC_TAPER))
    exposure = float(weights @ in_basic) * (1 - UC_TAPER * uc_share)
    return DecileTax(
        taxpayers=n,
        income_tax=n * float(tax.mean()),
        basic_rate_1p=0.01 * n * float(basic.mean()) * (1 - UC_TAPER * uc_share),
        basic_marginal_share=exposure,
        marginal_rate=marginal,
        higher_rate_1p=0.01 * n * float(higher.mean()) * (1 - UC_TAPER * uc_share),
        higher_marginal_share=float(weights @ on_higher) * (1 - UC_TAPER * uc_share),
        # taxable income rises with income, so the bands start at fixed incomes: £12,570, £50,270 and £125,140
        taxpayers_any=n * above(PERSONAL_ALLOWANCE),
        taxpayers_higher=n * (above(PERSONAL_ALLOWANCE + BASIC_BAND) - above(ADDITIONAL_THRESHOLD)),
        taxpayers_additional=n * above(ADDITIONAL_THRESHOLD),
        basic_band_income=n * float(basic.mean()),
        higher_band_income=n * float(higher.mean()),
        additional_band_income=n * float(np.maximum(0.0, taxable - ADDITIONAL_THRESHOLD).mean()),
    )


def taxable_income(table: pd.DataFrame) -> pd.Series:
    """Taxable income per household: earnings, pensions and half of investment and other income."""
    return (
        etb_row(table, "Wages and salaries")
        + etb_row(table, "Self-employment income")
        + etb_row(table, "Private pensions")
        + etb_row(table, "State Pension")
        + 0.5 * etb_row(table, "Investment income")
        + 0.5 * etb_row(table, "Other income")
    )


def _per_decile(value: object, n: int) -> list:
    if value is None or np.isscalar(value):
        return [None if value is None else float(value)] * n
    return [None if v is None else float(v) for v in value]


def decile_taxes(
    deciles: pd.DataFrame,
    dispersion: float | Sequence[float] = DISPERSION,
    points: int = 200,
    tail: float | Sequence[float | None] | None = None,
) -> pd.DataFrame:
    """Simulated income tax facts for each ETB decile (per household).

    ``dispersion`` is one log standard deviation for every decile or one per decile, and ``tail`` an optional
    Pareto exponent for every decile or per decile (``None`` for none): the higher rate's calibration.
    """
    income = taxable_income(deciles)
    tax = etb_row(deciles, "Income Tax")
    uc = etb_row(deciles, "Universal Credit")
    spread, tails = _per_decile(dispersion, len(deciles.columns)), _per_decile(tail, len(deciles.columns))
    records = [
        simulate_decile(income[d], tax[d], uc[d], spread[k], points, tails[k]).__dict__
        for k, d in enumerate(deciles.columns)
    ]
    frame = pd.DataFrame(records, index=pd.Index(range(1, 11), name="decile"))
    frame["households"] = etb_row(deciles, "Number of households").to_numpy()
    earnings = etb_row(deciles, "Wages and salaries") + etb_row(deciles, "Self-employment income")
    frame["labour_income"] = earnings.to_numpy()
    frame["etb_income_tax"] = tax.to_numpy()
    return frame


def taxpayer_draws(
    deciles: pd.DataFrame,
    dispersion: float | Sequence[float] = DISPERSION,
    points: int = 200,
    tail: float | Sequence[float | None] | None = None,
) -> pd.DataFrame:
    """The simulated people behind ``decile_taxes``, for checks against HMRC's distribution of taxpayers.

    One row per quantile per decile: income before the personal allowance (£ a year), income tax, marginal rate
    (with employee NICs, as ``MARGINAL_RATES``) and weight (thousands of people in the UK). No Universal Credit
    adjustment. People with income below the personal allowance are included, with no tax.
    """
    sim = decile_taxes(deciles, dispersion, points, tail)
    income = taxable_income(deciles)
    spread, tails = _per_decile(dispersion, len(deciles.columns)), _per_decile(tail, len(deciles.columns))
    frames = []
    for k, d in enumerate(deciles.columns):
        n = float(sim["taxpayers"].iloc[k])
        draws = _draws(income[d] / n, spread[k], points, tails[k])
        tax, _, _, rate = _tax_and_bands(draws)
        weight = float(sim["households"].iloc[k]) * n / points
        frames.append(pd.DataFrame({"decile": k + 1, "income": draws, "tax": tax, "rate": rate, "weight": weight}))
    return pd.concat(frames, ignore_index=True)


def scale_energy_shares(
    spending: pd.DataFrame, spending_weights: pd.Series, psie: float, psip: float, psig: float
) -> pd.DataFrame:
    """Quintile energy shares rescaled so the spending-weighted means equal the base aggregates.

    ``spending`` is Family Spending per household by quintile (electricity, gas, other fuels,
    road fuel, total). Oil products (road fuel plus other fuels) map to the base calibration's refined products.
    Each share is scaled by one factor, which keeps the gradient across quintiles; electricity
    is the remainder, so its weighted mean is ``1 - psip - psig`` automatically.

    Returns:
        Columns ``psie``, ``psip``, ``psig`` and ``psiel`` by quintile.
    """
    energy = spending["electricity"] + spending["gas"] + spending["other_fuels"] + spending["road_fuel"]
    out = pd.DataFrame(index=spending.index)
    out["psie"] = energy / spending["total"]
    out["psie"] *= psie / float(spending_weights @ out["psie"])
    oil = (spending["road_fuel"] + spending["other_fuels"]) / energy
    gas = spending["gas"] / energy
    energy_weights = spending_weights * out["psie"] / float(spending_weights @ out["psie"])
    out["psip"] = oil * psip / float(energy_weights @ oil)
    out["psig"] = gas * psig / float(energy_weights @ gas)
    out["psiel"] = 1.0 - out["psip"] - out["psig"]
    if (out["psiel"] <= 0).any():
        raise ValueError("rescaled oil and gas shares leave no room for electricity")
    return out


def to_deciles(quintile_values: np.ndarray | list[float]) -> np.ndarray:
    """Decile values from quintile values: linear through the quintile midpoints, ends extended
    with the neighbouring slope, then shifted so each pair of deciles averages its quintile."""
    q = np.asarray(quintile_values, dtype=float)
    if q.shape != (5,):
        raise ValueError("expected five quintile values")
    d = np.interp(np.arange(1, 11), np.array([1.5, 3.5, 5.5, 7.5, 9.5]), q)
    d[0] = q[0] + (q[0] - q[1]) / 4
    d[-1] = q[-1] - (q[-2] - q[-1]) / 4
    pairs = d.reshape(5, 2)
    pairs += (q - pairs.mean(axis=1))[:, None]
    return pairs.ravel()
