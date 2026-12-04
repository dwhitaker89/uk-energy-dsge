# retail-energy-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row of `retail_energy.csv` (Nesta on Ofgem's price cap, Ofgem, DESNZ Quarterly Energy Prices, Energy UK)
- **Retrieved:** 2026-11-28, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `models/levy-reform/calibrate_retail.py` → `models/levy-reform/retail.mod` (the wholesale share of businesses' gas prices; an alternative household gas share)
- **Files:** `retail_energy.csv`: name, value, unit, source, url, retrieved

## Dataset notes

| name | value | use |
|---|---|---|
| household_gas_wholesale_share | 0.44 of the bill including VAT | `wgh` = 0.44 x 1.05 = 0.462 of the bill before VAT: how far households' gas price moves with the wholesale price |
| household_gas_vat | 5% | converts the share to the price before VAT (VAT moves in proportion) |
| power_producers_gas_price_q4_2025 | 3.1p/kWh | wholesale benchmark |
| manufacturing_gas_price_q4_2025 | 3.5p/kWh (excluding CCL) | `wgb` = 3.1 / 3.5 = 0.886: how far businesses' gas price moves with the wholesale price |
| cap_lag_quarters | 1 | Not read: the cap's lag comes from Ofgem's formula (`data/raw/cap-and-switching-2026/`) |

Manufacturers pay close to wholesale; smaller businesses' gas bills have a larger non-wholesale share, so `wgb` is an upper bound for all firms.

## Versions

- **v1 (2026-11-28, current):** first compilation.

Households' wholesale shares come from Ofgem's cap model (`data/raw/ofgem-cap-2026/`); `household_gas_wholesale_share` and `household_gas_vat` here give an alternative household gas share only (`calibrate_retail.v15_wgh`).
