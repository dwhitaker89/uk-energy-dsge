# clean-supply-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row of `supply_inputs.csv` (LBNL for US DOE, Rubin et al., Glenk et al., INET Oxford, Grubler at IIASA, DESNZ, NESO); local shares and bounds are assumptions
- **Retrieved:** 2026-11-28, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `models/levy-reform/calibrate_supply.py` → `models/levy-reform/supply.mod` (learning by doing, the build lag check and who pays for curtailment); `review/sensitivity_cbp.py` (learning and curtailment bounds)
- **Files:** `supply_inputs.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | value | use |
|---|---|---|
| learning_rate | 0.15 (0.10, 0.20) | cost fall per doubling of deployment |
| local_share | 0.5 (0.25, 0.75) | share of learning that UK deployment drives |
| knowledge_depreciation | 0.10 a year | experience fades |
| build_period_years | 3 | investment decision to output (the model's `ttb` = 12 quarters) |
| curtailment_bill_share | 1 | bill payers pay for curtailed clean output; 0 = generators bear it (bound) |

## Versions

- **v1 (2026-11-28, current):** first compilation.
