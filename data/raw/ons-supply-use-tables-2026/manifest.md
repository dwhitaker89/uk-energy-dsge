# ons-supply-use-tables-2026: raw dataset manifest

- **Source:** [ONS, Input-output supply and use tables, 1997 to 2024, Blue Book 2026 edition](https://www.ons.gov.uk/economy/nationalaccounts/supplyandusetables/datasets/inputoutputsupplyandusetables)
- **Retrieved:** 2026-11-26; downloaded again by `data/fetch_sources.py` on 2026-11-27 (identical)
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `data/build_calibration_inputs.py` → `data/processed/calibration/sut_2024.csv` → `models/calibration/calibrate.py`; and directly by `models/levy-reform/calibrate_sectors.py` (firm groups: electricity, gas, oil, compensation, operating surplus, output and exports for every industry)
- **Files:** `supublicationtablesbb26.xlsx`, 3.2 MB. [URL](https://www.ons.gov.uk/file?uri=/economy/nationalaccounts/supplyandusetables/datasets/inputoutputsupplyandusetables/current/supublicationtablesbb26.xlsx) (the `current` path: a later edition will replace it). SHA-256 `716c9e023e95cad60d3ca6affb058540887f436ad21a2f3c0f8f01eec0bbeaa8`

## Dataset notes

£ million, current prices. Only the 2024 sheets are used: `Table 2 - Int Con 2024` (product rows by industry columns, then taxes, compensation, operating surplus, GVA and output rows), `Table 2 - Final Demand 2024` and `Table 1 - Supply 2024`. The build script finds rows by CPA code or label and columns by industry code or header, and records the cell of every value it extracts.

## Columns

- Intermediate: industries B05 & B06, C19, D351, D352_3, L68A and `Total intermediate demand`; products CPA_B05 & B06, CPA_C19, CPA_D351, CPA_D352_3; rows for taxes less subsidies on production, compensation of employees, gross operating surplus and mixed income, GVA, output
- Final demand: households, NPISH, central and local government, GFCF, valuables, changes in inventories, total exports of goods and services
- Supply: total imports of goods and services

## Versions

- **v1 (2026-11-26, current):** Blue Book 2026 edition.
