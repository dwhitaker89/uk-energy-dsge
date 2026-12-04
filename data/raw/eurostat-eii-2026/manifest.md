# eurostat-eii-2026: raw dataset manifest

- **Source:** Eurostat dissemination API: `sts_inpr_q` (production in industry, quarterly, seasonally and calendar adjusted, 2021 = 100) for total manufacturing (C) and paper (C17), chemicals (C20), rubber and plastics (C22), other non-metallic minerals (C23) and basic metals (C24); `nrg_pc_203` (gas prices for non-household consumers, band 100,000 to 999,999 GJ, excluding taxes, euro per kWh) and `nrg_pc_205` (electricity prices for non-household consumers, band 20,000 to 69,999 MWh, excluding taxes), half-yearly
- **Retrieved:** 2026-11-28 by `data/fetch_sources.py` (Eurostat revises these series, so a refetch may change the hashes)
- **Licence:** Eurostat copyright notice: reuse permitted with acknowledgement of the source
- **Consumed by:** `models/levy-reform/check_eii_europe.py`: energy-intensive output's mean fall across European countries in 2022 (the target for plant closures in `calibrate_eii_cbp.py`), and whether it fell more where industrial energy prices rose more
- **Files:** `sts_inpr_q_C.json`, `sts_inpr_q_C17.json`, `sts_inpr_q_C20.json`, `sts_inpr_q_C22.json`, `sts_inpr_q_C23.json`, `sts_inpr_q_C24.json`, `nrg_pc_203_gas.json`, `nrg_pc_205_electricity.json` (JSON-stat 2.0). URLs and SHA-256 in `data/fetch_sources.py`.

## Dataset notes

Energy-intensive output is the simple average of C17, C20, C23 and C24 (ONS's four groups, with C22 shown separately), each relative to total manufacturing, from 2021 H1 to 2024 H2 (the ONS window). Price changes are from 2021 S1 to the average of 2022 S2 and 2023 S1. Countries are those with both series; the UK is not in these data after 2020.

## Versions

- **v1 (2026-11-28, current):** retrieved 28 November 2026.
