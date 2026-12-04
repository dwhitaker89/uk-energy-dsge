# clean-finance-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row: Clean Power 2030 Action Plan technical annex (DESNZ, NESO), CEPA hurdle rate estimates for DESNZ (July 2025), Ofgem RIIO-3 Final Determinations (December 2025), project finance transactions (East Anglia THREE, Moray West), Moody's project finance default studies, the National Wealth Fund's terms, FTSE Russell on index-linked gilt yields, Bank of England yield curves (via YCharts), Energy UK (2018)
- **Retrieved:** 2026-11-27 (revised 2026-11-28), by hand (no download script; this file is committed)
- **Licence:** figures quoted from the publications named; government sources under the Open Government Licence v3.0
- **Consumed by:** `models/levy-reform/calibrate_finance.py` (the cheaper-finance policy's bill savings, lending book and fiscal flows, as a share of 2035 retail revenue), `models/levy-reform/calibrate_supply.py` (generation investment for the clean fleet's turnover) and `models/levy-reform/finance.py` (the real and foreign shares, the stress year and share, and the generation gearing and tenor for the extra capacity's loans); the capacity wedge comes from the generation cost of capital and life
- **Files:**
  - `finance_inputs.csv`: name, value, unit, status (data, assumption or signed off), source, url, retrieved

## Dataset notes

| Group | Rows | Use |
|---|---|---|
| Investment | generation (£30bn a year) and transmission (£10bn a year), 2024 prices, first and last vintage | Capex financed each year |
| Cost of capital | CEPA hurdle rates (offshore wind 8.9%, onshore and solar 7.6%), blended 8.5%; RIIO-3 transmission WACC 4.57% (CPIH real, vanilla); bounds on the cut (0.25pp and 1pp) | Annual capital charge saved per £ of capex: the annuity factor at the private rate less the factor at the private rate minus the cut |
| Finance structure | gearing (70% generation, 55% transmission), loan tenors (18 and 30 years), private debt margin (150 to 160bp over swaps; transmission assumed the same), the gap between gilt and swap yields (0.5pp), public lending margin (0.5pp), expected losses (0.1% a year) | The central cut (gearing times the saving on debt), the lending book, interest margin and expected losses for the fiscal accounting, and the risk-adjusted loss rate in the taxpayer-risk bound |
| Real economy | real-saving share (0.5), foreign share of the transfer (0.5) | Split of the bill saving between real resource saving, transfer from UK investors and transfer from foreign investors |

Assumptions, not data: the blended generation WACC; asset lives; investment after 2030 held at CP2030's average; the public lending margin and expected loss rate; the stress write-off; the transmission tenor. The central cut is derived, not assumed: private project debt costs the swap rate plus 1.55pp, which is gilts plus 1.05pp; public lending at gilts plus 0.5pp saves 0.55pp on the debt, so the cut is 0.7 x 0.55 = 0.385pp for generation and 0.55 x 0.55 = 0.30pp for transmission. 1pp needs public lending to lower equity costs or allow higher gearing as well.

## Versions

- **2026-11-28 (current):** `wacc_cut_pp` (1pp, signed off) replaced by bounds of 0.25pp and 1pp, with the central cut derived from the debt terms (signed off 2026-11-28); `gilt_ois_gap_pp` and `transmission_debt_margin_pp` added; transmission WACC 4.57% CPIH real from the Finance Annex (5.62% was the semi-nominal average); transmission gearing 55% (Finance Annex; was 60%); offshore wind foreign ownership (81%) dropped, as its source does not support the private split.
