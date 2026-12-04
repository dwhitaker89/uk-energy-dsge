# backcast-2022: raw dataset manifest

- **Source:** hand-compiled outturns and published estimates for the 2022 gas price shock (`benchmarks.csv`, one publication per row), and the quarterly Brent crude price (`brent_quarterly.csv`: FRED series POILBREUSDQ, Global price of Brent Crude, from the IMF's Primary Commodity Prices; [URL](https://fred.stlouisfed.org/graph/fredgraph.csv?id=POILBREUSDQ))
- **Retrieved:** 2026-11-28, by hand (no download script; these files are committed)
- **Licence:** figures quoted from public publications, with attribution; FRED data are public
- **Consumed by:** `models/levy-reform/backcast_2022.py` (the 2022 back-cast and its scorecard)
- **Files:** `benchmarks.csv`: name, value, unit, period, source, url, retrieved. `brent_quarterly.csv`: quarter, US dollars a barrel

## Dataset notes

The wholesale gas price paths come from two other raw folders: `ons-sap-gas-2026` (System Average Price of gas, monthly, from National Gas Transmission via ONS) and `desnz-quarterly-energy-prices` (major power producers' gas price, quarterly). CPI indices come from `ons-mm23-2026`.

Price cap levels are for a typical dual fuel household paying by direct debit, before the Energy Price Guarantee (EPG). The EPG held the typical bill at £2,500 from October 2022 to June 2023.

## Versions

- **v1 (2026-11-28, current):** created for the 2022 back-cast.
