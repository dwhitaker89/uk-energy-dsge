# ons-dfdk: raw dataset manifest

- **Source:** [ONS time series DFDK, GFCF: total economy: new dwellings excluding land, current prices](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/dfdk/bb), Blue Book dataset, release dated 30 October 2026
- **Retrieved:** 2026-11-27 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/dwellings_gfcf.csv` → `models/calibration/calibrate.py` (investment share of GDP excluding dwellings)
- **Files:** `dfdk_bb.csv`, annual, 1987 to 2025, £ million. [URL](https://www.ons.gov.uk/generator?format=csv&uri=/economy/grossdomesticproductgdp/timeseries/dfdk/bb). SHA-256 `f96704aba579c39c7871d77bcb2e79009c19b6eeab5b67e4ffb8f1488f5ad8ef` (changes at every ONS release)

## Dataset notes

Eight metadata rows, then `"year","value"` rows. Only 2024 is used (£114,103 million).

## Versions

- **v1 (2026-11-27, current):** release of 30 October 2026.
