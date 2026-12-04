# cap-and-switching-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row of `inputs.csv` (Ofgem's price cap methodology, UCL on gas's price-setting share, the Low Carbon Contracts Company, and industrial gas demand elasticities)
- **Retrieved:** 2026-11-28, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `models/levy-reform/calibrate_retail.py` (the cap's lag weights, for the quarterly cap and the six-monthly cap before October 2022), `models/levy-reform/calibrate_switching.py` (`lamg`, firms' speed of fuel switching) and `models/levy-reform/backcast_2022.py` (the 2021-22 back-cast economy: gas's price-setting share and the CfD share of generation)
- **Files:** `inputs.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | value | use |
|---|---|---|
| cap_quarterly_* | 3-1.5-12 [3] | weights on past wholesale prices in households' bills since October 2022 (and in every scenario from 2026) |
| cap_six_monthly_* | 6-2-12 [6] | the same before October 2022 (2021-22 back-cast only) |
| cap_lag_*_months | 8 and 5 | checks: the mean lag of each set of weights should be close to Ofgem's figure |
| gas_sets_price_2021 | 0.98 | `omegag` in the 2021-22 back-cast economy (the 2025-26 economy keeps DESNZ's 0.60) |
| cfd_generation_twh | 22.66 | CfD share of generation in the 2021-22 back-cast economy, with DUKES 5.6's 2021 total |
| industrial_gas_elasticity_target | -0.2 | `lamg` is set so firms' gas use falls 0.2% in the first year for each 1% rise in their gas price |

The forward contracts Ofgem observes (the "12" in each formula) are not modelled: past spot prices stand in for the forward prices observed at the time.

## Versions

- **v1 (2026-11-28, current):** first compilation.
