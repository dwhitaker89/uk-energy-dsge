# ons-etb-fye2024: raw dataset manifest

- **Source:** ONS, The effects of taxes and benefits on household income, financial year ending 2024, reference tables
- **URL:** https://www.ons.gov.uk/peoplepopulationandcommunity/personalandhouseholdfinances/incomeandwealth/datasets/theeffectsoftaxesandbenefitsonhouseholdincomefinancialyearending2014
- **Retrieved:** 2026-11-27 by `data/fetch_sources.py` (sha256 2e38c169...bf73)
- **Licence:** Open Government Licence v3.0
- **Consumed by:** `models/levy-reform/calibrate_households.py` (income, taxes, benefits, council tax and spending shares by decile and quintile)
- **Files:** `etbreferencetablesfye202324final.xlsx`

## Dataset notes

Table 2a (quintiles of individuals ranked by equivalised household disposable income) gives original income by source, cash benefits, direct and indirect taxes and household size. Table 2b gives the same by decile (the model's households, and the income tax simulation), including council tax net of council tax benefit. Table 8 gives indirect taxes as a percentage of expenditure by quintile (the VAT exposure, `vstd`). Rows are found by label and section (`climate_dsge.quintiles.read_etb`), so a re-issued file with moved rows still parses; a renamed row fails loudly.

## Versions

- **v1 (2026-11-27, current):** FYE2024 final release.
