# obr-efo-oct-2026: raw dataset manifest

- **Source:** [OBR, Economic and fiscal outlook, October 2026](https://obr.uk/efo/economic-and-fiscal-outlook-october-2026/): detailed forecast tables, receipts (published 28 October 2026)
- **Retrieved:** 2026-11-28 by `data/fetch_sources.py`
- **Licence:** Open Government Licence v3.0 (redistributable with attribution)
- **Consumed by:** a check only: `data/raw/levy-costs-2026/cfd_cm_costs.csv` holds table 4.20's contracts for difference and capacity market rows for 2029-30 to 2031-32, verified against this file
- **Files:** `october-2026-efo-detailed-forecast-tables-receipts.xlsx`. SHA-256 `d115705716d77b11c190385d41cb1924f30080c9331a8a386c04d4e65a368e95`

## Dataset notes

Table 4.20, Environmental levies, £ billion: contracts for difference 3.975 (2029-30), 4.064 (2030-31), 4.155 (2031-32); capacity market 2.887, 2.959, 3.733. Footnote 1: the ONS has yet to include capacity market auctions in its outturn. Table 4.21 gives the CfD forecast's drivers (capture and strike prices, generation and a policy line for the LCCC funding that reduces CfD levies).

## Versions

- **v1 (2026-11-28, current):** October 2026 EFO.
