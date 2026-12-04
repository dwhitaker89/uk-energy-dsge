# ons-family-spending-fye2025: raw dataset manifest

- **Source:** ONS, Family spending workbook 1: detailed expenditure and trends, financial year ending 2025
- **URL:** https://www.ons.gov.uk/peoplepopulationandcommunity/personalandhouseholdfinances/expenditure/datasets/familyspendingworkbook1detailedexpenditureandtrends
- **Retrieved:** 2026-11-27 by `data/fetch_sources.py` (sha256 af8d4a44...1076)
- **Licence:** Open Government Licence v3.0
- **Consumed by:** `models/levy-reform/calibrate_households.py` (energy spending shares by decile and quintile)
- **Files:** `workbook1detailedexpenditureandtrends.xlsx`

## Dataset notes

Tables 3.1E (deciles) and 3.1E5 (quintiles) of detailed expenditure by equivalised disposable income give weekly spending on electricity, gas, other fuels and road fuel. The quintile shares are rescaled so their spending-weighted means equal the aggregate energy shares (`psie`, `psip`, `psig`, after matching electricity to 2025 data); only the pattern across groups comes from these tables. The top decile's total is stored as text with a thousands separator.

## Versions

- **v1 (2026-11-27, current):** FYE2025 release.
