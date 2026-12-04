# ons-sap-gas-2026: raw dataset manifest

- **Source:** [ONS, System Average Price (SAP) of gas](https://www.ons.gov.uk/economy/economicoutputandproductivity/output/datasets/systemaveragepricesapofgas) (official statistics in development; source: National Gas Transmission), published 26 November 2026
- **Retrieved:** 2026-11-28 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `models/levy-reform/backcast_2022.py` (the UK wholesale gas price path, 2021 to 2024)
- **Files:** `systemaveragepriceofgasdataset261126.xlsx`. [URL](https://www.ons.gov.uk/file?uri=/economy/economicoutputandproductivity/output/datasets/systemaveragepricesapofgas/2026/systemaveragepriceofgasdataset261126.xlsx). SHA-256 `301fdf63335ba6e96fe5bc37991561c5bcff7ae9f1bd78962e31ba9eff1d0912`

## Dataset notes

Sheet `2.Monthly SAP Gas`: monthly average SAP, pence per kWh, January 2018 to October 2026. The SAP is the average price of gas traded on the On-the-Day Commodity Market: a spot price, so it moves faster than the contracted prices most buyers pay.

## Versions

- **v1 (2026-11-28, current):** release of 26 November 2026.
