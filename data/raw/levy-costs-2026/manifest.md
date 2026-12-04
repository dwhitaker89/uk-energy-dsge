# levy-costs-2026: raw dataset manifest

- **Source:** hand-compiled from DESNZ publications named in each row (RO and FiT indexation analytical annexes, Energy Trends 5.2, domestic and non-domestic price tables, RO level calculation 2026-27), HMRC's direct effects of illustrative tax changes (June 2025) and ONS GDP (YBHA)
- **Retrieved:** 2026-11-27, by hand (no download script; these files are committed)
- **Licence:** Open Government Licence v3.0
- **Consumed by:** `models/levy-reform/calibrate_households.py` (levy path, `slev`, electricity spending targets, tax yields, debt; it reads the electricity sales file scaled to 2035 demand by `calibrate_demand.py`, `outputs/electricity_sales_2035.csv`, and `calibrate_supply.py` reads the fiscal growth rate), `models/levy-reform/calibrate_sectors.py` (electricity prices and exemptions by firm group, the CfD and capacity market path) and `models/levy-reform/funding.py` (cost check)
- **Files:**
  - `levy_costs.csv`: fiscal_year, RO and FiT costs (£bn, 2024-25 prices), status, source, url, retrieved
  - `electricity_sales.csv`: name, value, unit, source, url, retrieved
  - `fiscal_parameters.csv`: name, value, unit, source, url, retrieved
  - `cfd_cm_costs.csv`: fiscal_year, CfD and capacity market levies (£bn, nominal), status, source, url, retrieved

## Dataset notes

| File | What it holds | How it is used |
|---|---|---|
| levy_costs.csv | RO cost to 2036-37 (scheme closes 31 March 2037) and FiT cost to 2043-44 | Levy removed each year (from 2029-30), divided by retail revenue grown with real GDP, gives the `dlev` path |
| electricity_sales.csv | 2025 consumption (96.2 TWh domestic, 275.5 TWh final), 2025-26 domestic bill, non-domestic price, EII exemption, Budget 2025's 75% domestic RO share, BICS (up to £600m a year at £35-40/MWh, to 2034-35) | Retail revenue (£71.7bn excl. VAT; £29.0bn domestic), which also sets the 2025 electricity spending (households incl. VAT 0.99% of GDP, businesses 1.39%) |
| cfd_cm_costs.csv | CfD and capacity market levies, 2029-30 to 2031-32 (OBR October 2026 receipts table 4.20, verified on 2026-11-28; the spreadsheet is in `data/raw/obr-efo-oct-2026/`) | The extension variant: both levies also come off bills; held at the 2031-32 level in real terms after that |
| fiscal_parameters.csv | HMRC 1p basic rate (£8,250m) and 1pp VAT (£9,200m) for 2027-28; 2025-26 GDP; from the OBR's October 2026 EFO text: nominal growth, debt, the debt interest ready reckoner and headroom against the fiscal rules | Instrument yields as shares of GDP; debt and repricing; the fiscal rule check |

Two rows of `electricity_sales.csv` give the manufacturing electricity and gas prices in Q4 2025 (16.8p and 3.5p per kWh, DESNZ QEP March 2026), used for the energy-intensive group's electricity price and the industrial electrification running-cost ratio.

Assumptions in these files, not data: the FiT tail after the published years declines linearly to zero by 2043-44; real growth 1.5% a year; the BICS volume (£600m / £37.5 per MWh, about 16 TWh) is an upper bound. The EFO figures come from its text (the detailed tables redirected to an access page here), so they are flagged for checking against the tables.

## Versions

- **v1 (2026-11-27):** first compilation.
- **v2 (2026-11-27):** `real_growth` added to `fiscal_parameters.csv`.
- **v3 (2026-11-27):** nominal growth, debt and repricing replaced with October 2026 EFO figures; headroom rows and BICS rows added.
- **v4 (2026-11-27):** firm-group inputs: manufacturing electricity and gas prices; `cfd_cm_costs.csv` (flagged to verify).
- **v5 (2026-11-28, current):** `cfd_cm_costs.csv` verified against the OBR's receipts spreadsheet (table 4.20) and set to its values to three decimals (the earlier one-decimal values matched).
