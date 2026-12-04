# desnz-dukes-2026: raw dataset manifest

- **Source:** [DESNZ, Digest of UK Energy Statistics (DUKES) 2026](https://www.gov.uk/government/collections/digest-of-uk-energy-statistics-dukes), published 30 July 2026
- **Retrieved:** 2026-11-26; downloaded again by `data/fetch_sources.py` on 2026-11-27 (identical)
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/dukes_gas.csv`, `dukes_oil.csv`, `electricity_generation.csv` → `models/calibration/calibrate.py` (mg_share, mo_share; the electricity step's fuel share and mgen)
- **Files:**
  - `DUKES_4.1.1.xlsx`: Table 4.1.1, methane (natural gas) production and consumption, GWh, 1970 to 2025. [URL](https://assets.publishing.service.gov.uk/media/6a69f47e701b2d693e5b9420/DUKES_4.1.1.xlsx). SHA-256 `65e4c5d42186eeb75fa181c8ff91427d6b524a9816530e8d8d5645f3d921b880`
  - `DUKES_3.1.1.xlsx`: Table 3.1.1, crude oil and petroleum products, thousand tonnes, 1970 to 2025. [URL](https://assets.publishing.service.gov.uk/media/6a69f0c74dda8076771a4340/DUKES_3.1.1.xlsx). SHA-256 `bfbf0f8c59e9c9e4847d622a427d4f7702b22c115ff85966f88b4cdba9acf8d2`

  - `DUKES_5.6.xlsx`: Table 5.6, electricity fuel use, generation and supply, GWh, 1996 to 2025 (sheet `5.6 Annual summaries`, rows for all generating companies). [URL](https://assets.publishing.service.gov.uk/media/6a6a3616862aaf18d9c629eb/DUKES_5.6.xlsx). SHA-256 `1335dce766c36a3fa4a27be2ad951292b994877998839a9fdb21670957d30d64`. Retrieved 2026-11-27.

## Dataset notes

Gas: from 2000 imports and exports are physical flows (break in series); methane includes colliery methane. Oil: a minus sign in the net export columns means net imports; inland deliveries exclude fuel used in refineries.

## Columns

- Table 4.1.1 sheet `Methane`: `Imports`, `Exports`, `Total consumption` (GWh)
- Table 3.1.1 sheet `3.1.1`: `Inland deliveries`, `Total net exports` (thousand tonnes)

## Versions

- **v1 (2026-11-26, current):** DUKES 2026 edition (Table 5.6 added 2026-11-27).
