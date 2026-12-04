# What would energy market policies do to bills, growth and the wider economy?

**Status: 3 December 2026.** The interventions' sizes were signed off on 2 and 3 December 2026 after the review checks (`models/levy-reform/review/`). Present values are discounted at the Green Book's 3.0%. The evidence is in [evidence-note.md](evidence-note.md) and the model in `models/levy-reform/methodology.md`. Results come from `models/levy-reform/run_cbp.py`, written to `models/levy-reform/outputs/cbp/*_central.csv`; ranges from `review/sensitivity_cbp.py` and `ranges_cbp.py`; the funding matrix from `review/financing_matrix.py`. The tables are written from those outputs by `write_cbp_tables.py`.

## The question, and the short answer

**The question.** What would the policies most often proposed for Britain's electricity market actually do to bills, to growth and to the wider economy? This note answers in three steps:
1. **Bills and the energy market.** What each intervention consists of, how it cuts bills, whether it is feasible, and its costs and trade-offs. The interventions fall into two groups: those that change who pays, and those that cut what the system costs.
2. **Growth.** What each does to GDP and household consumption, and how the way it is paid for changes that.
3. **The wider economy.** Inflation and interest rates, public debt, investment, hours and wages, energy-intensive industry, trade and gas imports, households across the income distribution, and resilience to gas price shocks.

**The short answer.**
- **Bills.** Changing who pays cuts bills most and soonest: taking the levies off bills saves a typical household about £78 in 2029-30, fading to £4 by 2040-41 as the contracts end. Cutting what the system costs saves less: £13 a year by 2040-41 with cheaper finance, and about £8 a year with the network on time until a late grid would have caught up, in 2035.
- **Growth.** Cutting what the system costs raises GDP whichever tax steadies debt. Cheaper finance gains most (+0.024% over ten years), but only if markets look through the public lender's loans. The network on time adds +0.011% if a late grid would catch up in 2035 (+0.005% if in 2032, +0.033% if never), and storage +0.007%. Changing who pays raises GDP only where the tax that pays for it costs less than the policy returns: in this model VAT does, income tax doesn't.
- **The wider economy.** Inflation and Bank Rate move by hundredths of a point. Cheaper finance raises investment most (+0.16% over ten years); the network on time and storage cut gas imports (£0.6bn to £0.7bn a year). Taking the levies off bills does most for energy-intensive industry (+0.4%).
- **Trade-offs.** None is a free lunch. Each moves income between groups, and each carries costs the model prices only in part: the tax that pays, credit risk, the network paid for sooner, storage bought abroad, and local and political costs it can't value. Each intervention's appraisal, at the end, sets them out.
- **Scale.** Every effect is a change in the level of GDP of hundredths of a per cent, not a change in its growth rate.

**Taken together.** The model is linear, so a package is the sum of its parts, except where they overlap: the network on time and storage claim some of the same curtailed power, so in the packages storage delivers 4 TWh, its low bound, rather than 8, at the same cost (`review/packages_cbp.py`; the netting was agreed on 3 December 2026, its size is a judgement). Ten-year averages; bills in £ a year for a typical household; investment over ten years; gas imports for power over five:

<!-- generated:cbp-packages -->
| Package | GDP 10 yrs | GDP 2040-41 | Consumption 10 yrs | Decile 1, 10 yrs | Decile 10, 10 yrs | Bill 2029-30 | Bill 2040-41 | Investment 10 yrs | Change in gas imports for power, 5 yrs (a year) | Public debt 2033-34 (points of GDP) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cut what the system costs (2, 3 and 4) | +0.031% | +0.052% | +0.045% | +0.037% | +0.039% | -£2 | -£8 | +0.161% | -£1.0bn | -0.08 |
| The same, loans counted as debt | -0.171% | -0.273% | +0.109% | +0.024% | +0.284% | -£2 | -£6 | -1.071% | -£1.0bn | +0.07 |
| All four (levies paid by VAT) | +0.054% | +0.068% | -0.002% | +0.021% | -0.020% | -£80 | -£12 | +0.259% | -£0.8bn | -0.08 |
| The same, loans counted as debt | -0.148% | -0.257% | +0.063% | +0.007% | +0.226% | -£80 | -£10 | -0.973% | -£0.8bn | +0.07 |
<!-- /generated:cbp-packages -->

- **Cutting what the system costs, together,** raises GDP 0.031% over ten years and 0.052% by 2040-41 (£10.7bn in present value), and consumption 0.045%: 0.037% for the poorest decile and 0.039% for the richest. The bill is £2 lower at first, as storage's costs offset most of the early savings, and £8 lower by 2040-41; investment rises 0.16% and gas imports for power fall £1.0bn a year.
- **Adding the levies, paid by VAT,** raises GDP to 0.054% over ten years and cuts the first-year bill by £80. Consumption barely moves (-0.002%), as VAT falls on spending: it rises for the poorest decile (+0.021%) and falls for the richest (-0.020%).
- **The loans decide the sign.** If markets count the public lender's loans as debt, the system-cost package lowers GDP 0.171% over ten years, and all four 0.148%. Consumption still rises, as more interest is paid to UK savers.
- **So does when a late grid would catch up.** In 2032, the system-cost package adds +0.025% over ten years; never, +0.052% (model choices table, below).
- **Storage adds little once the network is on time.** In the packages it delivers half the curtailed power at the same cost, so its own part is slightly negative for GDP (-0.004% over ten years) and adds about £5 a year to bills, though it still adds 0.008% to consumption. Its case then rests on resilience, and on the services the model assumes are worth their cost.
- **Check:** the network on time and storage simulated together match the sum of their separate runs to within 2e-7 points, so the parts can be added.

## The interventions, in two groups

**Step 1, bills and the energy market.** Agreed on 3 December 2026, the interventions are grouped by how bills fall:
- **Change who pays: bills fall because someone else pays.** Taking the levies off bills (1), and bill support in a gas price spike paid for by the Electricity Generator Levy (resilience, below).
- **Cut what the system costs: bills fall because the system costs less to build and run.** Cheaper public finance (2), the network on time (3) and storage (4). Cheaper finance is part real saving and part transfer: investors earn less and taxpayers carry the credit risk.

**Steps 2 and 3, growth and the wider economy,** follow the results. The groups answer the growth question differently. Cutting system costs raises GDP whichever tax steadies debt. Changing who pays is a bills and distribution policy: its growth effect is the policy's own effect, shown first (paid by a lump-sum tax, a benchmark), less the cost of the tax that pays for it.

Each intervention is appraised in full at the end of this note: what it consists of, whether it is feasible in practice and politically, its theory of change, its costs and trade-offs, and what the model finds.

| Group | # | Intervention | What it does | Feasible? | Who pays or loses |
|---|---|---|---|---|---|
| Change who pays | 1 | **Pay the Renewables Obligation (RO) and Feed-in Tariff (FiT) levies from taxation instead of electricity bills** | The Exchequer pays the legacy renewables subsidies now charged on every electricity bill, from April 2029 until the contracts end (about 2037) | Yes. Precedent: 75% of households' RO costs are already Exchequer-funded for 2026-27 to 2028-29 | Taxpayers, through the funding route |
| Change who pays | | **Bill support in a gas price spike, paid for by the Electricity Generator Levy** | The levy (55% of low-carbon generators' receipts above a benchmark price) recycles their windfall as an equal discount on households' gas and electricity bills while prices are high | Yes. The levy exists and is to be extended beyond 2028; recycling its receipts to bills is a choice | Low-carbon generators outside CfDs, 80% owned overseas; new stations are exempt |
| Cut what the system costs | 2 | **Lend public money to new clean power and transmission at gilts plus 0.5pp** | A public lender replaces private project debt, cutting the cost of capital by about 0.4pp for generation and 0.3pp for transmission | In part. The vehicles exist (National Wealth Fund, Great British Energy, Great British Grid), but a loan book over £300bn in cash by 2040-41 would be far beyond anything to date. The debt rule counts loans as assets | Private investors (half abroad); taxpayers carry the credit risk; public debt rises |
| Cut what the system costs | 3 | **Connect new generation and build the transmission network on time** | The value of recovering a year: getting the transmission reinforcements and grid connections Clean Power 2030 needs back on time, as big projects slip, through the levers that act on delivery: buying ahead of consent, faster building and consenting, a reordered connections queue, and bill discounts near new lines. Less clean power is turned off for lack of network, less gas is burned to replace it, and new clean projects face less costly delay. Bill payers pay for the network sooner, through fixed charges | Hard. Key projects are already late (Eastern Green Link 1 by 16 months) and the NAO found no significant acceleration; backed by the government; new overhead lines are contested locally and by some parties | Bill payers pay sooner; generators lose constraint income (mostly overseas owners); gas plants lose balancing income; host communities |
| Cut what the system costs | 4 | **Build storage to use clean power that would otherwise be curtailed** | Batteries and long-duration storage, sited where curtailment happens, deliver surplus clean power when gas would run | Yes for batteries, slower for long-duration storage. The plan is 23-27 GW of batteries and 4-6 GW of long-duration storage by 2030; local objections centre on fire safety | Bill payers pay for storage, much of it imported equipment; generators lose curtailment payments (mostly overseas owners); gas plants lose peak income |

**Dropped.**
- **Paying the transmission residual network charge from taxation.** Since April 2023 the residual has been a fixed charge per site, so taking it off bills changes no one's price per unit. Paying it from taxation is a lump-sum transfer to bill payers. Rerun that way, GDP falls under VAT and income tax. Households would still save about £80 a year at NESO's 2026-27 domestic tariff (£0.22 a site a day; evidence note), more as network spending rises; it is a bills policy, not a growth policy.
- **Connecting new data centres and factories sooner:** its size is too uncertain.

The model keeps both switches.

## How to read the results

- Every run uses the Bank's rule on the gap from potential, energy-intensive firms recalibrated to 2022, and plant closures calibrated to the European mean.
- GDP and consumption are % changes from the baseline. The headline is the average over ten years, 2029-30 to 2038-39. The five-year average (2029-30 to 2033-34) and the level in 2040-41 are also shown. GDP is output produced in the UK; consumption follows UK incomes, so it also shows money flowing to or from overseas owners.
- **Present value** adds up the gain in GDP, or in household consumption, over 2029-30 to 2040-41: £bn in 2025-26 prices, discounted to 2025-26 at 3.0% a year, the Green Book rate since HM Treasury's 2026 review ([HM Treasury](https://www.gov.uk/government/publications/green-book-discount-rate-review-2026/green-book-discount-rate-review-hm-treasury-response); 3.5% before). The effects are changes in levels, so they don't grow over time; the present value shows what they add up to.
- **GDP per £1 of tax** is the GDP gained over ten years, in cash, divided by the tax raised to pay for it. It is shown only where the Exchequer pays as it goes. The levies' first row is their own effect: paid by a lump-sum tax on savers, a benchmark with no tax distortion.
- **Household bill** is the change in a typical dual-fuel bill in £ a year at 2025-26 bill levels, £1,077 electricity and £822 gas (Department for Energy Security and Net Zero, DESNZ): the change in prices at typical use, plus the typical household's fixed charges for the network built sooner.
- **Who pays** is £bn a year, cash, averaged over five years. Positive means that group gains.

## Funding

Intervention 1 costs the Exchequer directly. It runs under five routes:
- VAT, paying as it goes;
- the basic rate of income tax, paying as it goes;
- the higher rate of income tax, paying as it goes;
- borrowing for five years, then the basic rate brings debt back down;
- borrowing for five years, then spending cuts bring it back down.

Borrowing carries a cost. Each point of debt to GDP adds 3 basis points a year to the government's borrowing rate on the whole debt stock as it reprices, and half of that reaches firms. About a third of the extra interest goes to overseas holders of gilts. Markets are assumed to look through the public lender's loans, which are matched by assets; counting them as debt is a sensitivity (intervention 2). Interventions 2 to 4 have no direct Exchequer cost: VAT (or income tax for 2) only steadies debt and barely moves.

**The higher rate.** Raising the levies' cost on the higher rate alone needs about 2.6p for five years (against 0.64p on the basic rate), on roughly a sixth of taxpayers. Half the cost falls on the top tenth of households and most of the rest on the seventh to ninth. The rise taxes their income at the margin, so they work less: GDP is 0.127% lower over ten years, about £1.13 of GDP for each £1 raised, against 30p on the basic rate. The poorest deciles pay little of it, and the bottom decile none. How each decile pays and responds comes from the simulation that sets the basic rate's incidence, with the spread of income fitted to HMRC's 2023-24 statistics (evidence note, section 4). The cost turns on how much higher-rate taxpayers cut their hours, which the model sets at the top of the evidence: at half that response the route costs about as much GDP as the basic rate.

**With the gilt premium at its upper bound (4bp a year per point of debt to GDP, against 3bp):**

<!-- generated:cbp-premium -->
| Borrowing route | GDP 5 yrs | GDP 10 yrs | Consumption 10 yrs | Central GDP 10 yrs (3bp) |
| --- | --- | --- | --- | --- |
| 1 Levies: borrow, then income tax | +0.032% | -0.030% | +0.003% | -0.023% |
| 1 Levies: borrow, then cut spending | +0.005% | -0.032% | +0.105% | -0.023% |
<!-- /generated:cbp-premium -->

The premium rises smoothly with debt. It cannot show a sudden repricing like September 2022's; a stress scenario for that would need its own evidence.

## Results (steps 1 and 2): bills, growth and who pays

<!-- generated:cbp-results-full -->
| Intervention (funding) | GDP 10 yrs | Consumption 10 yrs | Decile 1, 10 yrs | Decile 10, 10 yrs | GDP 5 yrs | GDP 2040-41 | GDP, present value | Consumption, present value | GDP per £1 of tax | Tax change, 5 yrs | Debt 2033-34 (% GDP) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 RO and FiT levies: own effect (lump-sum tax, benchmark) | +0.038% | +0.040% | +0.059% | +0.049% | +0.050% | +0.013% | £11.3bn | £6.4bn | 43p | lump-sum tax (benchmark) | -0.2 |
| 1 (VAT) | +0.023% | -0.046% | -0.017% | -0.059% | +0.025% | +0.016% | £7.1bn | -£6.7bn | 21p | VAT +0.79pp | 0.0 |
| 1 (basic-rate income tax) | -0.030% | -0.022% | +0.045% | -0.009% | -0.046% | +0.005% | -£8.0bn | -£3.8bn | -30p | Basic rate +0.64p | -0.1 |
| 1 (higher-rate income tax) | -0.127% | -0.087% | +0.087% | -0.282% | -0.165% | -0.033% | -£36.8bn | -£15.2bn | -113p | Higher rate +2.57p | 0.0 |
| 1 (borrow, then basic-rate income tax) | -0.023% | +0.005% | +0.063% | +0.035% | +0.037% | -0.075% | -£9.4bn | -£0.8bn |  | none for five years | +0.7 |
| 1 (borrow, then cut spending) | -0.023% | +0.101% | +0.110% | +0.113% | +0.011% | -0.042% | -£8.0bn | £17.1bn |  | none | +0.6 |
| 2 Public lending (VAT steadies debt) | +0.024% | +0.013% | +0.026% | -0.020% | +0.009% | +0.056% | £8.9bn | £3.4bn |  | VAT -0.02pp | -0.1 |
| 2 (VAT; markets count the loans as debt) | -0.178% | +0.077% | +0.013% | +0.226% | -0.115% | -0.269% | -£60.9bn | £11.1bn |  | VAT +0.01pp | +0.1 |
| 2 (income tax steadies debt) | +0.019% | +0.027% | +0.021% | -0.007% | +0.004% | +0.056% | £7.6bn | £5.6bn |  | Basic rate -0.02p | -0.1 |
| 3 Network and connections on time | +0.011% | +0.023% | +0.020% | +0.025% | +0.015% | +0.005% | £3.3bn | £4.1bn |  | VAT -0.02pp | 0.0 |
| 4 Storage | +0.007% | +0.052% | +0.022% | +0.086% | +0.007% | +0.007% | £2.3bn | £9.5bn |  | VAT -0.01pp | 0.0 |
<!-- /generated:cbp-results-full -->

Public lending's first two rows differ only in whether markets count the public lender's loans as debt (agreed 3 December 2026: show both). The debt rule counts them as assets, but gilt markets may still price the extra borrowing behind them; the model can't say which.

**Ranges** (ten-year averages). Low and high combine each driver's swing across its bounds, treating the drivers as independent. The last column reruns each intervention with the Bank reacting to GDP rather than the gap from potential: a modelling choice, not an uncertain parameter, so it is kept out of the range.

<!-- generated:cbp-ranges -->
| Intervention | GDP 10 yrs: low, central, high | Consumption 10 yrs: low, central, high | Biggest driver of GDP | Under a Bank rule on GDP (GDP, consumption) |
| --- | --- | --- | --- | --- |
| 1 Levies (VAT) | +0.023%, +0.023%, +0.028% | -0.047%, -0.046%, -0.036% | Plant closures (European mean to UK outturn) | +0.011%, -0.060% |
| 2 Public lending | +0.015%, +0.024%, +0.051% | +0.002%, +0.013%, +0.031% | Cost of capital cut (0.25pp to 1pp) | +0.015%, -0.014% |
| 3 Network on time | +0.005%, +0.011%, +0.038% | +0.007%, +0.023%, +0.063% | Grid catches up (2032 to never) | +0.007%, +0.018% |
| 4 Storage | -0.006%, +0.007%, +0.020% | 0.000%, +0.052%, +0.098% | Curtailed power delivered (4 to 12 TWh) | +0.005%, +0.046% |
<!-- /generated:cbp-ranges -->

**Model choices** (ten-year GDP; `review/model_choices_cbp.py`): each headline under the choices it rests on, beside its central value. Blank where a choice doesn't apply. Packages are sums of their parts.

<!-- generated:cbp-model-choices -->
| GDP, 10 yrs | Central | Bank rule on GDP | Half the hours response | Markets count the public loans as debt | Grid catches up in 2032 | Grid never catches up |
| --- | --- | --- | --- | --- | --- | --- |
| 3 Network on time | +0.011% | +0.007% |  |  | +0.005% | +0.033% |
| 2 Cheaper finance | +0.024% | +0.015% |  | -0.178% |  |  |
| 4 Storage | +0.007% | +0.005% |  |  |  |  |
| 1 Levies (VAT) | +0.023% | +0.011% |  |  |  |  |
| 1 Levies (basic rate) | -0.030% | -0.020% | +0.011% |  |  |  |
| 1 Levies (higher rate) | -0.127% | -0.065% | -0.030% |  |  |  |
| Package: cut what the system costs | +0.031% | +0.019% |  | -0.171% | +0.025% | +0.052% |
| Package: all four (levies paid by VAT) | +0.054% | +0.030% |  | -0.148% | +0.048% | +0.075% |
<!-- /generated:cbp-model-choices -->

**What drives the ranges** (all drivers are in `models/levy-reform/review/drivers_cbp.csv`):
- **Network on time:** when a late grid would catch up is the biggest driver. Catching up in 2032 rather than 2035 takes the ten-year GDP gain to +0.005% and consumption's to +0.012%; never catching up raises them to +0.033% and +0.042%. Then the curtailment a year's slip avoids, 6 to 15 TWh a year, moves the GDP gain from 0.010% to 0.027%, and the cost of delay, 0% to 8.2%, from 0.009% to 0.014%. The central 6.8 TWh takes out of 2030 the projects due that year, on NESO's convention that a project counts for the year it is delivered; the bounds have every project commissioning at the end of its year, and all six missing 2030, as for longer slips. Recovered through unit prices rather than fixed charges, the network built sooner would give +0.010% (consumption +0.022%).
- **Storage:** how much curtailed power it delivers. If a fleet of the same cost delivers 4 TWh rather than 8, GDP falls slightly over ten years and the consumption gain shrinks to about a sixth.
- **Levies:** plant closures. At the UK's 2022 outturn the GDP gain rises to 0.028%. Ownership barely matters.
- **Public lending:** the cut in the cost of capital, 0.25pp to 1pp, moves the GDP gain from 0.018% to 0.050%. If the saving is all a transfer from investors rather than a real resource saving, GDP gains more (0.029%) and consumption less (0.006%): a real saving lets networks produce the same with less capital, so there is less new investment but more left for households.
- **All four:** a Bank rule on GDP rather than the gap from potential cuts each GDP result by roughly a third to a half (31% to 52%).

**Household bills over time** (typical dual-fuel bill, £ a year, central funding route; for the network on time, including about £2 a year of fixed charges for 2029-30 to 2033-34):

<!-- generated:cbp-bills -->
| Year | 1 Levies | 2 Public lending | 3 Network on time | 4 Storage |
| --- | --- | --- | --- | --- |
| 2029-30 | -£78 | £0 | -£8 | £0 |
| 2031-32 | -£65 | -£3 | -£8 | -£1 |
| 2033-34 | -£45 | -£5 | -£7 | -£1 |
| 2035-36 | -£29 | -£7 | £0 | -£2 |
| 2037-38 | -£7 | -£10 | £0 | -£2 |
| 2040-41 | -£4 | -£13 | £0 | -£2 |
<!-- /generated:cbp-bills -->

Bills barely depend on the funding route. The full path for every year is in `outputs/cbp/bills_by_year_central.csv`.

**Who pays and who gains** (£bn a year, averaged over five years; positive = gains):

<!-- generated:cbp-who-pays -->
| Intervention (funding) | Public borrowing | Taxpayers (funding measure) | All bill payers | Generators' constraint and curtailment income | Network owners (paid sooner) | Of these two, overseas owners | Storage costs paid abroad | Investors (cheaper finance) | Gas imports for power (saving) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Levies (VAT) | +0.1 | -6.4 | +6.6 | -0.2 |  | -0.2 |  |  | -0.2 |
| 1 (higher-rate income tax) | 0.0 | -6.3 | +6.7 | -0.2 |  | -0.2 |  |  | -0.2 |
| 1 (borrow, then income tax) | -5.2 |  | +6.7 | -0.2 |  | -0.2 |  |  | -0.2 |
| 2 Public lending (VAT) | +0.4 | +0.1 | +0.3 | 0.0 |  | 0.0 |  | -0.1 | 0.0 |
| 3 Network on time | +0.2 | +0.1 | +0.7 | -0.9 | +0.2 | -0.6 |  |  | +0.6 |
| 4 Storage | +0.1 | +0.1 | +0.1 | -0.9 |  | -0.7 | -0.6 |  | +0.7 |
<!-- /generated:cbp-who-pays -->

Overseas owners: 80% of generators and 60% of network owners (see the evidence note). Storage costs paid abroad are a loss to the UK; the overseas owners' column is their own gain or loss. For the network on time, bill payers gain overall: what they pay network owners sooner, through fixed charges, is less than what they save on unit prices.

**What the results show.**

*Change who pays.*
- **Paying the levies from taxation (1) gives the largest bill savings, but taxpayers pay about as much as bill payers gain.** On its own, paid by a lump-sum tax with no distortion, it raises GDP 0.038% over ten years; how it is paid for decides the rest. VAT raises GDP but lowers consumption, most for the richest decile. The basic rate protects the poorest decile but lowers GDP. The higher rate protects the poorest deciles too, at a larger cost: GDP 0.127% lower over ten years. Over ten years each £1 of tax buys about 21p of GDP under VAT, and costs about 30p under the basic rate and £1.13 under the higher rate.
- **Borrowing then raising income tax gives the biggest five-year gain, which reverses over ten years.** Interest and the debt premium build up, then taxes or spending cuts bring debt back down: by 2040-41 GDP is 0.075% lower. Borrowing then cutting spending raises private consumption by shrinking public services, which the model doesn't value.

*Cut what the system costs.*
- **Getting the grid back on time (3) raises GDP 0.011% over ten years,** at no direct cost to the Exchequer, worth about £3.3bn in present value, if a late grid would catch up in April 2035. Most of the gain comes early (+0.015% over five years), while a late grid would still be behind. Catching up in 2032 gives +0.005%; never catching up, +0.033%, which would make it the strongest case for growth once each policy is paid for.
- **Public lending (2) builds slowly.** GDP rises 0.009% over five years, 0.024% over ten and 0.056% by 2040-41, worth about £8.9bn in present value. Bills fall £13 a year by 2040-41. Investors lose returns and taxpayers carry the credit risk. The gain rests on markets looking through the lender's loans; if they counted them as debt, GDP would fall (appraisal, below).
- **Storage (4) and the network on time (3) raise living standards more than output.** Most of the curtailment and constraint payments they cut go to overseas owners, so cutting them keeps income in the UK. With storage consumption rises by more than GDP, in every decile, worth about £9.5bn in present value. With the network on time consumption rises 0.023%, against 0.011% for GDP, worth about £4.1bn, and a little more for the richest decile than the poorest (+0.025% against +0.020% over ten years).
- **They aren't free lunches.** They move income between groups, as the who-pays table shows:
  - Network on time: bill payers pay network owners £0.2bn a year sooner, as fixed charges; generators lose £0.9bn a year of constraint income, four-fifths of it overseas; gas imports fall £0.6bn.
  - Storage: about £0.65bn a year of storage costs goes abroad; generators lose £0.85bn of curtailment payments, £0.7bn of it from overseas owners.

## Step 2, growth: how the way of paying changes the results

Only intervention 1 costs the Exchequer directly: £44.7bn over ten years. Interventions 2 to 4 improve the public finances, so whatever tax steadies debt is cut slightly (by £0.06bn to £0.39bn a year over the first five years), and each raises GDP however it is done. The lump-sum tax on savers is a benchmark, not a policy: it pays as it goes with no distortion, so it isolates each policy's own effect. For 2 to 4 it gives the smallest gain, because handing the money back through a tax that distorts adds to GDP. Borrowing routes are run only where there is a cost to borrow for (`review/financing_matrix.py`).

<!-- generated:cbp-financing-gdp -->
| GDP, 10 yrs | VAT | Basic rate | Higher rate | Borrow, then basic rate | Borrow, then spending cuts | Lump-sum tax (no distortion) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Levies off bills | +0.023% | -0.030% | -0.127% | -0.023% | -0.023% | +0.038% |
| 2 Cheaper finance | +0.024% | +0.019% | +0.019% | n/a | n/a | +0.015% |
| 3 Network on time | +0.011% | +0.012% | +0.014% | n/a | n/a | +0.010% |
| 4 Storage | +0.007% | +0.007% | +0.007% | n/a | n/a | +0.006% |
<!-- /generated:cbp-financing-gdp -->

<!-- generated:cbp-financing-consumption -->
| Consumption, 10 yrs | VAT | Basic rate | Higher rate | Borrow, then basic rate | Borrow, then spending cuts | Lump-sum tax (no distortion) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Levies off bills | -0.046% | -0.022% | -0.087% | +0.005% | +0.101% | +0.040% |
| 2 Cheaper finance | +0.013% | +0.027% | +0.036% | n/a | n/a | +0.021% |
| 3 Network on time | +0.023% | +0.024% | +0.026% | n/a | n/a | +0.021% |
| 4 Storage | +0.052% | +0.054% | +0.056% | n/a | n/a | +0.053% |
<!-- /generated:cbp-financing-consumption -->

**For the levies, the sign is a race between two numbers per £1 of cost.** Paid by a lump-sum tax, the levy reform adds about 35p of GDP over ten years for each £1 it costs. Paying for it costs about 13p under VAT, 61p under the basic rate and £1.49 under the higher rate, so only VAT leaves GDP higher. Income tax lowers GDP here because, in this model, it costs more per £1 than the policy returns, not because it always does.

<!-- generated:cbp-financing-per-pound -->
| How the levies are paid for | GDP 5 yrs | GDP 10 yrs | GDP 2040-41 | GDP per £1 of cost, 10 yrs | Cost of paying this way, per £1 | Consumption 10 yrs |
| --- | --- | --- | --- | --- | --- | --- |
| Lump-sum tax: the policy's own effect | +0.050% | +0.038% | +0.013% | 35p |  | +0.040% |
| VAT | +0.025% | +0.023% | +0.016% | 21p | 13p | -0.046% |
| Basic rate | -0.046% | -0.030% | +0.005% | -26p | 61p | -0.022% |
| Basic rate, half the hours response | +0.008% | +0.011% | +0.015% | 10p | 24p | +0.006% |
| Basic rate, refitted to HMRC's income spread | -0.039% | -0.025% | +0.007% | -21p | 56p | -0.018% |
| Higher rate | -0.165% | -0.127% | -0.033% | -114p | 149p | -0.087% |
| Higher rate, half the hours response | -0.048% | -0.030% | +0.009% | -26p | 61p | -0.017% |
| Higher rate, static yield of 1p | -0.118% | -0.086% | -0.012% | -77p | 112p | -0.056% |
| Borrow, then basic rate | +0.037% | -0.023% | -0.075% | -27p | 61p | +0.005% |
| Borrow, then spending cuts | +0.011% | -0.023% | -0.042% | -24p | 59p | +0.101% |
<!-- /generated:cbp-financing-per-pound -->

Per £1 of the levies' ten-year cost under VAT (£44.7bn), the same for every route. The results table above divides by the tax each route raises instead, so its figures differ a little (basic rate -30p, higher rate -113p).

- **The cost of income tax rests on the hours response.** The central case keeps the model's labour supply elasticities (Frisch 0.39 to 0.66 by decile). With half the response the basic rate costs about 24p per £1 and the levies paid by it raise GDP (+0.011% over ten years); with half the response the higher rate costs about 61p. HMRC's study of Scotland's 2018-19 reform found little response below the higher-rate threshold (evidence note, section 4).
- **Refitting the basic rate** to the spread of income fitted for the higher rate barely moves it (-0.025% over ten years); the basic rate keeps its own parameters.
- **Timing.** Paid by the basic rate, the levies lower GDP over five years (-0.046%) and ten (-0.030%), but raise it slightly by 2040-41 (+0.005%), as the levies and the tax run down. Borrowing first raises GDP over five years (+0.037%), then lowers it over ten (-0.023%) and by 2040-41 (-0.075%).
- **Consumption tells a different story.** VAT raises GDP but lowers consumption, most for the richest decile; the basic rate lowers consumption less and raises the poorest decile's.

## Step 3, the wider economy

Ten-year averages, except CPI inflation, Bank Rate and gas imports (the first five years, a year) and public debt (2033-34). The levies are shown on their own (paid by a lump-sum tax), under VAT and under the basic rate; interventions 2 to 4 with VAT steadying debt. Public debt counts the public lender's loans as matched by assets, as the debt rule does (public sector net financial liabilities); public sector net debt would rise by the loan book. Households by decile are in the results above; resilience to gas price shocks follows.

<!-- generated:cbp-macro -->
| Run | Investment, 10 yrs | Hours worked, 10 yrs | Real wage, 10 yrs | CPI inflation, 5 yrs (pp) | Bank Rate, 5 yrs (pp) | Energy-intensive output, 10 yrs | Exports, 10 yrs | Change in gas imports for power, 5 yrs (a year) | Public debt, 2033-34 (points of GDP) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Levies: own effect | +0.052% | +0.037% | +0.155% | -0.014 | -0.018 | +0.415% | +0.078% | £0.2bn | -0.16 |
| 1 Levies (VAT) | +0.098% | +0.009% | -0.047% | +0.020 | -0.034 | +0.427% | +0.102% | £0.2bn | -0.01 |
| 1 Levies (basic rate) | -0.050% | -0.043% | +0.183% | -0.015 | -0.015 | +0.335% | +0.025% | £0.2bn | -0.10 |
| 2 Cheaper finance | +0.164% | +0.013% | +0.044% | -0.001 | +0.002 | +0.044% | -0.019% | £0.0bn | -0.06 |
| 3 Network on time | +0.048% | 0.000% | +0.036% | -0.003 | 0.000 | +0.069% | -0.029% | -£0.6bn | -0.04 |
| 4 Storage | -0.014% | -0.023% | +0.036% | 0.000 | +0.001 | -0.036% | -0.057% | -£0.7bn | -0.01 |
<!-- /generated:cbp-macro -->

- **Inflation and interest rates barely move.** No run changes CPI inflation by more than 0.02 points a year over five years, or Bank Rate by more than 0.04 points. VAT is the one route that raises inflation (+0.020 points); the levies on their own lower it (-0.014).
- **Cheaper finance raises investment most.** Investment rises 0.16% over ten years with cheaper finance and 0.05% with the network on time, as clean capacity gets cheaper to build. The levies raise it 0.05% on their own and 0.10% under VAT, and lower it under the basic rate (-0.05%). Storage barely moves it.
- **Hours barely move; real wages rise where energy gets cheaper without a new tax on spending.** Real wages rise 0.04% with the network on time and 0.16% with the levies on their own. Under VAT they fall 0.05%. Under the basic rate they rise 0.18%, because people work less (hours -0.04%).
- **Energy-intensive industry gains most from the levies** (+0.4% on their own and under VAT), because the cut falls on unit prices, and 0.07% from the network on time. Storage lowers it slightly (-0.04%), as its cost sits on unit prices.
- **Exports fall a little where demand at home rises.** With storage (-0.06%) and the network on time (-0.03%), less income goes to overseas owners and more is spent at home. Under VAT, which squeezes consumption, exports rise (+0.10%).
- **Gas imports for power fall £0.7bn a year with storage and £0.6bn with the network on time.** Cheaper electricity from the levy reform raises them by £0.2bn, as more is used.
- **Public debt is a little lower in 2033-34 in every run here** (by 0.01 to 0.16 points of GDP), as higher incomes raise other tax receipts. The borrowing routes raise it (results table).

## Resilience to gas price shocks (step 3): a 10% rise in world gas prices

Larger shocks (a 2026-style doubling of world gas or oil prices, and the gas doubling with 2022's market fear) and the same shocks in today's economy are in `models/levy-reform/outputs/price_shocks/` (README, World price shocks). Here: averages over two years; household bill in £ a year. With storage and flexibility, 65% rather than 50% of extra clean output above demand also displaces gas (an author judgement, signed off; used only in these runs):

<!-- generated:cbp-resilience -->
| Case | GDP | Consumption | Household electricity price | Household bill |
| --- | --- | --- | --- | --- |
| Plan: gas sets the price 50% of hours | -0.012% | -0.038% | +0.67% | +£31 |
| With storage and flexibility: 30% of hours | -0.010% | -0.031% | +0.40% | +£28 |
| Plan, price-weighted (68%) | -0.014% | -0.044% | +0.91% | +£34 |
| With storage, price-weighted (48%) | -0.011% | -0.037% | +0.63% | +£31 |
<!-- /generated:cbp-resilience -->

Storage and flexibility take about a fifth off the GDP and consumption losses from a gas price shock, and £3 off the bill increase. The effect on the household electricity price is larger, about 30% to 40%, but households' gas bills don't change.

### Support paid by the Electricity Generator Levy (change who pays)

The Electricity Generator Levy takes 55% of in-scope generators' receipts above a benchmark price (£82.61/MWh from 1 July 2026; evidence note, section 6). In the model it falls on low-carbon output outside CfDs (62% of low-carbon output); 80% of those generators are owned overseas. Stations whose decision to proceed came on or after 22 November 2023 are exempt, so new capacity doesn't pay it. Here its receipts are returned as an equal discount on households' gas and electricity prices while prices are high, paid to suppliers as the Energy Price Guarantee was. The comparisons are the same support paid by borrowing, no support, the levy with no support, and, as a sensitivity, the support with new stations in scope. In every case VAT steadies debt gradually. A 10% rise in world gas prices, averages over two years:

<!-- generated:cbp-egl -->
| Case | GDP | Consumption | Poorest decile's consumption | Household bill | Levy, a year | Of which overseas owners | Bill support, a year | Debt after 5 yrs, points of GDP | Low-carbon capacity after 5 yrs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No support | -0.012% | -0.038% | -0.053% | +£31 |  |  |  | +0.030 | +0.080% |
| Levy recycled as bill support | -0.008% | -0.022% | -0.027% | +£18 | £430m | £344m | £430m | +0.026 | +0.078% |
| Same support, paid by borrowing | -0.008% | -0.025% | -0.030% | +£18 |  |  | £430m | +0.056 | +0.079% |
| Levy, no support | -0.012% | -0.035% | -0.051% | +£31 | £423m | £338m |  | +0.001 | +0.079% |
| Levy as bill support, new stations in scope | -0.008% | -0.021% | -0.027% | +£18 | £430m | £344m | £430m | +0.026 | +0.042% |
| Levy as bill support, half the windfall hedged | -0.010% | -0.030% | -0.040% | +£24 | £213m | £171m | £213m | +0.028 | +0.079% |
<!-- /generated:cbp-egl -->

**Two bounds, after the red team** (`review/egl_bounds_cbp.py`): the levy's last row above has half the windfall hedged, so receipts and support halve. A lasting risk premium on new low-carbon capacity, which the levy might add, permanent from 2029-30:

<!-- generated:cbp-egl-premium -->
| Case | GDP 10 yrs | GDP 2040-41 | Consumption 10 yrs | Low-carbon capacity 10 yrs |
| --- | --- | --- | --- | --- |
| 0.1pp higher return required on new low-carbon capacity | -0.002% | -0.004% | +0.005% | -0.423% |
| 0.25pp higher return required on new low-carbon capacity | -0.006% | -0.011% | +0.013% | -1.058% |
<!-- /generated:cbp-egl-premium -->

- **The levy pays for support mostly from abroad.** It raises about £430m a year in this shock, four-fifths of it from overseas owners. Returned to households, it cuts the bill rise from £31 to £18 and halves the poorest decile's loss of consumption.
- **Against the same support paid by borrowing,** GDP and consumption fare slightly better and debt rises half as much (0.026 against 0.056 points of GDP after five years).
- **With new stations exempt, investment barely moves.** The clean capacity higher prices draw in is almost unchanged (0.078% against 0.080% after five years). If an extended levy brought new stations in, investors would foresee it and that response would halve (0.042%). If it also raised the return they demand on all new clean capacity, the cost would be larger still: no public evidence sets that premium, so it is shown as a bound. A lasting 0.1pp rise costs 0.002% of GDP a year over ten years and 0.4% of low-carbon capacity; 0.25pp, 0.006% and 1.1%. Above about 0.03pp, the premium's ten-year GDP cost exceeds what the support saves in a 10% shock.
- **Hedging.** The levy is charged on realised receipts, which take account of hedging ([HMRC, EGL23400](https://gov.uk/hmrc-internal-manuals/electricity-generator-levy-manual/egl23400)), so a spike reaches it only as far as output is sold at the new prices. With half the two-year windfall hedged, receipts and support halve (£213m a year) and the bill rises £24 rather than £18. The model leaves the hedged half with generators, so this understates the bill rise a little.
- **Limits.** The model is linear, so it treats the starting price as the levy's benchmark and holds the levy only while the wholesale price stays above it (it does in these runs). For a rise from below £82.61/MWh it overstates receipts. Results scale with the size of the rise: a doubling is about seven times as large, far outside the range where a linear model is accurate.

## Appraising each intervention

Each intervention is appraised the same way: what it consists of; whether it is feasible, in practice and politically; its theory of change, step by step, with the part of the model that carries each step; its costs, drawbacks and trade-offs, saying which the results include (and the sensitivity that sizes them) and which they leave out; and what the model finds. The model assumes each intervention is delivered as specified: feasibility and politics are appraised here, not modelled, and delivery risk enters the results only through the sensitivities.

### 1. Pay the RO and FiT levies from taxation instead of electricity bills (change who pays)

**What it consists of.** The Renewables Obligation (RO) and Feed-in Tariff (FiT) costs come off every electricity bill from April 2029, net of existing exemptions for energy-intensive firms, and the Exchequer pays the generators instead. The levies are worth 7.5% of the average 2035 retail price, about £6.7bn a year, and fall as the contracts end (about 2037).

**Is it feasible?**
- *In practice, yes, and there is a precedent.* At the 2025 Budget the government moved 75% of households' RO costs to the Exchequer for 2026-27 to 2028-29, worth about £88 a year on an average household bill ([GOV.UK](https://www.gov.uk/government/news/what-does-the-autumn-budget-mean-for-your-energy-bills)). The Energy Independence Bill puts that on a legal basis ([GOV.UK factsheet](https://www.gov.uk/government/publications/energy-independence-bill-factsheets/moving-the-renewables-obligation-to-the-exchequer)). This would extend it to all of the RO and FiT, on every bill, after 2029.
- *Politically, the test is the Exchequer.* It costs about £7.5bn in 2029-30 and £44.7bn over ten years, against headroom of £15bn against the fiscal mandate in 2029-30 ([Office for Budget Responsibility, October 2026](https://obr.uk/efo/economic-and-fiscal-outlook-october-2026/)). Lower bills are popular; the tax that pays for them is the contested part.

**Theory of change.**
1. The levies come off unit prices (`dlev`), so electricity is cheaper for households and firms, most for those who use most.
2. Firms' costs fall: energy-intensive firms produce more and close fewer plants, and households spend what they save.
3. The Exchequer pays instead, through the funding route: a tax rises, or debt rises and then a tax or spending cuts bring it down. Each route has its own effects on prices, hours and spending.
4. Paid by a lump-sum tax, the benchmark with no distortion, the policy raises GDP. What is left depends on the tax that actually pays for it.

**Costs, drawbacks and trade-offs.**

| Cost or trade-off | In the results? | Size |
|---|---|---|
| A transfer, not a saving: the subsidy is still paid, by taxpayers rather than bill payers | Yes | £44.7bn over ten years |
| The tax that pays for it distorts | Yes, route by route | Per £1 of cost, the policy returns 35p of GDP; paying for it costs 13p under VAT, 61p under the basic rate and £1.49 under the higher rate |
| Who gains and who pays shifts across households | Yes | VAT lowers the richest decile's consumption most; the basic rate protects the poorest decile |
| Fiscal headroom used for bills rather than other priorities | No | Half of the £15bn headroom in 2029-30 |
| A lower electricity price weakens the incentive to save electricity | Yes, through demand | Gas imports for power rise about £0.2bn a year |

**What the model finds.** Bills fall about £78 in 2029-30, £45 in 2033-34 and £4 by 2040-41. GDP over ten years: +0.038% on its own, +0.023% under VAT, -0.030% under the basic rate and -0.127% under the higher rate. It does more for energy-intensive industry than any other intervention (+0.4% over ten years). Funding routes and deciles: tables above.

### Bill support in a gas price spike, paid by the Electricity Generator Levy (change who pays)

**What it consists of.** The Electricity Generator Levy takes 55% of in-scope generators' receipts above a benchmark price (£82.61/MWh from 1 July 2026). In a gas price spike it collects part of the windfall that low-carbon generators outside CfDs earn, and its receipts pay an equal discount on households' gas and electricity bills while prices are high, as the Energy Price Guarantee did. Stations whose decision to proceed came on or after 22 November 2023 are exempt ([GOV.UK](https://www.gov.uk/government/publications/increase-in-the-rate-of-the-electricity-generator-levy/amended-rate-of-the-electricity-generator-levy-2026-to-2027)).

**Is it feasible?**
- *In practice, yes.* The levy exists and is to be extended beyond 2028 (same source). Returning its receipts to bills is a choice about their use, and the Energy Price Guarantee showed how to pay a discount through suppliers.
- *Politically, it is an easy case to make,* recycling a windfall mostly earned by overseas owners to households. The cost is a signal to investors that returns can be taxed when prices spike.

**Theory of change.** A gas spike raises the wholesale price and the receipts of low-carbon generators not on fixed prices (`pw`, `plc`). The levy takes 55% of the rise (`eglrev`). Its receipts become a discount on households' energy prices (`dsup`), paid to suppliers (`epgcost`). Four-fifths of the levy falls on overseas owners (`fown`), so the UK as a whole is better off than if the same support were borrowed.

**Costs, drawbacks and trade-offs.**

| Cost or trade-off | In the results? | Size |
|---|---|---|
| Generators' windfall taken | Yes | £430m a year in a 10% gas price rise, £344m of it from overseas owners |
| Less investment in new clean capacity | Yes. New stations are exempt, as in law; bringing them in is a sensitivity | Clean capacity after five years +0.078% (exempt) against +0.080% with no levy; +0.042% with new stations in scope |
| A lasting rise in the return investors demand on all new clean capacity | As a bound: no public evidence sets it | 0.1pp: GDP -0.002% a year over ten years, low-carbon capacity -0.4%; 0.25pp: -0.006% and -1.1%. Above about 0.03pp it outweighs the support's GDP gain in a 10% shock |
| The levy taxes hedged receipts, not the spot windfall | As a bound | Half the windfall hedged: receipts and support halve (£213m a year), the bill rises £24 rather than £18 |
| The levy's benchmark price | Approximated: a linear model takes the starting price as the benchmark | Overstates receipts for a rise from below £82.61/MWh |
| Support blunts the price signal to use less energy in a spike | Yes | Included |

**What the model finds.** In a 10% rise in world gas prices the typical bill rises £18 rather than £31, and the poorest decile's loss of consumption halves. Against the same support paid by borrowing, debt rises half as much (0.026 against 0.056 points of GDP after five years) and consumption falls a little less. Two bounds cut into this: with half the windfall hedged, the bill rises £24 rather than £18; and a lasting risk premium of more than about 0.03pp on new clean capacity would cost more GDP over ten years than the support saves. Tables under resilience.

### 2. Lend public money to new clean power and transmission at gilts plus 0.5pp (cut what the system costs)

**What it consists of.** A public lender, in practice the National Wealth Fund (NWF), Great British Energy or Great British Grid, lends to new clean power and transmission at the government's borrowing cost plus 0.5pp. It replaces private project debt across Clean Power 2030's £40bn a year of investment to 2040-41. The vehicles exist; the scale does not. The loan book would pass £300bn in cash by 2040-41 (about £240bn in 2025 prices), while the NWF's five-year plan aims to support over £100bn of finance and records £8.4bn deployed ([NWF strategic plan](https://www.nationalwealthfund.org.uk/media/ca1pvtjp/national-wealth-fund-five-year-strategic-plan.pdf)).

**Is it feasible?**
- *In practice, the channels work at smaller scale.* The NWF already lends to the grid (two £600m loans to Scottish Power, [annual report 2025-26](https://assets.publishing.service.gov.uk/media/6aa2ce144e17456e2cdf536c/National_Wealth_Fund_Limited_Annual_Report_and_Accounts_2025-2026.pdf)) and to Sizewell C (a term loan of up to £36.6bn, [annual report 2024-25](https://assets.publishing.service.gov.uk/media/6903b86092779f89baa52046/NWF_ARA_24-25.pdf)). The government announced Great British Grid on 29 September 2026 ([GOV.UK](https://www.gov.uk/government/news/great-british-grid-to-speed-up-connections-and-cut-bills)).
- *Under the fiscal rules, easier than it looks, but not free.* Since October 2024 the debt rule has targeted public sector net financial liabilities, which count loans as assets ([Resolution Foundation](https://www.resolutionfoundation.org/app/uploads/2026/07/Much-ado-about-puffins-1.pdf)), so lending largely nets off there and the rule gives an incentive to lend ([OBR](https://obr.uk/box/balance-sheet-impacts-of-the-2025-spending-review/)). Public sector net debt still rises by the loans, and unless their returns cover the interest on the borrowing, the current budget rule bites (Resolution Foundation, same source).
- *Politically, the scale is the test.* It fits the NWF's mandate (growth and clean energy, a return for the taxpayer, crowding in private capital), but a public loan book over £300bn in cash is far beyond anything to date. Lending below market rates would also change practice: the NWF prices on a commercial basis and offers concessional terms only where a government department covers the concessional element ([NWF](https://www.nationalwealthfund.org.uk/private-sector-finance/our-products-and-terms/)).

**Theory of change.**
1. Public debt at gilts plus 0.5pp replaces private project debt, cutting the cost of capital by about 0.4pp for generation and 0.3pp for transmission.
2. Lower financing costs pass into bills as new assets enter, through CfD strike prices and network allowed returns: part a transfer from investors (`dfin`), part a real saving (`an`).
3. The required return on new clean capacity falls, so more is built (`rlc`).
4. The lender earns its margin less expected losses (`gmarg`). Centrally, markets look through the loans, which are matched by assets; counting them as debt is a sensitivity (`lbook`).
5. Bills fall slowly, and output and investment rise as the saving builds.

**Costs, drawbacks and trade-offs.**

| Cost or trade-off | In the results? | Size |
|---|---|---|
| Taxpayers carry the credit risk | Yes: expected losses in the lender's margin; a write-off as a sensitivity | Writing off 10% of the book in 2035-36 adds about £20bn to borrowing that year and trims the ten-year GDP gain from +0.024% to +0.018% |
| Public sector net debt rises by the loan book; if markets count it as debt, the gilt premium rises on all government borrowing, and half of it reaches firms | As a sensitivity | GDP over ten years -0.178%, against +0.024% centrally, and -0.27% by 2040-41; debt in 2040-41 0.52 points of GDP higher rather than 0.20 lower. Consumption still rises (+0.08%), as more interest is paid to UK savers |
| Investors earn less, half of them abroad | Yes | Included |
| Part of the saving may be a transfer rather than a real saving: if the private spread is fair pay for risk, taxpayers take on the risk investors were paid to bear | Yes, as a sensitivity on the real share | All a transfer: GDP over ten years +0.029%, consumption +0.006%. All real: GDP +0.018%, consumption +0.021% |
| The cut in the cost of capital is uncertain | Yes, as a sensitivity | GDP over ten years +0.018% (0.25pp) to +0.050% (1pp) |
| Crowding out private lenders, choosing projects badly, political direction of lending | No | Not valued |
| Slow: the saving arrives only as new assets enter | Yes | Bills £0 in 2029-30, -£5 in 2033-34, -£13 by 2040-41 |

**The two fiscal risks, run on the model** (`review/finance_risks_cbp.py`; VAT steadies debt; debt and borrowing are changes from the baseline, debt counting the loans as assets):

<!-- generated:cbp-finance-risks -->
| Case | GDP 5 yrs | GDP 10 yrs | GDP 2040-41 | Consumption 10 yrs | Public debt 2033-34 (points of GDP) | Public debt 2040-41 | Public borrowing 2035-36 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Central: markets look through the loans | +0.009% | +0.024% | +0.056% | +0.013% | -0.06 | -0.20 | -£0.8bn |
| Markets count the public lender's loans as debt | -0.115% | -0.178% | -0.269% | +0.077% | +0.09 | +0.52 | £2.1bn |
| 10% of the loan book written off in 2035-36 | +0.009% | +0.018% | +0.029% | -0.010% | -0.06 | +0.13 | £19.5bn |
<!-- /generated:cbp-finance-risks -->

**What the model finds.** GDP +0.009% over five years, +0.024% over ten and +0.056% by 2040-41, about £8.9bn in present value. Investment rises 0.16% over ten years. A write-off trims the gain; the debt premium could reverse it. The case rests on markets treating the loans as matched by assets, as the debt rule does: if they counted a loan book of this size as debt, the higher cost of all government borrowing would outweigh the cheaper finance for clean power, and GDP would be 0.18% lower over ten years.

### 3. Connect new generation and build the transmission network on time (cut what the system costs)

**What it consists of: the value of recovering a year.** Not a new policy so much as getting the existing plan back on time: the transmission reinforcements and grid connections that Clean Power 2030 needs, built without the year's slip that big grid projects are suffering. One of the six projects the 2030 plan relies on, Eastern Green Link 1, is 16 months behind, its owners citing global supply constraints ([Power Technology](https://www.power-technology.com/?p=382178)); the National Audit Office found no significant acceleration of the three projects NESO recommended speeding up, and most of the rest not expected to connect by NESO's optimal dates ([NAO, September 2026](https://www.nao.org.uk/wp-content/uploads/2026/09/Upgrading-the-electricity-transmission-network-summary.pdf)). The model says what recovering that year is worth. The levers that act on it are below; the intervention is that together they work.
- *Buy ahead of consent.* Ofgem has begun allowing transmission owners to buy some materials before planning consent (NAO, same source), against a market where demand for cable and transformers exceeds supply.
- *Secure supply-chain capacity.* National Grid has awarded a £59bn framework for HVDC cables and equipment across confirmed and expected projects ([National Grid](https://www.nationalgrid.com/media-centre/press-releases/national-grid-awards-hvdc-supply-chain-framework-contracts)); public finance for factories (cheaper finance, intervention 2) is the other lever, not modelled here.
- *Build faster.* Ofgem's accelerated programme covers 26 projects worth about £20bn ([Ofgem](https://ofgem.gov.uk/press-release/race-clean-power-surges-ahead-new-electricity-superhighway-greenlit)). The government aims to halve transmission build times from 14 years to 7 ([Transmission Acceleration Action Plan](https://www.gov.uk/government/publications/electricity-networks-transmission-acceleration-action-plan)). Great British Grid, a publicly owned body within Great British Energy, is to help speed delivery ([GOV.UK](https://www.gov.uk/government/news/great-british-grid-to-speed-up-connections-and-cut-bills)).
- *Consent faster.* The Planning and Infrastructure Act 2025 received Royal Assent on 18 December 2025. Among other changes, legal challenges to major infrastructure now go straight to an oral permission hearing ([Charles Russell Speechlys](https://www.charlesrussellspeechlys.com/en/insights/expert-insights/real-estate/2026/what-does-2026-offer-for-the-delivery-of-energy-projects/)).
- *Connect the projects that are ready first.* Connections reform replaced a first-come, first-served queue of over 738 GW, against the 200 to 225 GW of clean generation needed by 2030 ([NESO](https://www.neso.energy/industry-information/connections-reform/about-connections-reform)). On 8 December 2025 NESO published the reformed queue, prioritising 283 GW of generation and storage and 99 GW of transmission-connected demand for connection by 2035 ([Osborne Clarke](https://www.osborneclarke.com/insights/energy-transition-ofgem-completes-gb-grid-connections-overhaul-2035)).
- *Win local consent.* Households within 500 metres of new or upgraded lines get up to £250 a year off their electricity bills for ten years ([GOV.UK](https://www.gov.uk/government/news/households-near-new-pylons-to-save-hundreds-on-energy-bills)), paid for by all electricity consumers through suppliers ([impact assessment](https://assets.publishing.service.gov.uk/media/6819db1cdf188ba858873a67/Annex_6_Planning_and_Infrastructure_Bill_Impact_Assessment_-_Electricity_Bill_Discounts.pdf)).

**Is it feasible?**
- *In practice, possible, but already slipping in places.* National Grid's construction offers ran late, as the network needed redesigning: in October 2026 Ofgem agreed a second extension, giving NESO until 31 October 2026, from 30 September, to issue the first phase of reformed connection offers; the later deadlines, to 31 March 2027, are unchanged ([Ofgem](https://www.ofgem.gov.uk/sites/default/files/2026-10/Ofgem-agreement-for-revision-to-G2TWQ-timetable.pdf)). The reformed queue already holds more battery projects than Clean Power 2030 needs ([Ofgem](https://www.ofgem.gov.uk/blog/strategic-energy-planning-and-connections-reform-2026-putting-plans-action)). Supply chains and skills, the other constraints on speed, are not modelled; the NAO finds demand for materials exceeding supply and international competition for equipment intensifying (same source as above).
- *Politically, backed nationally, contested where the lines go.* The government is committed: Clean Power 2030, the Act and Great British Grid. Opposition centres on new overhead lines. Reform UK says it would legislate to make National Grid bury new cables rather than build pylons ([City AM, February 2025](https://www.cityam.com/?p=2307383)), and the Conservatives made opposition to new pylon lines central to their 2024 campaigns in Carmarthenshire and Powys ([Nation.Cymru](https://nation.cymru/feature/why-windfarms-and-electricity-pylons-have-become-a-major-issue-in-the-senedd-election/)). In Wales, the government is consulting, to 15 January 2027, on making undergrounding the default for new lines of 11 to 132 kV, the lines it controls, and ending large steel lattice pylons for them, a Plaid Cymru manifesto pledge ([Welsh Government, October 2026](https://www.gov.wales/new-underground-first-policy-11-132-kv-electricity-lines-wales-html)). A government or devolved administration that slowed the build, or required costlier routes, would move the system towards the delayed case.

**Theory of change.**
1. A year's delay leaves clean power with no route to demand: wind farms are paid to switch off and gas plants are paid to run in their place. NESO's runs give, for each of the six key projects for 2030, the clean output lost and the constraint costs added if it is not delivered by 2030 ([Clean Power 2030 advice, Annex 2](https://neso.energy/document/346796/download), Tables 1 and 2; the NAO confirms the reading). Two had already slipped from 2030 to 2031; the other four were due between 2028 and 2030. On NESO's convention that a project counts for the year it is delivered, a uniform one-year slip takes out of 2030 the projects due that year: those two and Eastern Green Link 1. The two due in 2029 then arrive in 2030 and Yorkshire GREEN (2028) in 2029, both in time. Run one at a time and added up, about 6.8 TWh of clean output is lost and £4.6bn to £5.1bn of constraint costs added in 2030. On time, 6.8 TWh a year of clean output replaces gas (`fcon`), and the constraint premium on the replacement power, about 30% or £0.20bn a year, comes off bills (`dcon`), until a late grid would have caught up. That is set at April 2035 (`ncatch`), when LCP Delta expects the 95% clean power goal on current plans, at the early end of Cornwall Insight's mid-2030s to mid-2040s ([evidence note](evidence-note.md)).
2. Delay also ties up the capital of projects waiting to connect. On time, the cost of new clean capacity falls by 4.1%, a year's financing at the 8.5% hurdle rate on half of new capacity (`rdel`).
3. On time, bill payers pay for the network sooner: one year's financing of Ofgem's £20bn programme, about £1bn, spread over a five-year build (£0.2bn a year, `dnet`). Since April 2023 the transmission residual has been a fixed charge per site, so 98% is paid through fixed charges (`nfix`), and households pay the domestic band's 38.8% of them (`wnfix`, from NESO's tariffs).
4. Cheaper, cleaner power lowers electricity prices. Energy-intensive firms produce more and close fewer plants, less gas is imported, and clean capacity is cheaper to build, so more is built.
5. Most constraint payments went to overseas owners of generators (80%), so cutting them keeps income in the UK. The fixed charges paid sooner to network owners, many of them overseas, offset that: consumption rises about as much as GDP.

**Costs, drawbacks and trade-offs.**

| Cost or trade-off | In the results? | Size |
|---|---|---|
| Bill payers pay for the network sooner, mostly through fixed charges | Yes | About £2 a year on a typical household's fixed charges for five years: the cost of building a year sooner, one year's financing of the programme, not the cost of the network (Ofgem expects the grid's share of a household bill to rise from £44 to £104 by 2031 either way; NAO, same source); businesses pay the rest |
| A late grid might catch up sooner, or never | Yes, in the range | Catching up in 2032: GDP +0.005% over ten years; never: +0.033% |
| Building faster may cost more than a year's financing (premia for speed, competition for scarce supply chains) | As a sensitivity: the model charges a year's financing | Five times as much, £1bn a year for five years, as if speed added about £4bn to the programme's cost, barely moves GDP (+0.012% over ten years) but cuts the consumption gain from +0.023% to +0.014% |
| Generators lose constraint income, gas plants lose balancing income | Yes | Generators lose about £0.9bn a year, four-fifths of it overseas |
| Bill discounts near new lines | No | A transfer between bill payers: under £3 a year on other households' bills in each of the impact assessment's options |
| Landscape and local impacts; legal challenges | No | Not valued; the main risk to delivery |
| How much clean power a year's slip loses: it depends on when in the year projects commission, NESO's runs are single projects added up and leave out other projects due in 2030, and demand may differ from plan | As a sensitivity | 6.3 TWh (every project commissions at the end of its year) to 14.8 TWh (all six miss 2030, as for longer slips): ten-year GDP gain +0.010% to +0.027% |
| Undergrounding instead of overhead lines, as some parties propose | No | Costlier and slower: one estimate, using the IET's cost ranges, puts Reform UK's plan at £5.8bn to £21.9bn more for the new onshore lines due in the next five years ([Dumitriu, February 2025](https://www.samdumitriu.com/p/reforms-very-expensive-pylon-plan)) |

**Limits.** The 6.8 TWh adds up NESO's single-project runs (no joint run is published) for a uniform one-year slip, on NESO's convention that a project counts for the year it is delivered: 6.3 TWh if every project commissions at the end of its year, 14.8 TWh if all six miss 2030, as for longer slips (a ten-year GDP gain of +0.010% to +0.027%). Other projects due in 2030 are not in NESO's runs, so a real slip may lose more. The gain lasts from 2029-30 until a late grid would have caught up, in April 2035. No source measures how long a slip lasts, so the date is a judgement read from forecasts of when 95% clean power is reached, and it is the biggest driver of the result. Catching up in 2032, LCP Delta's accelerated build, gives a ten-year GDP gain of +0.005% (£1.6bn in present value), with bills slightly higher in 2032-33 and 2033-34 (about £2 a year) as households keep paying for building sooner; never catching up gives +0.033% (£11.2bn). The evidence that slips persist rather than being made up is strong: connection offers at the date wanted fell from 64% to 16% between 2019-20 and 2023-24 (NAO), Ofgem has moved accelerated projects' target dates later, and about 60% of TenneT's Dutch onshore projects run 2.5 years late. On costs the model is cautious: NESO's runs put the extra constraint costs of a one-year slip at £4.6bn to £5.1bn in 2030, against the model's £0.9bn a year of constraint income.

**What the model finds.** Bills fall about £7 to £8 a year to 2033-34, after about £2 a year of fixed charges for building sooner, and £9 in 2034-35; from 2035-36, when a late grid would have caught up, they are unchanged. GDP rises 0.011% over ten years (0.015% over the first five) and 0.005% by 2040-41, about £3.3bn in present value; consumption rises 0.023%, by 0.020% for the poorest decile and 0.025% for the richest. Investment rises 0.05% and real wages 0.04%, gas imports for power fall £0.6bn a year over five years, and exports fall 0.03% as demand at home rises. All of this assumes a late grid would catch up in April 2035 (limits, above).

### 4. Build storage to use clean power that would otherwise be curtailed (cut what the system costs)

**What it consists of.** Building the batteries and long-duration storage that Clean Power 2030 plans, 23 to 27 GW of batteries and 4 to 6 GW of long-duration storage by 2030 ([Clean Power 2030 Action Plan](https://assets.publishing.service.gov.uk/media/677bc80399c93b7286a396d6/clean-power-2030-action-plan-main-report.pdf)), and siting enough of it where curtailment happens to deliver 8 TWh a year of clean power that would otherwise be switched off. Nearly all curtailment is Scottish wind, so that storage must sit behind Scotland's network constraints. Battery capacity reached 7.5 GW in 2025 ([Clean Flexibility Roadmap, July 2026 update](https://www.gov.uk/government/publications/clean-flexibility-roadmap/clean-flexibility-roadmap-july-2026-update-accessible-webpage)). Long-duration storage is backed by Ofgem's cap and floor scheme: a minded-to position on 16 projects (7.6 GW) in June 2026, with final decisions due by autumn 2026 (same source).

**Is it feasible?**
- *In practice, yes for batteries, slower for long-duration storage.* A record 2.3 GW of batteries was energised in 2025 (same source), and the connections queue holds far more battery projects than 2030 needs ([Ofgem](https://www.ofgem.gov.uk/press-release/ofgem-moves-free-grid-capacity-tackling-excess-battery-projects)). The binding question is location, not volume.
- *Politically, little national controversy.* Local objections centre on fire safety ([Energy-Storage.news](https://www.energy-storage.news/planning-barriers-threaten-to-stall-momentum-in-uk-battery-storage-market/)). Developers win four in five planning appeals in England, and fire risk was decisive in only two dismissals ([Solar Power Portal](https://www.solarpowerportal.co.uk/battery-storage/bess-developers-win-81-of-planning-appeals-in-england-as-green-belt-argument-collapses)). The government reports fire incidents at grid-scale battery sites at a rate similar to non-domestic buildings in general (Roadmap update).

**Theory of change.**
1. Storage takes in clean power that would be curtailed and delivers it when gas would run (`fstor`, 8 TWh a year).
2. Less gas is burned and imported, and fewer curtailment payments go to generators, mostly overseas owners.
3. Bill payers pay for storage (`dstor`). Its cost comes from market revenues: GB batteries earned about £70k per MW a year in 2025, £1.75bn for 25 GW. Half is charged to delivering curtailed power (0.98% of retail prices); the other half pays for price arbitrage and system services, assumed worth their cost. 60% of the cost leaves the UK (`fstorf`: imported equipment, overseas owners).
4. Net, bills barely move and GDP gains a little; consumption gains more, as payments abroad fall.
5. With storage and flexibility, gas sets the price less often, so gas price shocks reach bills less (resilience, above).

**Costs, drawbacks and trade-offs.**

| Cost or trade-off | In the results? | Size |
|---|---|---|
| Storage paid for on bills, about £0.9bn a year | Yes, as a sensitivity on the cost | At £100k per MW a year rather than £70k, the ten-year GDP gain is close to nil (+0.0004%), though consumption still rises about 0.04%. GDP gains if storage costs less than about 0.7 times the average retail price per MWh of curtailed power delivered (central 0.47) |
| 60% of the cost goes abroad | Yes, with bounds | 40% to 100%: GDP +0.005% to +0.012%, consumption +0.03% to +0.06% |
| Less curtailed power delivered (location, round-trip losses) | Yes, with bounds | 4 to 12 TWh: GDP -0.004% to +0.019% |
| It claims some of the same curtailed power as the network on time | In the packages | With the network on time avoiding 6.8 TWh, storage's 8 TWh would claim much of what is left: don't add the two at full size (the packages count storage at 4 TWh) |
| Fire safety and local objections | No | A planning risk, mostly overcome on appeal |
| Energy-intensive output | Yes | Falls 0.04%, as storage's cost sits on unit prices |

**What the model finds.** Bills barely move: £0 in 2029-30 and about -£2 by 2040-41. GDP +0.007% over ten years; consumption +0.052%, about £9.5bn in present value. It is best read as insurance, with a cost, rather than as a growth policy, and in the packages, where the network takes much of the curtailed power, its own part is slightly negative for GDP. Its insurance value: in a 10% rise in gas prices, the GDP loss falls from 0.012% to 0.010% and the bill rise from £31 to £28.

## Model features behind these results

The model is described in `models/levy-reform/methodology.md`. The features that matter most for these results:

- **The Bank reacts to the gap from potential,** not to GDP.
- **Energy-intensive firms are recalibrated to 2022** (`calibrate_eii_cbp.py`):
  - Industrial gas use falls 8.2% in the 2022 back-cast, as in the data (27% without the recalibration). The slower fuel switching applies to all three firm groups.
  - **Energy-intensive plants can close.** When energy costs squeeze their margins, plants close gradually (half the adjustment takes about a year and a half) and imports replace their sales. Closures are calibrated so that energy-intensive output falls 11% relative to other industry in the 2022 back-cast: the mean across European economies. The UK fell 27.4%, partly for other reasons, so it is the upper bound. Without closures the model gave 7.4%.
  - Energy-intensive firms' export elasticity stays at 3, so the export-weighted average is Batten and Millard's 1.5.
  - The levy reform's ten-year VAT result is +0.023% of GDP; without the recalibration it would be +0.025%, without closures +0.021%, and with closures at the UK bound +0.028%.
- **Foreign ownership:** 80% of generators and 60% of network owners are overseas. This shifts the gains of interventions 3 and 4 from GDP towards consumption.
- **Network charges as fixed charges:** the network built sooner is paid 98% through fixed charges, the residual's share of transmission demand revenue. Households pay the domestic band's 38.8% of them (NESO's 2026-27 tariffs), the same amount per household; businesses pay the rest from their cash flow.
- **The higher rate:** incidence and exposure by decile from the basic rate's decile simulation (`calibrate_cbp_households.py`), with the spread of income within deciles fitted to HMRC's 2023-24 taxpayers by rate, liabilities by band and top income shares (a Pareto tail on the top decile).
- **The Electricity Generator Levy:** off by default (`segl`, `ssup`); switched on, it takes 55% of the rise in receipts of low-carbon output outside CfDs, investors foresee it, and its receipts pay an equal discount on households' gas and electricity prices.
