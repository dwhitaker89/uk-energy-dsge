# ofgem-cap-2026: raw dataset manifest

- **Source:** [Ofgem, Energy price cap (default tariff) levels](https://www.ofgem.gov.uk/energy-policy-and-regulation/policy-and-regulatory-programmes/energy-price-cap-default-tariff-policy/energy-price-cap-default-tariff-levels): the pre-levelised rates model for 1 January to 31 March 2027 (published November 2026)
- **Retrieved:** 2026-11-28 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** `models/levy-reform/calibrate_retail.py` (households' wholesale shares of gas and electricity costs; the quarterly cap components used by the back-cast, `outputs/cap_components.csv`)
- **Files:** `default-tariff-cap-level.xlsx`. [URL](https://www.ofgem.gov.uk/sites/default/files/2026-11/default-tariff-cap-level.xlsx). SHA-256 `77987f19d73edc98c3f78620e0780e38c1e7d63fe507cdc6b3a20ad450f037c7`

## Dataset notes

Sheet `1b Historical level tables`: the cap's components for every period from April 2017 (indicative before January 2019) to March 2027, in £ a year excluding VAT, GB averages. There are blocks for each payment method (Other Payment Method, Standard Credit, PPM) and for nil and typical consumption. Within each block, fuels sit side by side (32 columns each): single-rate electricity, multi-register electricity, gas, and dual fuel (implied). Typical consumption is the value that applied at the time (sheet `Notes`): 3.1 MWh single-rate electricity and 12 MWh gas from April 2018 to December 2025, 2.7 and 11.5 from January 2026, and 2.5 and 9.5 from July 2026. The series therefore break in 2026, after the back-cast window. The Other Payment Method block at these values differs from the headline direct-debit caps published at the time (for example £4,414 dual fuel in January-March 2023, against Ofgem's headline £4,279), but its changes over time are close (×4.10 from winter 2020-21 to January-March 2023, against ×4.11).

Components: DF (direct fuel: the wholesale cost allowance, priced from forward prices for the delivery period), CM (capacity market, electricity), AA (adjustment allowance, including supplier-failure and backwardation costs), PC (policy costs), NC (network costs), OC, SMNCC, IC, PAAC, PAP, CO, DRC (operating and related costs), EBIT, HAP (headroom), `Total_GB average` and `Total inc VAT`.

The model uses the Other Payment Method block at typical consumption:

- wholesale = DF (gas) or DF + CM (electricity);
- costs = total less EBIT and HAP, because Ofgem sets EBIT and headroom as a share of costs;
- non-wholesale costs = costs less wholesale.

## Versions

- **v1 (2026-11-28, current):** the model published for January to March 2027.
