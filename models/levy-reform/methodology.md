# Methodology: the UK energy DSGE model

> **December 2026, for the Centre for British Progress (CBP).** This note describes the model (`uk_energy_dsge.mod`) and how it is calibrated. What each intervention is, the evidence for its size and the results are in `docs/evidence-note.md` and `docs/interventions.md`. The model is read by a Python solver (`src/climate_dsge`) and by Dynare; the two agree to about 5e-11 (`validation/check_dynare.py`). `python cli.py run` rebuilds every calibration file and result from the raw data in `data/raw/`.

## Claim

The model is built to answer one question: what would the energy market policies most often proposed for Britain do to bills, to growth and to the wider economy, depending on how they are paid for? Its central findings (`docs/interventions.md`) are that policies that cut what the electricity system costs (getting the transmission network and connections back on time, cheaper public finance for clean power and the grid, and storage) raise GDP whichever tax steadies debt, by hundredths of a per cent; that taking the Renewables Obligation (RO) and Feed-in Tariff (FiT) levies off bills is a bills and distribution policy whose growth effect takes its sign from the tax that pays for it; and that every effect is a change in the level of GDP, not in its trend growth rate.

## Summary of approach

The model extends Batten and Millard's (2024) linearised New Keynesian DSGE model of the UK. It adds ten income deciles, three groups of firms by energy intensity, a government budget with a premium on borrowing that rises with debt, an electricity sector with gas-fired and clean generators, retail energy prices set as Ofgem's price cap sets them, and a central bank that reacts to the gap between GDP and potential. The economy is calibrated to 2024 and 2025 UK data, with the electricity mix of a world in which Clean Power 2030 is met and energy demand scaled to 2035. Each intervention enters as an announced path of exogenous variables from April 2029, solved by perfect foresight over 50 years; one of several funding routes steadies debt. Results are deviations from a baseline with no policy, reported as ten-year averages, values in 2040-41 and present values.

## Model structure

The economy has seven blocks. Each is described below with its functional form, calibration and sources.

| Block | What it does | Main equations | Calibration files |
|---|---|---|---|
| 1. Households | Ten income deciles, each with savers and hand-to-mouth members; labour supply, consumption of energy and other goods, heat pumps and electric vehicles | Euler equations, budgets, labour supply by decile | `decile_params.mod`, `energy_2035.mod`, `cbp_household_params.mod` |
| 2. Firms | Three groups by energy intensity, each with its own costs, price, Phillips curve and exports; fuel switching; plant closures; industrial electrification | Production, pricing and export equations by group | `sector_params.mod`, `switching.mod`, `eii_2022.mod` |
| 3. Electricity supply | Gas-fired and clean generators; gas sets the wholesale price part of the time; CfDs; investment in clean capacity with a build period, curtailment and learning | Supply, wholesale price, capacity equations | `mix_2030s.mod`, `supply.mod`, `build_lag.mod` |
| 4. Retail energy prices | A retail price for households and each firm group; levies; network charges; the household price cap | Retail price equations by user | `retail.mod`, `sector_params.mod` |
| 5. Government | A budget with debt; tax receipts; funding routes; a premium on borrowing | Budget, debt and funding rules | `uk_energy_dsge.mod` |
| 6. Monetary policy | An interest rate rule on inflation and the gap from potential | Rule, and a flexible-price copy of the economy | `flex_vars.mod`, `flex_block.mod` |
| 7. The rest of the world | Trade, energy imports, uncovered interest parity, foreign owners | Trade balance, current account | `uk_energy_dsge.mod` |

The interventions are exogenous variables on these blocks (below, "Interventions as shocks"). With `gaprule = 1` (the central set-up) the model has 708 variables (354 in the economy and 354 in its flexible-price copy), 34 shocks and 785 parameters, most of them by decile or firm group.

### What comes from Batten and Millard (2024)

Batten and Millard's (2024) model is a linearised New Keynesian DSGE model of the UK, open to trade, with petrol, gas and electricity in household spending and in production. This model keeps its core: New Keynesian pricing and investment, uncovered interest parity, the energy demand structure and the carbon tax. Of its 57 parameters, 27 keep Batten and Millard's values: discounting and depreciation, the markup, the elasticities of substitution in consumption, energy and production, the capital adjustment cost, the bond premium, export and import price setting, the interest rate rule's coefficients, the carbon tax's persistence and the emissions intensities. The other 30 are shares and steady-state ratios, recalibrated to 2024 and 2025 UK data (`models/calibration/methodology.md`). Owner-occupied housing is excluded, and the steady state is consistent with the markup.

## Mechanisms

### 1. Households

- **Deciles, savers and hand-to-mouth households.** Each income decile has savers, who smooth consumption with an Euler equation and own a share of firms' cash flow, and hand-to-mouth members, who spend their income each quarter. Each decile has its own energy budget shares, VAT exposure, marginal tax rates and labour supply elasticity. Shares come from the ONS's Effects of taxes and benefits (FYE2024) and Family spending (FYE2025); hand-to-mouth shares from the Resolution Foundation (2025) and Kaplan, Violante and Weidner (2014); labour supply elasticities from Bargain, Orsini and Peichl (2014) (`data/raw/household-evidence-2026/`).
- **Taxes by decile.** The basic rate's incidence and exposure at the margin come from a decile simulation (`calibrate_households.py`); the higher rate's (`sHR_j`, `kaph_j`) from the same simulation, with the spread of income within deciles fitted to six HMRC statistics for 2023-24 and a Pareto tail on the top decile (`calibrate_cbp_households.py`). At the basic rate's spread the simulation reproduces the basic-rate shares in the model exactly. Decile 1 is taken out of the higher rate: the ETB's high income tax for the bottom decile makes the simulation give it higher-rate income it is unlikely to have (`docs/evidence-note.md`, section 4).
- **Electrification.** Households replace boilers and cars as they wear out, choosing heat pumps and electric vehicles in response to expected running costs (`kh`, `kv`), from DESNZ's 2024 heat pump discrete choice experiment, Bushnell, Muehlegger and Rapson (2022), Nesta and the AA.
- **Fixed network charges** are paid as a lump sum by decile, in proportion to households (`xnfix`, weights `nfw_j`).

### 2. Firms

- **Three groups by energy intensity**, from the 2024 supply and use tables (`calibrate_sectors.py`). Each has its own costs (electricity, gas, oil, labour, capital, imported intermediates), price, Phillips curve, exports and electricity price. Domestic demand is shared between the groups by relative price (substitution `sigs` = 0.5, between Herrendorf, Rogerson and Valentinyi's (2013) value-added and final-expenditure estimates). Labour and capital move between groups at a cost: a group whose employment or capital grows 1% faster than the others' in a quarter pays a wage premium of `phil` = 5 or a return premium of `phir` = 15 log points, so relative employment gaps close with a half-life of about three quarters and capital gaps in about two and a half years (Artuç, Chaudhuri and McLaren, 2010; Lee and Wolpin, 2006).

| Group | Industries (2024 supply and use tables) | Share of output | Exports / output | Electricity / output | Electricity price (£/MWh) | Exempt supply | Levy share of price |
|---|---|---|---|---|---|---|---|
| 1 Energy-intensive manufacturing | 14: paper, chemicals, plastics, glass, cement, iron and steel, other metals, some food, aircraft repair | 3.3% | 44% | 2.5% | 168 | 70% | 3.8% |
| 2 Other electricity-intensive firms | 19: retail, food and drink service, accommodation, telecoms, warehousing, water and sewerage, rail, sport, museums, information services, and some mining, food, textiles, wood, printing and metal products | 16.0% | 10% | 2.2% | 249 | 7% | 8.1% |
| 3 Rest of the economy | 64 | 80.7% | 20% | 0.6% | 248 | 8% | 8.1% |
| Households | | | | | 302 (excl. VAT) | none | 7.2% |

Group 1 is manufacturing whose electricity and gas purchases are at least 2.5% of output, plus basic iron and steel (steelworks generate power from their own process gases, so their purchases understate their energy use). Group 2 is other industries whose electricity purchases are at least 1.5% of output. Energy industries and imputed rent are excluded. Manufacturers pay DESNZ's manufacturing price (16.8p/kWh, quarter 4 2025); other firms pay the price that makes business sales add up to 2025 consumption. The Energy Intensive Industries (EII) exempt supply (11.9 TWh in 2026-27, 13.5 TWh scaled to 2035 business demand) sits in group 1; British Industrial Competitiveness Scheme (BICS) relief (18 TWh at 2035 demand) is spread over manufacturers' remaining electricity.

- **Exports** of each group depend on its price against foreign goods: elasticity 3 for energy-intensive manufacturing (commodity-like goods), 1 for other electricity-intensive firms (mostly services) and 1.46 for the rest, so the export-weighted average is Batten and Millard's 1.5.
- **Fuel switching is gradual and limited.** Firms keep a share `lamg` = 0.794 of last quarter's mix of oil, gas and electricity, which gives a first-year elasticity of firms' gas use to its price of -0.2: between US panel estimates (-0.03 to -0.125 in the short run; Li et al.) and European firm-level evidence from 2022 (about -0.4; Martin et al., 2023). The long-run substitution between fuels, `sigman_g` = 0.096 for every group, is set so that industrial gas use falls 8.2% in the 2022 back-cast, as it did (`calibrate_eii_cbp.py`).
- **Energy-intensive plants close when energy costs squeeze their margins.** The number of plants `npl_g` falls with the group's energy cost share times the rise in its energy prices over its own price (`kplant_1` = 0.340), adjusting gradually (`rplant` = 0.9 a quarter, a half-life of about six and a half quarters, judgement). Fewer plants mean a smaller share of home demand and export markets; imports take the home sales closed plants lose (`msub`). The response is calibrated so that energy-intensive output falls 11% relative to other output in the 2022 back-cast, the mean across 22 European countries (`check_eii_europe.py`); the UK's 27.4% fall, partly for other reasons, is the bound (`kplant_1` = 1.227). Only group 1's plants respond.
- **Industrial electrification.** Gas-fired heating plant is replaced at 5% a year, with an electric share that responds to expected running costs (`ki` = 0.05, as households' heat pumps; no UK evidence for industry). Each pound of gas replaced costs `ri` = 2 pounds of electricity (price ratio 4.8 times boiler efficiency 0.85 over an effective coefficient of performance of 2).

### 3. Electricity supply

- **Two technologies and marginal pricing.** Gas-fired and clean generators supply electricity. Gas sets the wholesale price a share `omegag` of the time; otherwise clean output does. A share `cfdt` of generation is on fixed-price Contracts for Difference (CfDs), so its price does not follow the wholesale price.
- **The 2030s mix with Clean Power 2030 met** (`calibrate_mix.py`, from `data/raw/clean-power-2030/` and `data/raw/electricity-market-2026/`):

| Parameter | Value | Source |
|---|---|---|
| Gas share of generation (`mgen`) | 0.05 | NESO, Clean Power 2030 advice (November 2024): unabated gas under 5% of generation in a typical weather year |
| CfD share of generation (`cfdt`) | 0.36 | Ember (May 2026): CfD rounds 1 to 7, share of 2030 generation |
| Share of the time gas sets the wholesale price (`omegag`) | 0.50 | DESNZ (21 April 2026): about half the time by 2030 |
| Gas fuel share of power sector output | 0.0149 | 2024 fuel bill per unit of gas generation, times `mgen` |
| Capital share of power sector output (`alphaku`) | 0.8778 | what the labour share (0.1073) and fuel leave |
| Share of extra clean output that displaces gas (`dg`) | 0.5 | gas is the marginal plant half the time (DESNZ); bounds 0.25 and 1 |

- **Only half of extra clean output displaces gas.** With gas at 5% of generation, running mainly in windless winter spells, much extra clean output arrives when gas is not running and is curtailed or exported. Supply is `qe = (1-mgen)*qlc + mgen/dg*qg + (fstor + fcon)/dg`: gas generation moves by `dg/mgen` times the gap between demand and clean output, and extra demand is met half by gas and half by clean output that would otherwise be curtailed. Newbery and Chyong (2026) put the curtailment of an extra offshore wind MWh at 21.5% in a 94% clean 2030 system; displacement is lower still, as gas runs when the wind does not.
- **The merit-order effect.** More clean output lowers the wholesale price because gas sets it less often: `pw = omegag*mcg + (1-omegag)*pc - mo*(qlc - qe + fstor/(1-mgen))`, with `mo` = 0.6, half the GB short-run estimate of 1.67% per point of wind share (arXiv 1510.05854), since gas plant exits in the long run (bounds 0 and 1.2).
- **Clean capacity responds to its return.** Investors commit to clean capacity until its expected return covers the rental rate, less any cut in the cost of capital (`rlc`, `rdel`) and the learning saving: `rk - rlc - rdel - lcost + phie*(klc - klc(-1)) - beta*phie*(klc(+1) - klc) = plcf_12 - klc/epsr`. The elasticity of capacity to its excess return is `epsr` = 1 (illustrative; bounds 0.5 and 2).
- **A three-year build period.** New capacity produces 12 quarters after it is committed (`qlc = klc(-12)`), as DESNZ's 2026 offshore wind cost peer review recommends; investors commit on the price they expect then (`plcf_12`, a forward chain of the generators' price).
- **Curtailment is paid for on bills.** Curtailed clean output, `spill = (1-dg)*((1-mgen)*qlc - qe) - fstor - fcon`, is paid for by bill payers, as constraint payments are passed on today (NESO: balancing costs were £3.1bn in 2025-26): `dcur = cbill*sgen*spill` enters every retail price, and generators' owners receive it (80% abroad). In the bound generators bear it instead (`cgen = 1`), so they build less.
- **Learning by doing.** Each doubling of UK clean capacity cuts the cost of new capacity by 7.5%: a 15% learning rate (LBNL's estimate for wind; Rubin et al., 2015; Glenk, Meier and Reichelstein, 2021), half of it from UK deployment. Experience fades at 10% a year (Grubler). The fleet's average saving follows new vintages into service and enters as productivity in electricity supply. Bounds: 10% with a quarter from UK deployment; 20% with three quarters.

### 4. Retail energy prices

- **A price for each user.** Households and each firm group pay their own retail electricity price. The non-levy part follows costs (generation, networks and supply); the RO and FiT levies are the user's share of its price, a fixed real total spread over liable sales, so exempt supply pays none and the levies are a larger share of cheaper business prices (8.1% for most firms) than of household prices (7.2%). At 2035 demand retail revenue is £89.0bn a year at 2025 prices excluding VAT, and the RO and FiT levies are 7.5% of the average bill.
- **The household price cap.** As under Ofgem's cap, the wholesale part of households' electricity and gas prices is priced from forward prices for the delivery period, with Ofgem's lag: since October 2022 the cap is 3-1.5-12 [3], so half on prices observed a quarter before and half two quarters before (mean lag 4.5 months; Ofgem: about 5). The forward price observed k quarters before delivery is the wholesale price agents then expect, plus a forward premium that is zero in scenarios, so under perfect foresight it is the price that follows. Levies, network charges and announced changes, including the interventions, pass through on time. Businesses' prices follow costs within the quarter. The gap between what households pay and suppliers' costs falls on UK firms' cash flow.
- **Prices move by the wholesale share of the bill.** From Ofgem's cap model, the wholesale shares of households' costs (excluding EBIT and headroom) are 0.545 for gas and 0.391 for electricity (direct fuel only: the capacity market is treated as a levy); for businesses' gas, 0.886, the price paid by power producers over that paid by manufacturers (DESNZ, quarter 4 2025). Gas imports are valued at the wholesale part; the rest of the bill is UK value added.
- **Network charges.** The network built sooner (`dnet`) is recovered 98% through fixed charges (`nfix`), as the transmission demand residual has been a fixed charge per site since April 2023 (98% of transmission demand revenue: NESO, Five-Year View, 2031/32). Households pay the domestic band's 38.8% (`wnfix`, NESO's 2026-27 tariffs) as a lump sum; businesses pay from their cash flow; only 2% moves unit prices.
- **Support schemes.** The Energy Price Guarantee (households pay the cap less a discount, which government pays suppliers) is used only in the 2022 back-cast. The Electricity Generator Levy's receipts can be returned as an equal discount on households' gas and electricity prices (`dsup`, block 5).

### 5. Government

- **Budget and debt.** Government spends a fixed share of output and receives labour taxes, VAT, fuel duty, the electricity levies and the carbon tax. Debt interest and borrowing are in cash terms; 25% of gilts are index-linked. Costing follows OBR conventions: the static cost, then the fiscal effects of the economy's response.
- **Funding routes.** One instrument raises `xfin = fstat*(static cost) + phif*bg(-1)`: with `fstat = 1` it pays for the measure as it goes and corrects other fiscal effects gradually; with `fstat = 0` the government borrows first. The routes used are a lump-sum tax (a benchmark with no distortion), VAT, the basic rate of income tax, the higher rate, and borrowing for five years then income tax or spending cuts. HMRC's ready reckoner sets their static yields (1p on the basic rate £8,250m, 1pp of VAT £9,200m in 2027-28, grown with nominal GDP). The Bank looks through VAT changes.
- **A premium on borrowing.** Each percentage point of debt to GDP raises the rate on new government borrowing by `psib` = 3 basis points a year (bounds 1 and 4). US estimates cluster at 2bp to 4bp, three quarters of it term premia; the OBR's UK overlapping-generations model implies about 1bp over very large rises in debt (`data/raw/debt-premium-2026/`). The premium reaches the stock at its repricing rate (3.2% a quarter, from the OBR's ready reckoner), so at debt of 97% of GDP the marginal pound costs about 2.9% a year above Bank Rate once the stock has repriced. A third of the extra interest goes abroad (`fgilt` = 0.336, the DMO's share of gilts held overseas); half the premium reaches firms' cost of capital (`omegak` = 0.5; bounds 0 and 1). The public lender's loans are not counted in the debt that sets the premium centrally (`lbk = 0`; counted in full as a bound).
- **The debt rule.** Taxes correct 4% of extra debt a quarter (`phif` = 0.04), the smallest round value with a stable path in every route at the 4bp bound. This is a modelling requirement, not evidence about policy.
- **The Electricity Generator Levy** (`segl`, `tauegl` = 0.55) takes 55% of the rise in low-carbon generators' receipts outside CfDs when prices rise. A linear model cannot hold its benchmark kink, so it runs only on rising price paths from a price taken as the benchmark. New stations are exempt (`eglnew = 0`). With `ssup = 1` its receipts are returned as a discount on households' energy prices.

### 6. Monetary policy

The Bank sets Bank Rate by `rg = thetarg*rg(-1) + (1-thetarg)*(thetapdot*(CPI inflation excluding VAT changes) + thetay*(ye - ye_f))`, with Batten and Millard's coefficients (smoothing 0.81, inflation 1.5, output 0.125). The output term is the gap between GDP and potential, `ye_f`: GDP in the same economy with flexible prices (firms' prices, import prices and retail electricity prices, the cap included, adjust at once; wages are already flexible; real frictions stay). `build_flex_block.py` writes the flexible-price copy (`flex_vars.mod`, `flex_block.mod`) from the model file. With `gaprule = 0` the rule reacts to GDP's deviation from steady state instead, so the Bank leans against supply-side gains; this is reported as a modelling choice.

### 7. The rest of the world

The UK imports 48% of its gas and 54% of its oil (DUKES), valued at world prices; uncovered interest parity links Bank Rate and the exchange rate. Foreign owners hold 80% of generators (`fown`; about 82% of UK offshore wind capacity is owned by companies located overseas, Common Wealth from Crown Estate data) and 60% of network owners (`fownn`; SP Transmission is Spanish-owned, a quarter of SSEN Transmission Canadian-owned, and overseas investors hold 58.8% of UK quoted shares, ONS 2024). Bounds: 0.6 to 0.9 and 0.4 to 0.8. Income paid to them leaves the UK, so cutting curtailment and constraint payments raises UK consumption by more than GDP. The budgets imply the current account.

## Interventions as shocks

Each intervention is an announced path of exogenous variables from 2029 Q2 (April to June 2029). Their sizes and evidence are in `docs/evidence-note.md` and `cbp_sizes.csv`.

| Intervention | Variables | What they do |
|---|---|---|
| 1. RO and FiT levies paid from taxation | `dlev` (path from `calibrate_households.py`: OBR's RO and FiT costs, fading as 20-year RO support ends) | Each liable user's price falls by its levy share; the Exchequer pays |
| Bill support in a gas price spike, paid by the Electricity Generator Levy | `segl`, `ssup`, with a world gas price shock | The levy's receipts pay an equal discount on households' energy prices |
| 2. Public lending to clean power and transmission | `dfin` (transfer part of the saving), `an` (real part, as productivity of networks and supply), `gmarg` (the lender's net margin), `floss` (write-offs), `rlc` (the cut in the return new capacity must earn); paths from `calibrate_finance.py` and `finance.py` | Bills fall by the saving; investors (half abroad) earn less; more clean capacity is built |
| 3. The network on time | `fcon` (clean output no longer constrained off), `dcon` (the rest of the constraint costs off bills), `rdel` (lower cost of delay on new clean capacity), all three until the grid would have caught up (`ncatch`: April 2035, so 2029-30 to 2034-35), and `dnet` (the network built sooner, paid mostly through fixed charges, for five years) | Less curtailment and gas burned until 2035; bills fall; fixed charges rise for five years |
| 4. Storage | `fstor` (clean output delivered instead of curtailed), `dstor` (its cost on bills), `fstorf` (60% of its costs leaving the UK) | Less curtailment and gas; a lower wholesale price; a cost on bills |

**Public lending in more detail.** Public lending at gilts plus 0.5pp replaces private project debt at swaps plus 1.55pp (Moray West; gilts yield about 0.5pp more than swaps), so debt is 0.55pp cheaper and the cost of capital falls by gearing times that: 0.385pp for generation (70% debt) and 0.30pp for transmission (55% debt). The annual saving on each year's investment is the difference between capital recovery factors at the private cost of capital (8.5% for generation, a blend of CEPA's hurdle rates; 4.57% for transmission, RIIO-3's CPIH-real vanilla WACC) and at the cut rate, over lives of 25 and 45 years, on Clean Power 2030's £40bn a year of investment from 2029-30 to 2040-41. Half the saving is real (bounds 0 and 1); the rest is a transfer from the investors who would have financed the assets, half of them abroad (`fownf` = 0.5; bounds 0 and 0.8). The lender earns its margin less expected losses of 0.1% of the book a year (Moody's). The cut in the return new generation must earn (3.2%) brings forward capacity beyond the plan, financed on the same terms; each run iterates until the extra loan book changes by less than £1. Fiscal accounting: loans at fair value leave public sector net financial liabilities unchanged when made; net debt rises by the loans outstanding; write-offs are capital transfers. In the taxpayer-risk bound the spread over gilts is fair pay for risk, so no investor loses and taxpayers pay. Inputs and links: `data/raw/clean-finance-2026/finance_inputs.csv`.

## How the policies are run

- **Perfect foresight.** Paths are announced in 2029 Q2 and known from then; the model is solved by perfect foresight over 200 quarters, following its stable solution once the known shocks end (`climate_dsge.foresight`). A borrowing route switches rules after five years (no debt correction while debt builds up, then the debt rule). Shocks that are news when they happen (a write-off in cheaper finance's stress run, gas price shocks) are added as surprises: the model is linear, so the path is the anticipated path plus the response to the news.
- **Horizons.** Ten-year averages (2029-30 to 2038-39), five-year averages and 2040-41. Present values use HM Treasury's Green Book discount rates, converted to pounds with real growth of 1.5% a year.
- **Pounds.** The model's percentage changes are applied to GDP at market prices (and 56% of it for consumption) in 2025 prices.
- **Bills.** A typical household's dual-fuel bill (£ a year) applies the model's price changes to 2025-26 bill levels at typical use (DESNZ: electricity £1,077 for 3,400 kWh; gas £822 for 11,200 kWh), plus its fixed network charges.

## World price shocks and the 2022 back-cast

The same model runs world energy price shocks, the question Batten and Millard's model was built for.

- **World gas and oil price shocks** (`price_shocks.py`). The world gas price (`eps_pgw`) or oil price (`eps_ppw`) rises 10% and fades at 0.9 a quarter, or doubles for four quarters and then fades (a stylised version of 2026, when UK wholesale gas prices more than doubled). A third gas path adds 2022's market fear: the forward prices that set the price cap sit above expected costs by the ratio the 2022 back-cast found from October 2022 to June 2023 (a scenario lever, not a calibrated mechanism). Each runs in the 2035 economy of the interventions and in the 2025 economy (`economy-2025/`: 2025's electricity mix, households, firm groups and demand, without the 2035 supply features), on the central set-up: the Bank's rule on the gap from potential (with a flexible-price copy built for each economy), the 2022 recalibration of energy-intensive firms, overseas owners, the premium on government borrowing and VAT steadying debt. Retail prices are computed from price levels (the wedges in `levels.py`, iterated along each path). No policy response is modelled. A doubling is outside the range where a linear model is accurate: retail prices are corrected to second order, but quantities, spending and the import bill stay linear, so those results are indicative. Results: `outputs/price_shocks/`.
- **Resilience runs** (`run_cbp.py`): a 10% rise in world gas prices in the 2035 economy with and without storage and flexibility, and with bill support paid for by the Electricity Generator Levy (`docs/interventions.md`).
- **The 2022 back-cast** (`backcast_2022.py`) runs 2022's gas shock through the 2021-22 economy (the 2025 economy with 2021's electricity mix: gas 39.9% of generation, CfDs 7.4%, gas setting the price 98% of the time). Each quarter's gas price is a surprise matched to the System Average Price; the cap's forward premia are matched to Ofgem's wholesale allowances, non-wholesale costs follow Ofgem's allowances, and households pay the cap less the Energy Price Guarantee. It sets two parameters (industrial gas use and energy-intensive output, block 2) and reports the rest against the outturns: bills, CPI gas and electricity, business gas prices, household and industrial gas use, energy-intensive output, CPI inflation, Bank Rate and GDP (`outputs/backcast_2022/scorecard.csv`). A variant adds Brent oil prices; another uses the model's own forward prices, which show how far its expectations fall short of 2022's forward prices. As in the calibration, the Bank's rule reacts to GDP and there is no premium on government borrowing.

## Key assumptions

| Assumption | Value | Bounds or sensitivity | Basis |
|---|---|---|---|
| Electricity mix | Clean Power 2030 met and held | | NESO, Ember, DESNZ |
| Share of extra clean output displacing gas (`dg`) | 0.5 | 0.25, 1 | Gas marginal half the time; 0.65 with storage (judgement) |
| Energy demand | 2035, NESO FES 2025 Holistic Transition, 2025 real prices | | Half the car fleet electric is an assumption |
| Build period | 3 years | | DESNZ (2026) |
| Who pays for curtailment | Bill payers | Generators | NESO |
| When a late grid would catch up (`ncatch`) | April 2035 | 2032; never | LCP Delta and Cornwall Insight's dates for 95% clean power (judgement) |
| Learning | 15% a doubling, half UK, fading 10% a year | 10% and a quarter; 20% and three quarters | LBNL, Rubin et al., Glenk et al., Grubler |
| Capacity elasticity (`epsr`) | 1 | 0.5, 2 | Illustrative; evidence thin |
| Merit-order effect (`mo`) | 0.6 | 0, 1.2 | Half the GB short-run estimate |
| Firms' first-year gas elasticity | -0.2 (`lamg` = 0.794) | | US panel and European 2022 evidence |
| Long-run fuel substitution (`sigman_g`) | 0.096 | | Industrial gas use in 2022 (-8.2%) |
| Plant closures (`kplant_1`) | 0.340 | 1.227 (UK outturn) | European mean fall in energy-intensive output in 2022 (-11%) |
| Export elasticities | 3, 1, 1.46 (average 1.5) | 6, 2, 2.9 | Batten and Millard's average; commodity-like goods for group 1 |
| Substitution between groups (`sigs`) | 0.5 | 0.2, 1.0 | Herrendorf et al. (2013) |
| Reallocation costs (`phil`, `phir`) | 5, 15 | 0 to 10, 0 to 30 | Artuç et al. (2010), Lee and Wolpin (2006) |
| Debt premium (`psib`) | 3bp a year per pp of debt to GDP | 1, 4 | US estimates; OBR OLG model |
| Premium reaching firms (`omegak`) | 0.5 | 0, 1 | Corporate bonds price off gilts; much other finance does not |
| Overseas share of extra interest (`fgilt`) | 0.336 | | DMO |
| Public lender's loans in the premium | Not counted | Counted in full | Fiscal rules net them; bond supply barely changes |
| Debt rule (`phif`) | 0.04 a quarter | | Smallest stable round value |
| Foreign ownership (`fown`, `fownn`) | 0.8, 0.6 | 0.6 to 0.9, 0.4 to 0.8 | Common Wealth; ONS |
| Interest rate rule | Batten and Millard's coefficients on the gap from potential | On GDP (`gaprule = 0`) | Batten and Millard (2024) |
| Levies and retail revenue | Fixed real sums; revenue grows with real GDP at 1.5% a year | | OBR; DESNZ |
| HMRC's 2027-28 yields | Grow with nominal GDP | | HMRC |

## Key sources

| Source | Used for |
|---|---|
| Batten and Millard (2024), Energy and climate policy in a DSGE model of the United Kingdom, Bank of England Staff Working Paper 1,064 | The core model and 27 of its parameters |
| ONS, Input-output supply and use tables (2024 tables, Blue Book 2026) | Firm groups: costs, output and exports by industry; base shares |
| DESNZ, Digest of UK Energy Statistics (DUKES) 2026; Energy Trends 5.2 | Gas and oil import shares; electricity sales |
| DESNZ, Quarterly Energy Prices (March 2026) | Manufacturing electricity and gas prices; gas prices paid by power producers |
| DESNZ, Calculating the level of the Renewables Obligation for 2026 to 2027; RO and FiT indexation annexes; DBT, BICS final subsidy report | EII exempt supply; levy costs; BICS relief |
| OBR, Economic and fiscal outlook (October 2026; November 2025 Box 4.2) | CfD and capacity market levies; nominal growth; debt; the debt interest ready reckoner |
| HMRC, Direct effects of illustrative tax changes (June 2025); HMRC income tax statistics 2023-24 | Static yields; the higher rate's incidence |
| ONS, Effects of taxes and benefits FYE2024; Family spending FYE2025; Resolution Foundation (2025); Kaplan, Violante and Weidner (2014); Bargain, Orsini and Peichl (2014) | Households by decile; hand-to-mouth shares; labour supply |
| NESO, Clean Power 2030 advice (November 2024); Ember (May 2026); DESNZ press release (21 April 2026) | The 2030s mix |
| NESO, Future Energy Scenarios 2025, Holistic Transition | 2035 energy demand |
| DESNZ, Offshore wind generation cost peer review (2026); LBNL; Rubin et al. (2015); Glenk, Meier and Reichelstein (2021); Grubler (IIASA) | Build period; learning |
| NESO, Balancing costs (2026); Newbery and Chyong (2026), EPRG working paper 2505 | Curtailment payments; displacement of gas |
| Ofgem, price cap methodology (2021 and 2022) and pre-levelised rates model (January to March 2027) | The cap's lag; households' wholesale shares; the back-cast |
| NESO, Five-Year View and 2026-27 TNUoS tariffs | Fixed network charges; households' share |
| US estimates of the debt premium; OBR's OLG model; DMO, gilt holdings | The premium on borrowing |
| Common Wealth (Crown Estate data); ONS, Ownership of UK quoted shares (2024) | Foreign ownership |
| Herrendorf, Rogerson and Valentinyi (2013); Artuç, Chaudhuri and McLaren (2010); Lee and Wolpin (2006) | Substitution and reallocation between firm groups |
| Li et al.; Martin et al. (2023); Eurostat industrial production (22 European countries) | Firms' gas elasticity; energy-intensive output in 2022 |

Every raw input, with its link, is in `data/raw/<source>/` with a manifest. The evidence for each intervention's size is in `docs/evidence-note.md`.

## Sense checks

| Check | Expected | Result |
|---|---|---|
| Unique stable solution (Blanchard-Kahn) in every run | All roots stable | Pass; checked in every run and reported in `outputs/results.json` |
| Python against Dynare: impulse responses with each interest rate rule, and both perfect-foresight runs (`run_dynare.m`) | Agree to solver precision | Pass (about 5e-11; `validation/check_dynare.py`) |
| The flexible-price copy changes only the price frictions | Same steady state and real block | Pass (`tests/test_cbp.py`) |
| The budgets imply the current account with every channel on | Identity | Pass |
| Costing lines add up to minus the change in borrowing | Identity | Pass |
| Groups add up to the single-firm aggregates; levy shares by user average to one | Identity | Pass |
| Liable supply equals final consumption less EII and BICS supply | Identity | Pass |
| Firms' first-year gas elasticity | -0.200, long run unchanged | Pass (`calibrate_switching.py`) |
| The cap's lag weights follow Ofgem's formula | Mean lag 4.5 months (Ofgem: about 5) | Pass |
| Storage displaces gas and curtailment one for one; fixed network charges leave unit prices unchanged | By construction | Pass (`tests/test_cbp.py`) |
| The levies taken off bills: 7.5% of £89.0bn of retail revenue | About £6.7bn a year | Pass (five-year average £6.7bn) |
| The levy wedge's deadweight loss: half x elasticity x 7.5%² x electricity's 3.0% of GDP, at an elasticity of 0.5 | About 0.004% of GDP | Consistent: the levies' own effect comes mainly from demand, not efficiency |
| Storage's cost: half of £70k/MW/year for 25 GW, over £89bn of retail revenue | About 1% of retail prices | Pass (`dstor` = 0.98%) |
| The network on time: 6.81 TWh of 388 TWh sold in 2035 | 1.8% of electricity output | Pass (`fcon` = 0.0176) |
| The debt premium's marginal cost: 3bp x 97% debt to GDP | About 2.9% a year above Bank Rate | Pass |

## Validation

- **Dynare.** `run_dynare.m` runs the model in Dynare with each interest rate rule and both perfect-foresight paths (the levy path and cheaper finance's); `validation/check_dynare.py` compares them with Python.
- **The 2022 back-cast** (`backcast_2022.py`) feeds the 2025 economy (`economy-2025/`, with 2025's electricity mix and gas setting the price 98% of the time, as in 2021) Ofgem's wholesale and non-wholesale allowances and the Energy Price Guarantee. It calibrates households' bills (they match Ofgem's cap and CPI gas by construction) and two firm parameters (industrial gas use and energy-intensive output, above); it is not an independent test of them.
- **Energy-intensive output across Europe** (`check_eii_europe.py`): the mean relative fall in energy-intensive output in 2022 across 22 European countries is 11%, unrelated to the size of each country's energy price rise.
- **Locked outputs.** After `python cli.py run`, `python cli.py validate` compares every output with the locked baselines in `validation/_baselines/`, checks the results header and its sense checks, and reruns the Dynare comparison and the Dynare-readiness check.
- **Review runs**: the sensitivities, funding routes, packages, model choices and ranges are in `review/`.

## Limitations

- **Small effects, levels not growth.** Effects are hundredths of a per cent of GDP and one-off shifts in its level: the model has no channel through which policy raises trend growth.
- **One 2035 economy, held.** Demand is set to 2035 and held: the model does not follow demand as it grows from 2029 to the 2050s. Households' and firms' responses in switching to heat pumps and electric vehicles keep 2025 values (in Holistic Transition every new car is electric from 2030, so the true response is near zero). The gas import share, wholesale and network shares of bills, the CfD and capacity market levy path (OBR, held in real terms) and the firm groups' 2024 cost shares stay as they are. A late Clean Power 2030 (83% to 86% clean in 2030, as Cornwall Insight and LCP Delta forecast) is not modelled.
- **Curtailed clean output earns the economy nothing.** Exports would earn something, so the cost of curtailment is an upper bound.
- **No input-output links between firm groups.** Energy-intensive goods are mostly inputs to other UK firms; here each group sells to final demand and exports, and consumption, investment and government buy the same mix of groups.
- **Reallocation costs are a reduced form**, and investment by group is what the change in each group's capital implies.
- **Prices by user are stylised.** The non-levy part of every user's price moves in proportion; all manufacturers pay the manufacturing price; EII and BICS volumes are placed by rule. The CfD and capacity market levies use the RO and FiT exemptions (in practice EIIs are exempt from CfDs but pay the capacity market, and BICS the reverse).
- **A stylised price cap.** Ofgem's lag applies to forward prices that are the model's expectations; suppliers' hedging, Ofgem's later adjustments and fixed-price tariffs are not modelled. In the 2022 back-cast, with the model's own forward prices households' gas bills rise 212% to 2023 Q1 against 373%: agents expect high prices to fade, while in 2022 forward prices sat far above spot. Large gas shocks are therefore understated for households.
- **A linear model.** The debt premium rises in proportion to debt, so the model cannot show abrupt rises in yields (as in September 2022); the evidence for its size is mostly American. Large changes (gas falling by half at the 1pp finance bound) stretch the linearisation. Price levels are corrected to second order only in large-shock runs.
- **The debt rule's speed is set by the model's needs** and moves the routes on its own.
- **Perfect foresight.** Except for news shocks, everything is known from 2029, so households and firms respond to later changes in advance.
- **Households stay in their decile**; labour supply responds by decile with one elasticity each, which decides the income tax routes (half the hours response is shown as a sensitivity).
- **Pounds.** The model's economy excludes owner-occupied housing (imputed rent was £289bn of £1,709bn household spending in 2024), so if housing services do not respond the £ figures are about a tenth too high.
- **Plant closures are calibrated to one episode** (2022) and to the European mean; closures that do not reverse when prices fall, and closures for reasons other than energy costs, are not modelled.

## Code map

All in `models/levy-reform/` unless stated; `python cli.py run` runs them in this order.

1. `models/calibration/calibrate.py` rebuilds the base parameters (`base_2025.mod`) from public data.
2. `calibrate_mix.py` writes `mix_2030s.mod`; `calibrate_demand.py` the 2035 demand factors and electricity sales; `calibrate_supply.py` `supply.mod` and `build_lag.mod`; `calibrate_retail.py` `retail.mod` (wholesale shares, cap weights and the cap's components for the back-cast).
3. `calibrate_households.py` writes `energy_2035.mod`, `decile_params.mod`, `quintile_params.mod` and `levy_path_shocks.mod`; `calibrate_switching.py` sets `lamg` (`switching.mod`); `calibrate_sectors.py` writes `sector_params.mod`; `calibrate_finance.py` the cheaper-finance inputs.
4. `check_eii_europe.py` checks the European evidence; `calibrate_eii_cbp.py` runs the 2022 back-cast (`backcast_2022.py`, on the 2025 economy in `economies.py`) to set `eii_2022.mod`; `calibrate_cbp_households.py` writes `cbp_household_params.mod`; `build_flex_block.py` writes the flexible-price copy.
5. `run_cbp.py` runs every intervention under every funding route, with `funding.py` (the funding routes and levy path) and `finance.py` (cheaper finance's paths and loan book), and writes `outputs/cbp/` and `outputs/results.json`. `backcast_2022.py` reports the 2022 back-cast (`outputs/backcast_2022/`) and `price_shocks.py` runs the world gas and oil price shocks (`outputs/price_shocks/`). The scripts in `review/` run the sensitivities, ranges, packages and model choices.
6. `write_cbp_tables.py` writes the results tables in `README.md`, `docs/interventions.md` and `docs/evidence-note.md` from the outputs.
7. `run_dynare.m` runs the model in Dynare; `validation/check_dynare.py` compares it with Python.
