# fes-2035: raw dataset manifest

- **Source:** hand-compiled from NESO's Future Energy Scenarios 2025: Pathways to Net Zero (July 2025), Holistic Transition pathway, and one assumption for car fuel (named in `fes_2035.csv`)
- **Retrieved:** 2026-11-28, by hand from the report's text and tables (the FES data portal's CSVs refuse automated downloads; no download script; this file is committed)
- **Licence:** figures quoted from a public publication, with attribution
- **Consumed by:** `models/levy-reform/calibrate_demand.py` → `models/levy-reform/outputs/demand_2035.csv` and `outputs/electricity_sales_2035.csv` → `calibrate_households.py`, `calibrate_sectors.py`, `calibrate_finance.py` (2035 demand)
- **Files:** `fes_2035.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | 2024 | 2035 (Holistic Transition) | ratio |
|---|---|---|---|
| consumer electricity | 267 TWh | 388 TWh | 1.45 |
| industrial electricity | 74 | 98 | 1.32 |
| commercial electricity (general) plus data centres | 66 + 7.6 | 60 + 37 | 1.32 |
| households and transport (consumer total less industry and commercial) | 119.4 | 193 | 1.62 |
| residential gas | 301 | 218 (heating) | 0.72 |
| industrial gas | 106 | 50 | 0.47 |
| car fuel | | | 0.5 (assumption) |

Business electricity is industry plus commercial plus data centres; households take the rest of consumer demand, which also includes some commercial heat and fleet charging, so the household ratio is a little high. Commercial gas and business oil have no 2035 figure: business gas follows industry, and business oil stays a constant share of GDP. NESO also quotes 433 TWh for Holistic Transition in 2035 (2026 Thermal Constraints Update), which includes demand beyond consumers; the consumer figures above are used for consistency with 2024.

## Versions

- **v1 (2026-11-28, current):** first compilation.
