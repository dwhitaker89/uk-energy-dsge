# Evidence note: the interventions and the model's calibration for the Centre for British Progress

**Status: signed off, 2 and 3 December 2026 (David Whitaker),** after code verification, source checks, a red team and data checks. This note sets out the evidence behind each intervention's size and the calibration choices made for these runs; the decisions table records what was agreed. Calibrated values are in `models/levy-reform/cbp_sizes.csv`, `eii_2022.mod`, `cbp_household_params.mod` and the model file, `uk_energy_dsge.mod`, which `models/levy-reform/methodology.md` describes. All sources are public.

## Decisions

| Item | Decision |
|---|---|
| The network on time (section 1) | **Curtailment avoided (`fcon`): 6.8 TWh a year, a uniform one-year slip on NESO's timing convention.** NESO's Clean Power 2030 advice (Annex 2, Tables 1 and 2) gives, for each of the six key transmission projects for 2030, the fall in the clean share of generation in 2030 if it is not delivered by 2030: two that had slipped from 2030 to 2031 (Table 1) and four on target for 2028 to 2030 (Table 2). The NAO confirms the reading: NESO estimated these projects could add up to £6.7bn a year of constraint costs if not delivered by 2030, and does not recalculate constraint costs for each delay ([Upgrading the electricity transmission network](https://www.nao.org.uk/wp-content/uploads/2026/09/Upgrading-the-electricity-transmission-network.pdf), September 2026, paragraph 2.8). On NESO's convention a project counts for the year it is delivered, so a year's slip takes out of 2030 the projects due that year: the two in Table 1 (needed in 2030) and Eastern Green Link 1. The two due in 2029 then arrive in 2030, and Yorkshire GREEN (2028) in 2029, both in time: 2.04 percentage points in the Further Flex and Renewables pathway and 1.65 in New Dispatch. The midpoint, 1.845 points of about 369 TWh of 2030 generation, is 6.81 TWh of clean output replaced by gas: `fcon` = 6.81 / 388 = 0.0176. Bounds: 6.3 TWh (every project commissions at the end of its year, so the two due in 2029 miss 2030 instead: 1.70 points in both pathways) and 14.8 TWh (all six miss 2030, as for longer slips: 4.14 and 3.85 points). Other projects due in 2030 are not in NESO's runs, so a real slip may lose more |
| Constraint premium (`dcon`) | 30% x £100/MWh x 6.8 TWh = £0.20bn, 0.23% of retail prices |
| Cost of delay (`rdel`) | **4.1%.** A one-year delay ties up capital a year longer, raising its cost by one year's financing at CEPA's blended 8.5% hurdle rate, ln(1.085) = 8.2% of the rental rate needed; on half of new clean capacity (judgement), 4.1%. Bounds 0 and 8.2% |
| The network built sooner (`dnet`, `nfix`, `wnfix`) | **About £0.2bn a year on bills for five years** (2025-26 prices), one year's financing of Ofgem's £20bn accelerated programme (about £1bn in all) spread over the build, as building a year sooner raises the regulated asset base by about a year's spend while it is built (agreed 4 December 2026, after the methodology review; a depreciation charge brought forward or a front-loaded build would put the total nearer £1bn to £2bn). The range runs from half to five times, the top as if speed added about £4bn to the programme's cost. **paid 98% through fixed charges** (`nfix` = 0.98). Since April 2023 the transmission demand residual, 98% of transmission demand revenue (NESO, Five-Year View, 2031/32: £11.66bn of £11.85bn), is a fixed charge per site. Households pay the domestic band's fixed share of the residual, 38.8% (`wnfix`; NESO: each band's share is fixed using actual consumption, October 2024 to September 2025; 29.9m domestic sites), as the same amount per household; businesses pay from their cash flow; only 2% moves unit prices. Recovery through unit prices (`nfix` = 0) is shown as a modelling choice |
| How long the slip would last (`ncatch`) | **The grid catches up in April 2035** (agreed 4 December 2026), so the curtailment, constraint premium and cost of delay the network on time avoids last from 2029-30 to 2034-35. No source measures how long a slip lasts, so the date is read from when forecasters expect the 95% clean power goal to be met (a judgement): LCP Delta expects 2035 on current plans and 2032 with an accelerated build; Cornwall Insight puts it between the mid-2030s and the mid-2040s. Slips persist rather than being made up: connection offers at the date wanted fell from 64% to 16% between 2019-20 and 2023-24, Ofgem has approved later target dates for accelerated projects, and about 60% of TenneT's Dutch onshore projects run 2.5 years late. Range: 2032 to never (the grid stays a year behind every year, the most favourable case) |
| Storage (section 2) | 8 TWh a year; 60% of costs leaving the UK; more surplus clean output displacing gas (0.65, resilience runs). Cost: GB batteries earned about £70k/MW/year in 2025; half of that, for 25 GW, is charged to the curtailment channel (0.98% of retail prices; upper bound 1.4%). The other half pays for arbitrage and system services, assumed worth their cost |
| Energy-intensive industry (section 3) | Industrial gas use matched to 2022 (-8.2%): long-run fuel substitution 0.096, for all three firm groups. **Plant closures:** energy-intensive plants close when energy costs squeeze their margins, calibrated so output falls 11% relative to other output in 2021-24 (the European mean); the UK's 27.4% is the bound. The export elasticity stays at 3, so closures, not export demand, carry the fall |
| Foreign ownership | Generators 0.8 (`fown`), network owners 0.6 (`fownn`). Applies to every run. Bounds for the ranges: 0.6 to 0.9 and 0.4 to 0.8 (author judgement around the evidence below) |
| Export elasticity | Energy-intensive firms 3, others 1.46, export-weighted average 1.5 |
| Tax routes (section 4) | Council tax and employer National Insurance dropped. **The higher rate calibrated and reported:** incidence by decile (`sHR_j`) and exposure at the margin (`kaph_j`) come from the same decile simulation that sets the basic rate's (`calibrate_cbp_households.py`), with the spread of income within deciles fitted to six HMRC statistics for 2023-24 (a Pareto tail on the top decile); at the basic rate's spread it reproduces the basic-rate shares in the model exactly. Borrowing routes kept, with the gilt premium (3bp a year per point of debt to GDP; 4bp as a sensitivity) |
| Funding routes (sections 4 and 6) | **Every intervention under every route, with a lump-sum benchmark** (`review/financing_matrix.py`, `interventions.md`). The central cases keep the model's hours response, its basic-rate parameters and HMRC's yields; half the hours response (both income tax rates), the basic rate refitted to the fitted spread of income, and the higher rate's static yield are sensitivities |
| Electricity Generator Levy (section 6) | **Built as a shock-time funding route:** 55% of the rise in low-carbon generators' receipts outside CfDs when prices rise (62% of low-carbon output: 1 - `cr`, where `cr` = `cfdt`/(1 - `mgen`) = 0.36/0.95 = 0.379, the share of low-carbon output on fixed-price CfDs in the 2035 mix), returned as an equal discount on households' gas and electricity prices, against the same support paid by borrowing. Stations whose decision to proceed came on or after 22 November 2023 are exempt ([GOV.UK](https://www.gov.uk/government/publications/increase-in-the-rate-of-the-electricity-generator-levy/amended-rate-of-the-electricity-generator-levy-2026-to-2027)), so new capacity does not carry it; with new stations in scope (a sensitivity) investors foresee it while prices are high. A lasting rise in the return investors demand is flagged, not modelled |
| Dropped interventions (section 7) | **Network charges paid from taxation:** dropped after review. The transmission residual has been a fixed charge per site since April 2023, so paying it from taxation is a lump-sum transfer: run that way, GDP falls under VAT and income tax. **Connecting data centres and factories sooner:** too uncertain. **Fixed network costs shared over more demand:** mattered only with more connected demand. The switches stay in the model |
| Framing | **Two groups, then growth:** "change who pays" (the levies off bills; bill support in a gas spike from the Electricity Generator Levy) and "cut what the system costs" (cheaper finance, the network on time, storage); the levies' growth effect headlined as their own effect (a lump-sum benchmark), then what each way of paying takes back. One question over both, answered in three steps: what the policies most often proposed for Britain's electricity market would do to bills and the energy market, to growth, and to the wider economy (inflation and Bank Rate, debt, investment, hours and wages, industry, trade, gas imports). Each intervention is appraised for what it consists of, feasibility in practice and politically, theory of change mapped to the model's shocks, and costs and trade-offs, with those the model can size run as sensitivities. Sources for feasibility and politics are linked in `docs/interventions.md`; party positions are reported as stated, not judged |
| Packages | **Two packages:** the system-cost package (cheaper finance, the network on time, storage) and all four with the levies paid by VAT (`review/packages_cbp.py`). The model is linear, so a package is the sum of its parts; the network and storage are simulated together (matching the sum of their separate runs to 2e-7). In the packages storage delivers its low bound, 4 TWh, at the same cost, as the network removes much of the curtailed power it would absorb (the size is a judgement) |
| Cheaper finance's loan book | **Both cases shown:** markets look through the public lender's loans (central, as the debt rule does) and markets count them as debt (`lbk` = 1), side by side in the headline tables; plus a 10% write-off in 2035-36 (`review/finance_risks_cbp.py`) |
| Red team responses | **Three catch-up dates** for the network on time (the grid catching up in 2035, central; in 2032; never), in its range and beside the headline; **a model choices line** beside each headline (the Bank rule on GDP, half the hours response, the loans counted as debt, the catch-up date; `review/model_choices_cbp.py`); **both bounds on the levy route** (half the windfall hedged; a lasting 0.1pp to 0.25pp risk premium on new low-carbon capacity, with the break-even premium; `review/egl_bounds_cbp.py`); and **the network on time framed as the value of recovering a year**, with the levers and the NAO's and Eastern Green Link 1's evidence |
| Dynare | The model run in Dynare 6.0 (Octave 8.4): Python matches to about 5e-11 with each interest rate rule (`validation/check_dynare.py`) |

## Key sources and derived figures

The sizes themselves are in `cbp_sizes.csv`. These are the external facts behind them. "Repo" means the figure is already declared, with its URL, in the named `data/raw/` folder.

| Fact | Value | Used for | Source |
|---|---|---|---|
| Green Book discount rate | 3.0% a year for the first 30 years (was 3.5%), after HM Treasury's Discount Rate Review 2026 | Present values (`run_cbp.DISCOUNT`; was 3.5% until 3 December 2026) | [HM Treasury, Green Book Discount Rate Review 2026: response](https://www.gov.uk/government/publications/green-book-discount-rate-review-2026/green-book-discount-rate-review-hm-treasury-response); [supplementary guidance on discounting](https://assets.publishing.service.gov.uk/media/6ae0b34016428df537606216/Green_Book_supplementary_guidance_-_discounting.pdf) |
| State of the transmission programme, 2026 | No significant acceleration of the three projects NESO recommended accelerating; most remaining projects not expected to connect by NESO's optimal dates; demand for materials exceeds supply; thermal constraint payments £1.9bn in 2025-26; household grid charges £44 in 2025-26, £104 forecast by 2031 | Network on time: how long a slip lasts, and feasibility | [NAO, Upgrading the electricity transmission network, September 2026](https://www.nao.org.uk/wp-content/uploads/2026/09/Upgrading-the-electricity-transmission-network-summary.pdf) |
| Clean power forecasts, GB | 83% of generation clean in 2030; the 95% goal unlikely before 2035 on current plans; 2032 under an accelerated build | `ncatch` (central 2035; low 2032) | [LCP Delta, GB Power Market Outlook, June 2026: press release](https://www.lcp.com/en/media-centre/press-releases/gb-set-to-miss-2030-clean-power-target) |
| Clean power forecasts, GB | 86% low-carbon generation by 2030; 95% realistically between the mid-2030s and mid-2040s | `ncatch` (central 2035) | Cornwall Insight, Renewables and Power Market Forecast, via [Aberdeen & Grampian Chamber of Commerce](https://www.agcc.co.uk/news-article/experts-warn-uk-could-miss-2030-clean-power-target-by-up-to-a-decade) |
| Connection offers at the date wanted | 64% of projects in 2019-20, 16% in 2023-24 | `ncatch` (slips persist) | [NAO press release, September 2026](https://nao.org.uk/press-releases/delays-to-electricity-grid-upgrades-risk-higher-bills/) |
| Later target dates for accelerated projects | Ofgem approved later target delivery dates (December 2033 for one, August 2034 for two), with daily penalties for late delivery | `ncatch` (slips persist) | [Ofgem, press release](https://www.ofgem.gov.uk/press-release/ofgem-agrees-early-investment-and-updated-dates-proposed-electricity-superhighways) |
| Grid projects abroad | About 60% of TenneT's Dutch onshore projects on average 2.5 years behind schedule, mainly from permitting and land acquisition | `ncatch` (slips persist) | [TenneT annual results, via Energy Global, March 2026](https://www.energyglobal.com/other-renewables/09032026/tennet-invested-148-billion-in-grid-investments-in-2025/) |
| Eastern Green Link 1 | Completion moved to April 2029, 16 months late; a 480-day penalty exemption sought, citing global supply constraints | Network on time: feasibility | [Power Technology, April 2025](https://www.power-technology.com/?p=382178) |
| Electricity Generator Levy and hedging | Generation receipts are adjusted for hedging and risk management | Levy route: the hedging bound | [HMRC, EGL23400](https://gov.uk/hmrc-internal-manuals/electricity-generator-levy-manual/egl23400) |
| Battery and long-duration storage plans | 23 to 27 GW of batteries and 4 to 6 GW of long-duration storage by 2030; batteries reached 7.5 GW in 2025 | Storage: what it consists of | [Clean Power 2030 Action Plan](https://assets.publishing.service.gov.uk/media/677bc80399c93b7286a396d6/clean-power-2030-action-plan-main-report.pdf); [Clean Flexibility Roadmap, July 2026 update](https://www.gov.uk/government/publications/clean-flexibility-roadmap/clean-flexibility-roadmap-july-2026-update-accessible-webpage) |
| Wind curtailed, 2025 | 10 TWh | `fcon` | [Montel, 2025 report](https://montel.energy/resources/reports/2025-gb-and-ireland-curtailment-report) |
| Wind curtailed, 2024 | 10.5 of 80.7 TWh | `fcon` (context) | [Newbery and Chyong, EPRG 2025](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/07/eprg-wp2505.pdf) |
| Clean power lost in 2030 if each key transmission project is not in service that year | Slipped from 2030 to 2031 (Table 1): Norwich to Tilbury -1.04 / -1.0 points of the clean share of generation; Sealink -0.6 / -0.25. On target (Table 2, with delivery year): Eastern Green Link 1 (2030) -0.4 / -0.4; Eastern Green Link 2 (2029) -0.8 / -0.7; Yorkshire GREEN (2028) -0.4 / -0.5; Brinsworth to High Marnham (2029) -0.9 / -1.0 (Further Flex and Renewables / New Dispatch): 4.14 and 3.85 points in total. Constraint costs rise £6.7bn and £6.2bn in 2030 in total | `fcon`, `dcon` | [NESO, Clean Power 2030, Annex 2: Networks, connections and network access analysis](https://neso.energy/document/346796/download), Tables 1 and 2 |
| Generation in 2030, New Dispatch pathway | 18.1 TWh of unabated gas is 4.9% of generation, so about 369 TWh | `fcon` | [NESO, Clean Power 2030, Annex 1](https://neso.energy/document/346791/download), Table 2 |
| NESO's assessment of the key 2030 projects, as reported by the NAO | Up to £6.7bn a year of constraint costs if not delivered by 2030; NESO does not recalculate constraint costs for each delay | `fcon` (how Annex 2's runs are read) | [NAO, Upgrading the electricity transmission network, September 2026, paragraph 2.8](https://www.nao.org.uk/wp-content/uploads/2026/09/Upgrading-the-electricity-transmission-network.pdf) |
| Thermal constraint costs, 2030 (context) | £6.8bn to £7.7bn in NESO's net zero pathways, against £1.9bn in 2024/25 | `fcon` (context) | NESO, [2026 Thermal Constraints Update](https://www.neso.energy/document/390091/download); Modo |
| Premium of replacement power over day-ahead | about 30% | `dcon` | [UK Energy Research Centre](https://ukerc.ac.uk/news/transmission-network-unavailability-the-quiet-driving-force-behind-rising-curtailment-costs-in-great-britain/) |
| Price of replacement power | about £100/MWh | `dcon` | Author judgement |
| Accelerated strategic transmission investment | 26 projects, about £20bn | `dnet` | [Ofgem](https://ofgem.gov.uk/press-release/race-clean-power-surges-ahead-new-electricity-superhighway-greenlit) |
| Ofgem's RIIO-3 transmission cost of capital (weighted average, WACC) | 4.57% real | `dnet` | Ofgem RIIO-3 Final Determinations (repo: `clean-finance-2026`) |
| CEPA hurdle rate, blended | 8.5% | `rdel` | CEPA for the Department for Energy Security and Net Zero (DESNZ), July 2025 (repo: `clean-finance-2026`) |
| Batteries in NESO's 2030 pathways | 22.6 to 27.4 GW | `fstor` | [NESO via S&P Global](https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/110524-uk-system-operator-details-formidable-challenge-of-reaching-clean-power-by-2030) |
| Share of hours gas sets the price | over 90% (2021), about 60% (now), 15% (Clean Power 2030) | `omegag` | DESNZ and NESO via [Carbon Brief](https://www.carbonbrief.org/qa-how-the-uk-government-aims-to-break-link-between-gas-and-electricity-prices) |
| Power prices by gas share of the mix, 2025 | £60/MWh (gas below 20%), £130/MWh (above 50%) | `omegag`, price-weighted | [Ember](https://ember-energy.org/latest-insights/british-power-prices-are-increasingly-independent-from-gas/) |
| Domestic share of the transmission demand residual, 2026/27 | 38.8% of residual revenue, fixed using actual consumption (October 2024 to September 2025); 29,896,095 domestic sites. Check: £0.222566 a site a day x 29.9m sites = £2.43bn of the £6.27bn residual | `wnfix` | [NESO, Draft TNUoS tariffs for 2026/27 webinar, slides 23 and 28](https://www.neso.energy/document/375476/download); [Final TNUoS tariffs for 2026/27, Tables 8 and 10](https://www.neso.energy/document/376336/download) |
| Transmission demand revenue, 2031/32 | £11.85bn, of which the demand residual £11.66bn (98%); demand revenue £8.11bn in 2027/28 | `dgrid`, `nfix` | [NESO Five-Year View of TNUoS Tariffs 2027/28 to 2031/32, report v3.0, 30 October 2026](https://www.neso.energy/document/388496/download) |
| Consumer electricity demand, 2035 | 388 TWh | `fcon`, `fstor` | NESO Future Energy Scenarios (FES), Holistic Transition (repo: `fes-2035`) |
| Typical household electricity bill, 2025-26 | £1,077 for 3,400 kWh | Bills | DESNZ table 2.2.1 (repo: `levy-costs-2026`) |
| Typical dual-fuel bill, 2025-26 | £1,899 (gas £822 = £1,899 less £1,077; 11,200 kWh of gas) | Bills | [DESNZ Quarterly Energy Prices, June 2026](https://assets.publishing.service.gov.uk/media/6a4243767ac6fd9c6a94aadc/quarterly-energy-prices-june-2026.pdf) |
| Industrial gas demand, 2022 | -8.2% on 2021 | `sigman` | DESNZ Energy Trends, March 2023 (repo: `backcast-2022`) |
| Energy-intensive output, 2021 Q1 to 2024 Q4 | -33.6%; other manufacturing -6.2%; relative -27.4pp | `etax_1` (check) | ONS (repo: `backcast-2022`) |
| Higher-rate yield, 2027-28 | £2.15bn per 1p (basic rate £8.25bn) | `ihr1y` | [HMRC ready reckoner, June 2025](https://www.gov.uk/government/statistics/direct-effects-of-illustrative-tax-changes) |
| Gilt premium | 3bp a year per point of debt to GDP (bounds 1 and 4) | `psib` | Repo: `debt-premium-2026` |
| Income, income tax and households by decile, FYE 2024 | Taxable income, income tax, Universal Credit and number of households per ETB decile | `sHR_j`, `kaph_j`, `nfw_j` | ONS, Effects of taxes and benefits, Table 2b (repo: `ons-etb-fye2024`) |
| Income tax payers and liabilities, 2023-24 outturn | Taxpayers by marginal rate (36.7m; higher 15.7%, additional 2.4%); liabilities by band (basic 47.6%, higher 28.2%, additional 24.1%); top 1% and 10% shares of income (12.4%, 34.0%) and of tax; average rates | Spread of income within deciles behind `sHR_j`, `kaph_j` | [HMRC, Income Tax liabilities statistics, 15 July 2026](https://www.gov.uk/government/statistics/income-tax-liabilities-statistics-tax-year-2023-to-2024-to-tax-year-2026-to-2027/bulletin-commentary) (repo: `hmrc-income-tax-2026`) |
| Higher-rate taxpayers' response to tax rates | Taxable income elasticity clustering around 0.3 to 0.4, within HMRC's range of 0.12 to 0.46 (Scotland, 2018-19, wide margins); no change in labour market participation | Check on `kaph_j` with the model's `sigh_j` | [HMRC, 2021](https://www.gov.uk/government/publications/estimating-scottish-taxpayer-behaviour-in-response-to-scottish-income-tax-changes-introduced-in-2018-to-2019); [IFS](https://ifs.org.uk/articles/increases-scotlands-top-rate-income-tax-may-have-reduced-revenues-although-significant); [HMRC, participation and migration](https://gov.uk/government/publications/labour-market-participation-and-intra-uk-migration-of-taxpayers/impacts-of-2018-to-2019-scottish-income-tax-changes-on-intra-uk-migration-and-labour-market-participation) |
| GB battery revenues | about £70k/MW/year on average in 2025, all revenue streams; £93k to £99k in September and October 2026 | `dstor` | [Modo Energy, ME BESS GB index](https://modoenergy.com/research/en/battery-energy-storage-revenues-gb-september-2025-balancing-mechanism-frequency-response) |
| UK offshore wind owned by companies located overseas | 82.2% of current and pending capacity | `fown` | Common Wealth, from Crown Estate data, via [Euronews](https://www.euronews.com/2023/03/03/britains-plan-to-profit-from-the-offshore-wind-boom-has-been-blown-off-course) |
| UK quoted shares held overseas | 58.8% (2024) | `fownn` | [ONS, Ownership of UK quoted shares: 2024](https://www.ons.gov.uk/economy/investmentspensionsandtrusts/bulletins/ownershipofukquotedshares/2024) |
| SSEN Transmission stake held by Ontario Teachers' | 25% (2022) | `fownn` | [S&P Global](https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/11/sse-wraps-163-1-47b-stake-sale-in-transmission-assets-to-ontario-teachers-73333013); SP Transmission is part of Iberdrola ([Parliament written answer](https://parallelparliament.co.uk/question/HL4173/electricity)) |

**Derived figures.**
- **Retail electricity sales, about £89bn:** the model's electricity spending, 2.9% of GDP, times 2025-26 nominal GDP of £3,075bn (`levy-costs-2026/fiscal_parameters.csv`). Used to turn the £ sizes below into shares of retail prices.
- **`dcon`:** 30% x £100/MWh x 6.8 TWh = £0.20bn; £0.20bn / £89bn = 0.23% of retail prices.
- **`dnet`:** one year's financing, £20bn x 5% = £1bn, spread over a five-year build: £0.2bn a year; £0.2bn / £89bn = 0.22%, set at 0.0022.
- **`dgrid`:** the demand residual is £11.66bn in 2031/32 cash, about £10.1bn in 2025-26 prices; £10.1bn / £89bn = 11.3%. The deflator used is not recorded: the implied rate is about 2.5% a year.
- **`fcon`:** a uniform one-year slip, on NESO's convention that a project counts for the year it is delivered. Norwich to Tilbury, Sealink and Eastern Green Link 1, due in 2030, miss 2030 (1.04 + 0.6 + 0.4 = 2.04 points in Further Flex and Renewables; 1.0 + 0.25 + 0.4 = 1.65 in New Dispatch); Eastern Green Link 2 and Brinsworth to High Marnham, due in 2029, arrive in 2030, and Yorkshire GREEN, due in 2028, in 2029, both in time. Midpoint 1.845 points x 369.4 TWh = 6.81 TWh; 6.81 / 388 TWh = 1.76%, set at 0.0176. Low bound: every project commissions at the end of its year, so the two due in 2029 miss 2030 instead (0.8 + 0.9 = 1.70 and 0.7 + 1.0 = 1.70 points), 6.28 TWh. High bound: all six miss 2030, 4.14 and 3.85 points, 14.76 TWh. Counting the three due in 2030 in full and the two due in 2029 at half (9.96 TWh) would mix two timing assumptions, the 2030 projects in service all year when on time but the slipped 2029 projects arriving midway; either assumption applied to all of them gives 6.3 to 6.8 TWh.
- **`rdel`:** ln(1.085) = 0.082, one year's financing at the blended hurdle rate as a share of the rental rate needed; x 0.5 (half of new clean capacity delayed) = 0.041.
- **`ncatch`:** the grid catches up in April 2035: (2035 - 2029) x 4 = 24 quarters, 2029-30 to 2034-35, for `fcon`, `dcon` and `rdel`; 12 quarters for 2032.
- **`nfix`:** £11.66bn / £11.85bn = 0.984, set at 0.98.
- **`fstor`:** 7.8 TWh / 388 TWh = 2.0%, set at 0.021 (8 TWh). **`dstor`:** £70k/MW/year x 25 GW = £1.75bn a year; half, £0.875bn, / £89bn = 0.98% of retail prices (0.0098). That is about 0.47 times the average retail price per MWh of curtailed output delivered (£0.875bn / 8.15 TWh, the model's 0.021 of 388 TWh, = £107/MWh, against £89bn / 388 TWh = £229/MWh).
- **Renewables Obligation (RO) and Feed-in Tariff (FiT) levies:** 7.5% of the retail price (`slev`) x £89bn = £6.7bn a year.

## What one unit of each channel does

From `run_cbp.py` (`outputs/cbp/per_unit_central.csv`), on the central set-up: the 2022 recalibration with plant closures, 80% of generators and 60% of network owners overseas, 60% of storage costs leaving the UK, and the network built sooner paid 98% through fixed charges. Each is a permanent shock from 2029-30, with VAT steadying debt; averages over ten years (2029-30 to 2038-39) or five (2029-30 to 2033-34), in % of GDP or consumption. They scale in proportion. Use them to judge which sizes matter.

<!-- generated:cbp-per-unit -->
| Channel (one unit) | GDP 10 yrs, rule on GDP | GDP 10 yrs, gap rule | GDP 5 yrs, gap rule | Consumption 5 yrs, gap rule |
| --- | --- | --- | --- | --- |
| Cost of delay on new clean capacity: rental rate 1% lower | +0.002 | +0.003 | +0.001 | -0.007 |
| Clean output no longer constrained off: 1% of electricity output | +0.007 | +0.010 | +0.008 | +0.031 |
| Other constraint costs off bills: 1% of retail prices | +0.009 | +0.014 | +0.008 | +0.042 |
| Network built sooner, paid on bills (98% through fixed charges): 1% of retail prices | +0.004 | +0.005 | +0.006 | -0.032 |
| Firms waiting to connect: cost of capital 1% lower (groups 1 and 2) | +0.034 | +0.052 | +0.036 | -0.030 |
| Storage: 1% of electricity output delivered instead of curtailed | +0.007 | +0.011 | +0.009 | +0.039 |
| Storage paid for on bills: 1% of retail prices (60% abroad) | -0.011 | -0.016 | -0.011 | -0.031 |
<!-- /generated:cbp-per-unit -->

Because most curtailment and constraint income goes to overseas owners, cutting it raises UK consumption by more than GDP. Payments on bills that partly leave the UK (the network built sooner, storage) do the reverse. Paid through fixed charges, the network built sooner no longer raises firms' unit costs: it raises GDP slightly (households, a little poorer, work a little more), where storage paid on unit prices lowers it, but its consumption cost is similar.

## 1. Faster grid connections and consenting

**What the model has.**
- Clean capacity produces 12 quarters after the investment decision (DESNZ: three years).
- Half of any extra clean output displaces gas; the rest is curtailed or exported.
- Bill payers pay for curtailed output.
- The 2035 economy assumes Clean Power 2030 is met, so the network is built on time.

The model is linear, so delivering on time has the same effect, with the opposite sign, as being late. The policy is run as the delay it avoids.

**Evidence.**
- **Transmission build time:** 12 to 14 years from identifying the need to commissioning ([Energy Systems Catapult](https://es.catapult.org.uk/news/new-power-lines-can-be-built-in-half-the-time-finds-electricity-networks-commissioner-report/), reporting the [Electricity Networks Commissioner, 2023](https://www.gov.uk/government/publications/accelerating-electricity-transmission-network-deployment-electricity-network-commissioners-recommendations)). The government's [Transmission Acceleration Action Plan](https://www.gov.uk/government/publications/electricity-networks-transmission-acceleration-action-plan) aims to halve it to 7 years.
- **Connections queue:** the queue had grown to over 700 GW. NESO published the reformed queue on 8 December 2025 ([Walker Morris](https://www.walkermorris.co.uk/comment-opinion/new-connections-delivery-pipeline-explained-who-benefits-and-what-comes-next/)).
- **Curtailment volumes:**
  - In 2024, 10.5 TWh of 80.7 TWh of potential wind output was curtailed ([Newbery and Chyong, EPRG 2025](https://www.jbs.cam.ac.uk/wp-content/uploads/2026/07/eprg-wp2505.pdf)).
  - In 2025, 10 TWh was curtailed. Curtailment payments were £363m and replacement power cost over £1bn ([Montel, 2025 report](https://montel.energy/resources/reports/2025-gb-and-ireland-curtailment-report)).
- **Constraint costs:** £1.9bn in 2024/25, projected to reach £4bn to £8bn a year by 2030 without major intervention ([Modo Energy](https://modoenergy.com/research/en/gb-great-britain-battery-energy-storage-curtailment-wind-constraint-scotland-costs)).
- **Price of replacement power:** replacement actions cost about 30% more than the generator would charge day-ahead ([UKERC](https://ukerc.ac.uk/news/transmission-network-unavailability-the-quiet-driving-force-behind-rising-curtailment-costs-in-great-britain/)).
- **What the key projects missing 2030 cost:** NESO's Clean Power 2030 advice reports, for each of the six key transmission projects for 2030, how much the clean share of generation falls and constraint costs rise in 2030 if it is not in service that year ([Annex 2](https://neso.energy/document/346796/download), Tables 1 and 2). Table 1 covers two projects that had slipped from 2030 to 2031; Table 2 covers four on target for 2028 to 2030, under the heading "Key projects have a significant impact if not delivered by 2030". In total: 4.14 points and £6.7bn (Further Flex and Renewables), 3.85 points and £6.2bn (New Dispatch). These are single-project runs added up; NESO publishes no joint run. For the projects due in 2028 and 2029, missing 2030 means slipping more than a year. The NAO confirms this reading: NESO assessed these projects as adding up to £6.7bn a year of constraint costs if not delivered by 2030, and told the NAO it does not recalculate constraint costs for each delay (paragraph 2.8). A uniform one-year slip, the model's central case, takes out of 2030 the projects due that year, on NESO's convention that a project counts for the year it is delivered: 1.65 to 2.04 points and £4.6bn to £5.1bn of constraint costs. If every project commissioned at the end of its year, the two due in 2029 would miss 2030 instead (1.70 points); all six missing 2030, as for longer slips, gives the totals above. Without the East Anglia schemes about 23 TWh of wind could not reach demand and about 4 TWh would be replaced by gas: most constrained wind is replaced by lower exports, not gas, so the clean share understates the volume constrained off.
- **Network charges:** the transmission demand residual, 98% of transmission demand revenue in 2031/32, has been a fixed charge per site since April 2023 ([NESO Five-Year View](https://www.neso.energy/document/388496/download); Ofgem's CMP343 decision).

**How it is represented, and proposed sizes.**

| Channel | In the model | Proposed central | Bounds | Basis |
|---|---|---|---|---|
| Cost of delay on new clean capacity | `rdel`: lower rental rate needed on new clean capacity | 4.1%: a one-year delay costs one year's financing, ln(1.085) = 8.2% of the rental rate, on half of new capacity | 0 and 8.2% | Financing cost from CEPA's hurdle rates (blended 8.5%, `data/raw/clean-finance-2026`); the share delayed is a judgement. |
| Clean output no longer constrained off | `fcon`: delivered clean output displaces gas one for one; curtailment and its payments fall | 6.8 TWh a year, 1.76% of output (a uniform one-year slip on NESO's timing convention) | 6.3 and 14.8 TWh | NESO's runs of the six key projects for 2030, each not delivered by 2030 (Annex 2, Tables 1 and 2; confirmed by the NAO; see Evidence), combined for a uniform one-year slip in which the projects due in 2030 miss it: 1.65 to 2.04 points of 2030's clean share of generation, about 369 TWh. Low: every project commissions at the end of its year. High: all six miss 2030, as for longer slips |
| Other constraint costs | `dcon`: off bills; it is income generators lose (80% of them overseas, `fown`) | The roughly 30% premium on the replacement power avoided: 0.23% of retail prices on 6.8 TWh | 15% and 45% | UKERC; scales with `fcon` |
| Network built sooner | `dnet`: paid by bill payers while the build is brought forward, 98% through fixed charges (`nfix`); it goes to network owners (60% of them overseas, `fownn`) | Financing cost of bringing the accelerated transmission programme forward a year: one year's financing, spread over the build | Half to five times (premia for speed) | Ofgem's accelerated strategic transmission investment: 26 projects, about £20bn. At about 5% a year (RIIO-3 transmission WACC 4.57% real, `data/raw/clean-finance-2026`), a year's financing is £1bn; spread over a five-year build, £0.2bn a year, 0.22% of £89bn of retail sales. Since April 2023 the transmission demand residual is a fixed charge per site, so households pay their share as a fixed amount (in proportion to households across deciles) and businesses from their cash flow |
| How long the slip would last | `ncatch`: `fcon`, `dcon` and `rdel` end when the grid would have caught up | April 2035 (the 95% goal on current plans, LCP Delta; the early end of Cornwall Insight's range) | 2032 and never | Clean power forecasts, read as when the late grid catches up (judgement); evidence that slips persist (NAO, Ofgem, TenneT) |
| Firms waiting to connect | `wcon`: cost of capital for firm groups 1 and 2 | Bound only until evidence is found | 0 and the delay-cost formula applied to their connection-dependent investment | Demand connection queue (data centres, electrifying industry); evidence still to collect |

This channel needs evidence most: per unit it moves GDP more than any other.

## 2. Storage and flexibility

Scope as signed off: resilience, plus the real saving. There is no bill transfer from generators.

**What the model has.**
- Gas sets the wholesale price half the time in the 2030s (DESNZ), against 60% today.
- 36% of generation is on fixed-price CfDs by 2030 (Ember).

**How it is represented.**
- **Storage delivers clean output instead of curtailing it** (`fstor`). That output:
  - displaces gas one for one;
  - cuts curtailment and its payments on bills;
  - raises the share of clean output meeting demand, which lowers the wholesale price through the model's merit-order effect.
- **Storage is paid for on bills** (`dstor`). A share of that payment, `fstorf`, leaves the UK: imported equipment and overseas owners.
- **Resilience** is a scenario: a lower, price-weighted share of the time gas sets the price, under which the gas shocks are rerun.

**Evidence.**
- **How often gas sets the price:** more than 90% of hours in 2021, about 60% now (DESNZ). NESO estimated Clean Power 2030 could cut it to 15% of hours. Both via [Carbon Brief](https://www.carbonbrief.org/qa-how-the-uk-government-aims-to-break-link-between-gas-and-electricity-prices).
- **Flexibility in NESO's pathways:** four times today's flexibility. Batteries rise from 4.7 GW to 22.6 to 27.4 GW; long-duration storage from 2.8 GW to 4.6 to 7.9 GW ([NESO via S&P Global](https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/110524-uk-system-operator-details-formidable-challenge-of-reaching-clean-power-by-2030)).
- **Prices when gas is low or high in the mix:** in 2025, hours with gas below 20% of the mix averaged £60/MWh, against £130/MWh above 50% ([Ember](https://ember-energy.org/latest-insights/british-power-prices-are-increasingly-independent-from-gas/)).

**Proposal.**

| Piece | Proposed central | Bounds | Basis |
|---|---|---|---|
| Clean output storage delivers instead of curtailing (`fstor`) | About 8 TWh a year by 2030, about 2% of output | 4 and 12 TWh | My calculation: 25 GW of batteries (NESO pathways, 22.6 to 27.4 GW), one two-hour cycle a day, 85% round trip, half charged from output that would be curtailed: 25 x 2 x 365 x 0.85 x 0.5 = 7.8 TWh |
| Storage cost on bills (`dstor`) | 0.98% of retail prices: half of £70k/MW/year x 25 GW | 1.4% (£100k/MW/year) | Modo's 2025 average battery revenues; half allocated to the curtailment channel, half to arbitrage and system services |
| Share of storage costs leaving the UK (`fstorf`) | 0.6 | 0.4 and 1 | Imported cells and inverters, part-overseas ownership; to collect |
| Share of time gas sets the price, price-weighted | About 50% with storage, against about 70% in the plan | 30% and 60% | DESNZ's and NESO's hour shares, weighted by Ember's 2025 prices (£130/MWh when gas is high in the mix, £60 when low): share of value = h x 130 / (h x 130 + (1 - h) x 60). 50% of hours is 65/95 = 68% of value; 30% is 39/81 = 48%; 15% is 19.5/70.5 = 28% |

**Break-even** (central set-up: gap rule, VAT, the signed-off ownership shares). Over ten years, GDP gains if storage costs less than about 0.7 times the average retail price per MWh of curtailed output delivered, and consumption if it costs less than about 1.2 times (0.8 and 1.3 over five years). The signed-off cost is about 0.47 times, so storage passes both; at the upper bound, 0.67 times, its ten-year GDP gain is close to nil. Its consumption gain comes mostly from curtailment payments that no longer go to overseas owners.

## 3. Energy-intensive output: recalibration to 2022

**What the model now does (signed off 2 December 2026).** Energy-intensive firms (group 1) can close plants, as well as cut output in the plants they keep.
- **Closures:** the number of active plants falls when energy costs squeeze margins: the energy cost share times the rise in the group's energy prices (oil, gas and electricity, with carbon costs and levies) over its own output price. Plants adjust gradually: 0.9 of last quarter's gap persists (a half-life of about 6.6 quarters; judgement).
- **What closures do:** fewer plants serve a smaller share of home and export markets. Home demand they no longer serve is imported, so GDP falls but domestic demand does not.
- **Calibration** (`calibrate_eii_cbp.py`, on the 2022 back-cast): the response of closures (0.34) and the fuel-switching substitution (0.096) are solved together, so that energy-intensive output falls 11% relative to other output from 2021 Q1 to 2024 Q4 (the European mean) and industrial gas use falls 8.2% in 2022. The UK outturn, -27.4%, would need a response of 1.23, 3.6 times as large: the bound.
- **Export elasticity** stays at 3: closures carry the fall.
- **Limits.** The model is linear, so closures and reopenings are symmetric. In reality closed plants rarely reopen, so the gains from cutting industrial energy costs are best read as closures avoided, not plants reopening.
- **Effect on the results.** Closures make energy-intensive output respond more to energy costs, so they add most to the levy reform, which cuts industrial electricity prices: its ten-year VAT result is +0.023% of GDP with closures and +0.021% without, and +0.028% with closures at the UK bound. They change the network and storage results by less than 0.002 percentage points.

**The evidence behind the targets:**

| Measure | Model | Outturn |
|---|---|---|
| Energy-intensive output, 2021 Q1 to 2024 Q4 | -6.1% | -33.6% (ONS) |
| Same, relative to other manufacturing | -6.1pp | -27.4pp |
| Industrial gas use, 2022 on 2021 | -26.8% | -8.2% (Energy Trends) |

**Evidence.**
- Across 22 European countries, over the same window, energy-intensive output fell about 11% relative to all manufacturing (Eurostat, already in the repo).
- The UK's relative fall (27.4%) was more than twice the European mean, so it probably includes factors other than energy costs. It is the bound, not the target.
- French firm-level estimates: a 10% rise in electricity prices cuts value added by about 1.6% ([Fontagné, Martin and Orefice](https://www.economic-policy.org/wp-content/uploads/2023/04/Martin-et-al.pdf), preliminary).

| Target | Proposed central | Bound | Basis |
|---|---|---|---|
| Energy-intensive output relative to other manufacturing, 2021 to 2024 | -11% | -27.4% (UK) | European mean, same window |
| Industrial gas use, 2022 | -8.2% (UK) | About -21%: total gas use, not industrial, winter 2022-23 on a year earlier (Europe, [EBRD](https://ebrd.com/content/dam/ebrd_dxp/assets/pdfs/office-of-the-chief-economist/working-papers/working-papers-2023/WP-284-Gas-consumption-in-Europe-during-the-winter-of-2022-23-v3b-1-2.pdf)) | |

## 4. Tax routes

Council tax and employer National Insurance are not routes. The routes are:
- basic-rate income tax;
- higher-rate income tax;
- VAT;
- borrowing for five years, then income tax or spending cuts.

Each is compared with a lump-sum tax, which has no distortion.

**Higher-rate income tax** (a funding route for intervention 1).
- **Yield:** £2.15bn per 1p in 2027-28, against £8.25bn for the basic rate ([HMRC ready reckoner, June 2025](https://www.gov.uk/government/statistics/direct-effects-of-illustrative-tax-changes)). Both are net of behaviour (the ready reckoner's note 3), and the model adds its own hours response, so the static yield (a quarter larger) is a sensitivity.
- **Incidence (`sHR_j`) and exposure (`kaph_j`):** from the simulation that already sets the basic rate's incidence: each ETB decile (FYE 2024) is split into taxpayers, enough of them that the 2023-24 schedule reproduces the decile's income tax (`calibrate_cbp_households.py`, through `climate_dsge.quintiles`). Exposure is the income-weighted share of a decile's income whose marginal rate rises with the higher rate: 1 in the higher band, 1.5 in the personal allowance taper, 0 in the basic and additional bands. It enters labour supply as the basic rate's exposure does.
- **Decile 1 is taken out of the higher rate.** The ETB records the bottom decile's income tax at 18% of its taxable income (£1,783 a household), against 8% and 9% in deciles 2 and 3, as households with low recorded income can still pay tax. To reproduce it, the simulation packs the decile's income into a few high earners: it reaches its floor of 0.3 taxpayers a household and still falls short, which puts about a third of the decile's income at the higher rate's margin and gives it 2% of the cost. Few, if any, higher-rate taxpayers are in the bottom decile, so it has no share of the cost and no exposure; its share is spread across deciles 2 to 10 in proportion to theirs. The statistics checked against HMRC below are the full simulation's.
- **The spread of income within deciles is fitted to HMRC.** The basic rate's assumed spread (log-normal, 0.5 in every decile) would give, against HMRC's 2023-24 figures, too many higher-rate taxpayers (19% against 15.7%) and far too thin a top tail (the top 1% had 5% of income, against 12.4%), so three quarters of the higher-rate base would sit in the top decile, mostly at its margin. Instead deciles 1 to 9 share one log-normal spread (0.76) and the top decile has a log-normal body (0.91) with a Pareto tail (exponent 1.47) above its 90th percentile. The three are fitted by least squares to six HMRC statistics for 2023-24: the shares of taxpayers paying the higher and the additional rate, the shares of liabilities due at those rates, and the top 1% and 10%'s shares of income ([HMRC, Income Tax liabilities statistics, 2023-24 outturn](https://www.gov.uk/government/statistics/income-tax-liabilities-statistics-tax-year-2023-to-2024-to-tax-year-2026-to-2027/bulletin-commentary)). The largest miss is 5% (liabilities due at the higher rate). Statistics it is not fitted to land close too: the top 1%'s share of income tax, liabilities by marginal-rate group, the basic rate's average rate, the number with incomes over £1m. One log-normal per decile cannot fit both: matched to the shares of taxpayers, its tail is too thin (the one log-normal column).

<!-- generated:cbp-higher-rate-fit -->
| HMRC 2023-24 statistic | Role | HMRC | Basic rate's spread | One log-normal | Central | Counts |
| --- | --- | --- | --- | --- | --- | --- |
| Taxpayers paying the higher rate | target | 15.7% | 18.8% | 15.7% | 15.4% | 13.1% |
| Taxpayers paying the additional rate | target | 2.4% | 2.5% | 2.4% | 2.4% | 2.0% |
| Liabilities due at the higher rate | target | 28.2% | 37.4% | 31.0% | 29.6% | 24.2% |
| Liabilities due at the additional rate | target | 24.1% | 6.5% | 10.9% | 24.0% | 24.2% |
| Top 1% of taxpayers' share of income | target | 12.4% | 5.2% | 6.6% | 12.5% | 12.4% |
| Top 10% of taxpayers' share of income | target | 34.0% | 28.1% | 28.4% | 34.9% | 32.6% |
| Static higher-rate base / basic-rate base | check | 0.30 | 0.33 | 0.27 | 0.32 | 0.23 |
| Top 1% of taxpayers' share of income tax | check | 27.2% | 11.1% | 15.0% | 27.7% | 28.5% |
| Top 10% of taxpayers' share of income tax | check | 59.1% | 48.5% | 50.0% | 60.8% | 57.9% |
| Liabilities of higher-rate taxpayers | check | 32.0% | 45.6% | 35.9% | 34.1% | 28.2% |
| Liabilities of additional-rate taxpayers | check | 37.7% | 21.1% | 26.0% | 37.6% | 36.4% |
| Average rate, basic-rate taxpayers | check | 10.0% | 10.8% | 11.2% | 10.1% | 10.8% |
| Average rate, higher-rate taxpayers | check | 21.0% | 23.2% | 22.4% | 22.8% | 22.0% |
| Taxpayers with income under £20,000 | check | 22.8% | 22.2% | 18.0% | 31.8% | 23.5% |
| Taxpayers (millions) | check | 36.7 | 43.5 | 44.4 | 41.3 | 44.0 |
| Higher-rate taxpayers (millions) | check | 5.8 | 8.2 | 7.0 | 6.4 | 5.8 |
| Taxpayers with income over £1m (thousands) | check | 26 | 0 | 0 | 29 | 30 |
<!-- /generated:cbp-higher-rate-fit -->

- **The base's size is right.** The static higher-rate base is 0.32 of the basic rate's, against 0.30 in HMRC's 2023-24 liabilities by band (0.33 at the basic rate's spread). A comparison with the ready reckoner's 2027-28 yields (0.26) would mislead: they are net of behaviour and come after four more years of frozen thresholds. What was wrong was the base's make-up: which households hold it and how much of it is at their margin.
- **Who pays.** The top decile pays 50% of the cost (75% at the basic rate's spread), the ninth 18%, the eighth 11% and the seventh 8%; deciles 2 to 6 pay 14% between them and decile 1 none. The top decile's exposure halves (0.33, from 0.68): much of its income is in the additional band, beyond the higher rate's reach.

<!-- generated:cbp-higher-rate-deciles -->
| Decile | Share of cost, basic rate's spread | Share of cost, central | Exposure, basic rate's spread | Exposure, central |
| --- | --- | --- | --- | --- |
| 1 | 0.0% | 0.0% | 0.00 | 0.00 |
| 2 | 0.1% | 0.8% | 0.04 | 0.10 |
| 3 | 0.4% | 1.6% | 0.07 | 0.14 |
| 4 | 0.7% | 2.5% | 0.10 | 0.17 |
| 5 | 1.3% | 3.9% | 0.14 | 0.20 |
| 6 | 1.8% | 4.9% | 0.16 | 0.22 |
| 7 | 3.6% | 7.7% | 0.25 | 0.27 |
| 8 | 5.8% | 10.9% | 0.31 | 0.30 |
| 9 | 11.1% | 17.5% | 0.42 | 0.36 |
| 10 | 75.1% | 50.2% | 0.68 | 0.33 |
<!-- /generated:cbp-higher-rate-deciles -->

- **Why it costs more GDP than the basic rate.** In a linear model the cost grows in proportion to the rate rise, so what matters is how much of each pound raised falls on income at the margin. The basic rate is paid by nearly every taxpayer, but for better-off households it falls mostly below their margin (the top decile pays 25% of its cost with an exposure of 0.08), so it raises money with little change in incentives. The higher rate is paid only by those whose marginal income it taxes. Per £ raised, and holding wages and consumption, households would give up 2.1 times as many hours under the higher rate as under the basic rate (3.0 at the basic rate's spread). Over ten years GDP is 0.127% lower (0.214% at the basic rate's spread), £1.13 of GDP for each £1 raised (£1.68), against 30p on the basic rate.
- **The hours response is the crux.** The deciles that pay most respond with the model's labour supply elasticities (Frisch 0.39 to 0.42), a real response in hours. Estimates of higher-rate taxpayers' taxable income elasticity, which also counts avoidance, income shifting and moving, cluster around 0.3 to 0.4 with wide margins ([HMRC's study of Scotland's 2018-19 reform](https://www.gov.uk/government/publications/estimating-scottish-taxpayer-behaviour-in-response-to-scottish-income-tax-changes-introduced-in-2018-to-2019), as summarised by the [IFS](https://ifs.org.uk/articles/increases-scotlands-top-rate-income-tax-may-have-reduced-revenues-although-significant)); HMRC [found no change in labour market participation](https://gov.uk/government/publications/labour-market-participation-and-intra-uk-migration-of-taxpayers/impacts-of-2018-to-2019-scottish-income-tax-changes-on-intra-uk-migration-and-labour-market-participation), and the Scottish Fiscal Commission assumes smaller responses. So the model's real response sits at the top of that range. With half the exposure the route costs about as much GDP as the basic rate (-0.030% over ten years); with none, GDP rises (+0.052%), as the levies come off bills.

<!-- generated:cbp-higher-rate-probe -->
| Run | GDP 10 yrs | Consumption 10 yrs | Top decile consumption 10 yrs | GDP per £1 raised, 10 yrs | Higher rate, 5 yrs | Hours per £ raised, basic rate = 1 |
| --- | --- | --- | --- | --- | --- | --- |
| Central calibration (the model's) | -0.127% | -0.087% | -0.282% | -113p | +2.57p | 2.1 |
| The basic rate's spread (log-normal 0.5) | -0.214% | -0.153% | -0.705% | -168p | +2.70p | 3.0 |
| One log-normal per decile | -0.148% | -0.099% | -0.520% | -127p | +2.61p | 2.4 |
| Pareto tail, matched to numbers of taxpayers | -0.096% | -0.061% | -0.297% | -88p | +2.53p | 1.8 |
| Central, static yield of 1p (x1.25) | -0.086% | -0.056% | -0.224% | -80p | +2.02p | 1.7 |
| Central, half the exposure at the margin | -0.030% | -0.017% | -0.151% | -30p | +2.46p | 1.1 |
| Central, no exposure at the margin | +0.052% | +0.035% | -0.058% | 59p | +2.38p | 0.0 |
| Basic-rate route, for comparison | -0.030% | -0.022% | -0.009% | -30p |  | 1.0 |
<!-- /generated:cbp-higher-rate-probe -->

- **Caveats.** It is a simulation, not microdata. Its taxpayers by rate run about 10% above HMRC's numbers, as the ETB's income tax runs 11% above the Survey's, so shares are fitted, not numbers; fitting the numbers instead (the counts row) gives a smaller cost (-0.096%). The fitted spread for deciles 1 to 9 puts too many taxpayers below £20,000 (32% against 23%), which matters little for the higher rate. The bottom decile's exposure (0.36) and share (2%) are an artefact of the few high-income taxpayers the simulation must put there to match its income tax; its labour income is small. No published decile breakdown of a higher-rate rise was found to check against. The script and the runs are `review/higher_rate_probe.py`.

## 5. Interest rate rule on the gap from potential

Built, with no calibration needed.
- **Potential output** is the same economy with flexible prices: firms' prices, import prices and retail electricity prices (including the cap) adjust at once. Wages are already flexible in the model. Real frictions stay.
- **The rule** keeps Batten and Millard's coefficients.
- **Effect:** supply-side effects come through in both directions. Good measures gain more; damaging taxes cost more.

## 6. Other levies on producers and generators

| Levy | Status | Fits the model? | Assessment |
|---|---|---|---|
| Electricity Generator Levy (EGL) | 55% of exceptional receipts above £82.61/MWh from 1 July 2026; to be extended beyond 2028 ([GOV.UK](https://www.gov.uk/government/publications/increase-in-the-rate-of-the-electricity-generator-levy/amended-rate-of-the-electricity-generator-levy-2026-to-2027)) | Yes, as a tax on generators' rents (`rente`); generators' foreign share is `fown`, 0.8 (the half used in the cheaper-finance runs is `fownf`, investors' share) | Built as a shock-time funding route (`interventions.md`, resilience): it takes 55% of the rise in receipts of low-carbon output outside CfDs, 80% of it from overseas owners, and its receipts pay an equal discount on households' gas and electricity prices. A linear model cannot hold its benchmark kink, so it runs only on rising price paths from a price taken as the benchmark. New stations (decision to proceed on or after 22 November 2023) are exempt, so new capacity does not carry it; with them in scope, as an extended levy might bring them, investors foresee it while prices are high (a sensitivity). A lasting risk premium on clean capacity has no bound from public evidence and is not modelled |
| Energy Profits Levy (EPL) | 38% on upstream oil and gas profits until March 2030, then a permanent Oil and Gas Revenue Levy ([GOV.UK](https://www.gov.uk/government/publications/oil-and-gas-taxation-oil-and-gas-revenue-levy/oil-and-gas-revenue-levy-ogrl)) | No: the model has no North Sea production sector (gas is priced on world markets) | North Sea receipts are forecast to fall from £2.7bn in 2025-26 to £0.3bn in 2030-31 ([Pinsent Masons, citing the Office for Budget Responsibility](https://www.pinsentmasons.com/out-law/news/north-sea-announcements-risk-low-carbon-ambitions)), so it is small by the 2030s anyway |
| Carbon prices on generation (UK Emissions Trading Scheme, Carbon Price Support) | Carbon Price Support is to be removed from April 2028 ([Slaughter and May](https://www.slaughterandmay.com/insights/new-insights/electricity-market-reforms-in-great-britain-implications-for-generators-and-other-market-participants/)) | Yes (`tauc`) | It raises bills when gas sets the price, so it works against the bill policies. Not proposed |
| Business rates on generation and network assets | In place | Only as a cost on capacity | Raises the return needed on new capacity, so less clean capacity and higher bills. Not proposed |

## 7. New interventions: network charges, fixed network costs, data centres and factories

As signed off (see the record at the top). `interventions.md` says what each does, whether it is feasible and who loses.

| Piece | In the model | Size | Status |
|---|---|---|---|
| Network charges paid from taxation | `dgrid` off each user's price; the Exchequer pays network owners (`gridsub`) | The transmission demand residual, 11.3% of retail prices | **Dropped:** the residual is a fixed charge, so a cut in unit prices misstates it. Kept as a switch |
| Fixed network costs shared over more demand | A share `sfix` of network costs is fixed in total, so charges per unit fall as sales rise | 0 (not used) | Kept as a switch |
| Connecting data centres and factories sooner | `wcon`: lower cost of delay on investment by firm groups 1 and 2 (weights `wconw_g`) | Not run | Dropped: too uncertain. Kept as a switch |

## Open items

What remains judgement or simplification:

1. The curtailment the network avoids adds up NESO's single-project runs (no joint run is published) for a uniform one-year slip, on NESO's convention that a project counts for the year it is delivered (6.3 TWh if every project commissions at the end of its year, 14.8 TWh if all six miss 2030), leaves out other projects due in 2030, counts only clean output replaced by gas (lower exports absorb most constrained wind), and is held from 2029-30 until a late grid would have caught up, in April 2035: a date read from forecasts of when 95% clean power is reached, as no source measures how long a slip lasts.
2. The share of new clean capacity a year late (half) is a judgement.
3. Households' share of the fixed network charges is the domestic band's fixed share of the demand residual (38.8%, NESO's 2026/27 tariffs), split across deciles in proportion to households (the domestic residual is one charge per site); the band shares are fixed for RIIO-ET3, so the share for the 2030s is assumed; the standing charges' VAT and the compensation energy-intensive firms receive for network charges are not modelled.
4. The income tax routes' GDP cost turns on households' hours response, which the model sets at the top of the evidence. The central case keeps the model's response, with half shown as a sensitivity for both rates; at half, the levies paid by the basic rate raise GDP and the higher rate costs about as much as the basic rate does now (section 4, `interventions.md`). The basic rate keeps its assumed spread of income (0.5); refitting it is a sensitivity.
5. The Electricity Generator Levy route treats the starting price as the levy's benchmark, so it overstates receipts for a rise from below £82.61/MWh, and it leaves out any lasting rise in the return investors demand on clean capacity (section 6).
6. The persistence of plant numbers (0.9 a quarter) is a judgement; closures are symmetric in a linear model (section 3).
7. Where storage sits: nearly all curtailment is Scottish wind, so the 8 TWh assumes storage behind the Scottish network constraints. With the network on time avoiding 6.8 TWh, storage's 8 TWh would claim much of what remains curtailed: do not add interventions 3 and 4 at full size (the packages count storage at 4 TWh).
8. Checked: public lending's GDP gain is larger when none of the saving is a real resource saving than when all of it is, and consumption the other way. A real saving lets networks and supply produce the same with less capital and labour, so investment rises less; GDP counts the investment, consumption gains from the resources freed.
