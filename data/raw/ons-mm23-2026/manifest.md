# ons-mm23-2026: raw dataset manifest

- **Source:** [ONS, Consumer price inflation time series (MM23)](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/consumerpriceindices), full dataset as CSV
- **Retrieved:** 2026-11-28 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `models/levy-reform/backcast_2022.py` (household gas and electricity prices and CPI inflation, 2021 to 2023)
- **Files:** `mm23.csv`, 23 MB (not committed). [URL](https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/datasets/consumerpriceindices/current/mm23.csv) (the `current` path: changes at every ONS release). SHA-256 `e7530d25cc10716c515e58a549724eb8f1d1ed08725b8da5cd57fbede6f65c1f`

## Dataset notes

Series used: D7BT (CPI index, all items), D7G7 (CPI annual rate, all items), D7DT (CPI index, electricity), D7DU (CPI index, gas), CJXA and CJXB (CPI weights, electricity and gas, parts per 1,000). Monthly values are averaged to quarters.

## Versions

- **v1 (2026-11-28, current):** dataset as downloaded on 2026-11-28.
