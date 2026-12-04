# Methodology: Calibration

> **Implementation:** `calibrate.py` (logic in `src/climate_dsge/calibration.py`) → `outputs/parameters.csv`, `outputs/results.json` · **QA:** `review/` · **Run:** `python cli.py run --only calibration`

**Date:** December 2026 · **Parameter file:** [`../levy-reform/base_2025.mod`](../levy-reform/base_2025.mod), the 2025 base calibration that the model's calibration steps start from (`../levy-reform/methodology.md`) · **Units:** shares (0 to 1) unless stated; source data in £ million, current prices, 2024

## Claim

The data-based parameters of the base calibration (`base_2025.mod`) follow from 2024 UK national accounts and DUKES 2026 by the rules below, so anyone can rebuild them from the published files. They are set in two steps: 13 shares from the national accounts, then an electricity step that takes power stations' fuel bill from energy statistics and replaces three of the first step's values (alphaku, alphahu, Govbar).

## Mechanism

The model (Batten and Millard, 2024) has a non-energy sector, an electricity sector, households who buy refined products (petrol), gas and electricity, and imports of gas, oil and non-energy goods. Its steady state is set by cost and spending shares. Where those shares come from decides how strongly energy price shocks pass through to costs, prices and incomes.

## Summary of approach

1. **Non-energy firms.** Industries in the 2024 use table, less oil and gas extraction (B05 & B06), refining (C19), electricity (D351), gas distribution (D352_3) and owner-occupied housing (L68A). Their revenue is value added plus energy bought plus non-energy imports. Firms charge a markup of eta/(eta-1) over marginal cost (eta = 11, from the paper), so revenue/eta is pure profit; shares are of costs (revenue less profit), and profit is taken out of capital income. This removes double counting in Batten and Millard's original shares and the owner-occupied housing that the model does not have.
2. **Electricity.** Labour share is compensation of employees over output net of electricity bought from itself. The gas share counts gas bought through distribution and direct from producers. Capital is the residual.
3. **Households.** Energy share of spending excluding imputed rent (as in the CPI); refined products' and gas's shares of household energy.
4. **Import shares.** Net imports over use, 2023 to 2025 average, from DUKES 2026: gas from Table 4.1.1 (GWh), oil from Table 3.1.1 (thousand tonnes).
5. **Government.** Govbar is solved in closed form from the model's steady state so that government consumption is the 2024 share of GDP excluding owner-occupied housing (22.9%).
6. **Rounding.** Shares to 4 decimal places and import shares to 2, as written in the .mod file. Govbar uses the rounded shares and is rounded to 4 places.

Depreciation is a check, not a calibration: ONS capital stocks excluding dwellings give 10.4% a year (2015 to 2024), in line with the paper's 2.5% a quarter, which is kept.

## The electricity step

The first step's electricity shares take the electricity industry's gas purchases from the supply and use tables: £27.0bn in 2024, 30% of output net of own use. DUKES 5.6 and QEP 3.2.1 put power stations' gas bill at £6.3bn (179.6 TWh at 3.50p/kWh). The gap, £20.7bn, is taken to be gas resold by dual-fuel suppliers classed as electricity, and is removed from both gas purchases and output:

- fuel share = fuel bill / (output - own use - gas resold) = 0.0910; alphahu = compensation / the same = 0.1073; alphaku = 1 - alphahu - fuel share = 0.8017 (shares rounded to 4 places, alphaku the residual).
- mgen = gas-fired / total generation, 2024 (DUKES 5.6) = 0.3056.
- sgen 0.36, cfdt 0.15 and omegag 0.60 from `data/raw/electricity-market-2026/electricity_market.csv`, each with its source.
- Govbar re-matched to the same 2024 government share with these shares: 0.1711.

All seven are checked against `base_2025.mod` (critical) and written to `outputs/parameters_electricity.csv`.

## Key sources

| Source | What it provides | Units | URL/Access |
|---|---|---|---|
| ONS supply and use tables 1997 to 2024, Blue Book 2026 (2024 tables) | Intermediate use by industry, value added, household and other final demand, imports | £ million, current prices | [ONS dataset](https://www.ons.gov.uk/economy/nationalaccounts/supplyandusetables/datasets/inputoutputsupplyandusetables); file in `data/raw/ons-supply-use-tables-2026/manifest.md` |
| DESNZ, DUKES 2026 Table 4.1.1 (published 30 July 2026) | Gas imports, exports, total consumption | GWh | `data/raw/desnz-dukes-2026/manifest.md` |
| DESNZ, DUKES 2026 Table 3.1.1 | Oil inland deliveries and total net exports | thousand tonnes | `data/raw/desnz-dukes-2026/manifest.md` |
| ONS capital stocks and fixed capital consumption, 2025 edition, tables 2.1.1 and 3.1.1 | Net stock and consumption of fixed capital, total and dwellings (depreciation check) | £ billion; £ million | `data/raw/ons-capital-stocks-2025/manifest.md` |
| ONS series DFDK (Blue Book) | Investment in new dwellings, 2024 (investment share target) | £ million | `data/raw/ons-dfdk/manifest.md` |
| Batten and Millard (2024), BoE Staff Working Paper 1,064 | beta, delta and eta, kept as in the paper | | [Bank of England](https://www.bankofengland.co.uk/working-paper/2024/energy-and-climate-policy-in-a-dsge-model-of-the-united-kingdom) |

## Key assumptions

| Assumption | Rationale | Sensitivity |
|---|---|---|
| Markup eta/(eta-1) with eta = 11; revenue/eta is profit | Makes the steady state consistent with the model's price setting | Med: moves alphakq from 0.282 to 0.208 and alphab from 0.268 to 0.296 |
| Owner-occupied housing is outside the model | The model has no housing sector; imputed rent is excluded from the CPI | Med: changes alphakq, psie and the GDP shares |
| Import shares are 2023 to 2025 averages | Recent, past the 2022 LNG re-export spike, reflects declining North Sea output | High for world energy price shocks: these shares set the income loss |
| All imports are intermediates | Model structure (no imported consumption goods) | Explains part of the export overshoot below |
| Depreciation 2.5% a quarter | Paper's value; ONS data agree (10.4% a year excluding dwellings) | Low |

## Limitations

- One year (2024) of supply and use data; energy shares were unusual in 2022 and 2023.
- Steady-state shares of GDP still miss the data: consumption +3.0pp, investment +3.8pp, exports +4.2pp (government matches by construction). The export gap comes from treating all imports as intermediates.
- The steady state assumes balanced trade, so net foreign assets are zero.

## Sense checks

- Every calibrated value equals the value in `base_2025.mod` (critical; checked on every run), except the three the electricity step replaced, which are checked in that step.
- ONS depreciation is within 0.005 a quarter of the model's delta.
- Model steady-state shares of GDP are within 5 percentage points of 2024 data.
- Without the markup (eta infinite), the firm shares are pure cost shares (`tests/test_calibration.py`).

## Detailed code spec

Inputs (written by `data/build_calibration_inputs.py`): `sut_2024.csv` (table, row, column, value, cell), `dukes_gas.csv`, `dukes_oil.csv`, `capital_stocks.csv`, `dwellings_gfcf.csv`. Notation: IC(r, c) is intermediate use of product r by industry c; NE(r) = IC(r, total) - sum of IC(r, c) over the five excluded industries.

1. Non-energy firms: petroleum P = NE(CPA_C19); electricity E = NE(CPA_D351); gas G = NE(CPA_D352_3); energy EN = P + E + G; compensation, operating surplus and production taxes are NE of the value-added rows; non-energy imports M = total imports - imports of B05 & B06, C19 and D352_3. Revenue R = EN + COE + GOS + TAX + M.
2. Profit = R/eta; costs K = R - profit. alphaq = EN/K; psinp = P/EN; psing = G/EN; alphab = M/(K - EN); alphakq = (GOS + TAX - profit)/(K - EN).
3. Electricity (column D351): output net of own use Y = IC(output, D351) - IC(CPA_D351, D351); alphahu = IC(COE, D351)/Y; gas share = (IC(CPA_D352_3, D351) + IC(CPA_B05 & B06, D351))/Y; alphaku = 1 - alphahu - gas share.
4. Households (final demand, households column): psie = (C19 + D351 + D352_3 spending)/(total - imputed rent L68A); psip = C19/energy; psig = D352_3/energy.
5. mg_share = mean over 2023 to 2025 of (imports - exports)/total consumption; mo_share = mean of -(total net exports)/inland deliveries. Round to 2 places.
6. GDP excluding owner-occupied housing = households + NPISH + central and local government + GFCF + valuables + inventories + exports - imports - GVA of L68A. Government target g = government/GDP.
7. Govbar: with rounded shares, beta, delta and mcbar = (eta-1)/eta, solve `qbar = (A0 + g(1+a)/(1-g)) / ((1-A1) - g b/(1-g))`, `Govbar = (1-A1) - A0/qbar` (`climate_dsge.steady_state.govbar_for_government_share`). Round to 4 places.
8. Depreciation check: (CFC total - CFC dwellings)/1000 divided by (net stock total - net stock dwellings) at the end of the previous year, 2015 to 2024.
