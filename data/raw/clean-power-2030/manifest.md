# clean-power-2030: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row of `clean_power_2030.csv` (NESO, Ember, Newbery and Chyong at the Cambridge EPRG)
- **Retrieved:** 2026-11-28, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `models/levy-reform/calibrate_mix.py` → `models/levy-reform/mix_2030s.mod` (mgen, cfdt and the gas fuel share in uk_energy_dsge.mod). The share of the time gas sets the price in 2030 (0.50, DESNZ) is read from `electricity-market-2026`.
- **Files:** `clean_power_2030.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | value | what it is |
|---|---|---|
| gas_share_of_generation_2030 | 0.05 | unabated gas in GB generation with Clean Power 2030 met, typical weather year (NESO) |
| cfd_share_of_generation_2030 | 0.36 | GB generation on fixed-price CfDs in 2030, rounds 1 to 7 (Ember) |
| marginal_curtailment_offshore_wind_2030 | 0.215 | share of an extra offshore wind MWh curtailed in a 94% clean 2030 system (Newbery and Chyong) |

The last row is not used in the calibration. It is context for the share of extra clean output that displaces gas (0.5, with bounds 0.25 and 1): curtailment alone leaves about four-fifths of an extra MWh delivered, but in a 95% clean system gas runs mainly in windless winter spells, so much of the delivered output meets demand when gas is not running.

## Versions

- **v1 (2026-11-28, current):** first compilation.
