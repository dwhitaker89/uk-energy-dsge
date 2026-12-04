# ons-capital-stocks-2025: raw dataset manifest

- **Source:** [ONS, Capital stocks and fixed capital consumption, UK: 2025](https://www.ons.gov.uk/economy/nationalaccounts/uksectoraccounts/datasets/capitalstocksconsumptionoffixedcapital), released 27 November 2025
- **Retrieved:** 2026-11-27 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/capital_stocks.csv` → `models/calibration/calibrate.py` (depreciation check)
- **Files:** `capitalstockstables2025.xlsx`. [URL](https://www.ons.gov.uk/file?uri=/economy/nationalaccounts/uksectoraccounts/datasets/capitalstocksconsumptionoffixedcapital/current/capitalstockstables2025.xlsx) (the `current` path: a later edition will replace it). SHA-256 `71a995c315b016a507532bb16fd454494b3d4f4fce34fdeedd8beb25c9120de7`

## Dataset notes

Current prices, 1995 to 2024. Rows are found by CDID.

## Columns

- Table 2.1.1, net capital stock (£ billion): MJI2 total assets, MJF8 dwellings (excluding land)
- Table 3.1.1, consumption of fixed capital (£ million): NQAE total assets, MJF6 dwellings (excluding land)

## Versions

- **v1 (2026-11-27, current):** 2025 edition.
