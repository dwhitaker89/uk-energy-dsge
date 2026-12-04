# electricity-market-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row of `electricity_market.csv` (DESNZ, UKERC via Carbon Brief, Ember, Nesta from the Ofgem price cap)
- **Retrieved:** 2026-11-27, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/electricity_market.csv` → `models/calibration/calibrate.py` (sgen, cfdt, omegag); `models/levy-reform/calibrate_mix.py` reads `gas_sets_price_2030` for the 2030s mix
- **Files:** `electricity_market.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | value | what it is |
|---|---|---|
| wholesale_share_of_electricity_bill | 0.36 | wholesale costs in a typical household electricity bill (Nesta, Ofgem price cap, late 2025) |
| cfd_share_of_generation | 0.15 | GB generation on fixed-price CfDs, 2025 (Ember) |
| gas_sets_price_central | 0.60 | share of the time gas sets the price, 2026 (DESNZ) |
| gas_sets_price_high | 0.90 | same, 2025 (UKERC, via Carbon Brief) |
| gas_sets_price_2030 | 0.50 | same, 2030 projection (DESNZ) |
| wholesale_cfd_eligible_share | 0.33 | supply eligible for the wholesale CfD for existing generators (DESNZ) |

The two estimates of how often gas sets the price differ a lot (60% and 90%); the model uses DESNZ's as central and UKERC's as the high case.

## Versions

- **v1 (2026-11-27, current):** first compilation.
