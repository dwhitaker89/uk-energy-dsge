# desnz-quarterly-energy-prices: raw dataset manifest

- **Source:** [DESNZ, Prices of fuels purchased by major power producers (QEP table 3.2.1)](https://www.gov.uk/government/statistical-data-sets/prices-of-fuels-purchased-by-major-power-producers), published 29 September 2026
- **Retrieved:** 2026-11-27 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/power_gas_price.csv` → `models/calibration/calibrate.py` (the electricity step's fuel bill)
- **Files:** `table_321.xlsx`. [URL](https://assets.publishing.service.gov.uk/media/6ab54240734e2435f202f060/table_321.xlsx). SHA-256 `b58d7dc9dcb3313876b77f31af59a1e2b218b7872211550602fe024b5d57740c`

## Dataset notes

Sheet `3.2.1 (Annual)`, column `Major power producers: Natural gas (pence per kWh)`, current prices. 2024: 3.50p/kWh.

## Versions

- **v1 (2026-11-27, current):** release of 29 September 2026.
