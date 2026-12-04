# Cheaper electricity for growth: a UK energy DSGE model of bills, taxes and households

**December 2026.** An energy DSGE (dynamic stochastic general equilibrium) model of the UK built for the Centre for British Progress. It asks which energy-bill policies raise GDP and living standards, who pays for them, and how the answer depends on the way they are funded. The same model runs world gas and oil price shocks and a back-cast of 2022's gas shock. It extends Batten and Millard's (2024) model ([BoE Staff Working Paper 1,064](https://www.bankofengland.co.uk/working-paper/2024/energy-and-climate-policy-in-a-dsge-model-of-the-united-kingdom)) with:
- ten income deciles, each with savers and hand-to-mouth households;
- three firm groups by energy intensity, calibrated to 2022, with energy-intensive plants that close when energy costs squeeze their margins;
- a government budget, with a premium on government borrowing that rises with debt;
- a two-technology electricity sector in a 2035 economy with Clean Power 2030 met, with overseas owners of generators and networks;
- a central bank that reacts to the gap between GDP and potential.

The model is written as Dynare `.mod` files and solved in Python; Python matches Dynare to about 5e-11.

## Read this first

**The question.** What would the policies most often proposed for Britain's electricity market actually do to bills, to growth and to the wider economy? The model answers in three steps: what each intervention does to bills and the energy market; what it does for growth, depending on how it is paid for; and its wider effects on inflation and interest rates, public debt, investment, wages, industry, trade, households and resilience to gas price shocks.

**Taken together** (ten-year averages; bills in £ a year for a typical household; in the packages storage delivers 4 TWh of curtailed power rather than 8, as the network on time removes much of what it would absorb):

<!-- generated:cbp-packages -->
| Package | GDP 10 yrs | GDP 2040-41 | Consumption 10 yrs | Bill 2029-30 | Bill 2040-41 |
| --- | --- | --- | --- | --- | --- |
| Cut what the system costs (2, 3 and 4) | +0.031% | +0.052% | +0.045% | -£2 | -£8 |
| The same, loans counted as debt | -0.171% | -0.273% | +0.109% | -£2 | -£6 |
| All four (levies paid by VAT) | +0.054% | +0.068% | -0.002% | -£80 | -£12 |
| The same, loans counted as debt | -0.148% | -0.257% | +0.063% | -£80 | -£10 |
<!-- /generated:cbp-packages -->

Together, cutting what the system costs raises GDP 0.031% over ten years and 0.052% by 2040-41; the typical bill is £2 lower at first, as storage's costs offset most of the early savings, and £8 lower by 2040-41. Adding the levies, paid by VAT, takes GDP to +0.054% and the first-year bill cut to £80, though consumption barely moves. Both rest on markets looking through the public lender's loans: if they count them as debt, each package lowers GDP over ten years (-0.171% and -0.148%). They also depend on when a late grid would catch up: in 2032, cutting system costs adds +0.025%; never, +0.052%. Storage adds little once the network is on time: with less curtailed power to absorb at the same cost, it slightly lowers GDP and adds about £5 a year to bills in the package.

**1. Bills and the energy market.** The interventions fall into two groups by how they cut bills.

*Change who pays: bills fall because someone else pays.*
- **Taking the RO and FiT levies off bills (1)** cuts a typical dual-fuel bill by about £78 in 2029-30, fading to £4 by 2040-41 as the contracts end. Taxpayers pay instead: £44.7bn over ten years. There is a precedent: 75% of households' RO costs are already Exchequer-funded for 2026-27 to 2028-29.
- **Bill support in a gas spike, paid for by the Electricity Generator Levy,** recycles generators' windfall, four-fifths of it from overseas owners. In a 10% rise in world gas prices the typical bill rises £18 rather than £31.

*Cut what the system costs: bills fall because the system costs less.*
- **The network on time (3): the value of recovering a year.** Big grid projects are running late: one of the six the 2030 plan needs, Eastern Green Link 1, is 16 months behind, and the National Audit Office found no significant acceleration of the projects NESO said to speed up. The model values getting the transmission reinforcements and grid connections back on time, through the levers that act on delivery: buying equipment before consent, faster consenting, the reordered connections queue, supply-chain capacity and bill discounts near new lines. Less clean power is wasted, and constraint payments and the cost of delay fall. Bills fall about £7 to £9 a year until 2034-35, after about £2 a year of fixed charges for building a year sooner (the cost of the timing, not of the network). From 2035 a late grid would have caught up, so the gain ends. New overhead lines are contested locally and by some parties.
- **Cheaper public finance (2):** a public lender (the National Wealth Fund, Great British Energy or Great British Grid) lends to new clean power and the grid at gilts plus 0.5pp. Bills fall £13 a year by 2040-41. It is part real saving and part transfer: investors earn less and taxpayers carry the credit risk. The vehicles exist, but a loan book over £300bn in cash by 2040-41 (about £240bn in 2025 prices) would be far beyond anything to date.
- **Storage (4):** batteries and long-duration storage, sited where clean power is curtailed (mostly behind Scotland's network constraints), deliver it when gas would run. Bills barely move; it is best read as insurance against gas price shocks, with a cost, rather than as a growth policy.

**2. Growth.**
- **Cutting system costs raises GDP whichever tax steadies debt, at no direct cost to the Exchequer.** Cheaper finance gains most: GDP 0.024% higher over ten years and 0.056% by 2040-41, about £8.9bn in present value. It builds slowly, and only if markets look through the public lender's loans: counted as debt, a loan book that size raises the cost of all government borrowing, and GDP falls 0.18% over ten years. Getting the grid back on time raises GDP 0.011% over ten years (£3.3bn), most of it early: +0.015% over the first five years. Its size rests on NESO's estimates of the clean power a year's slip of the key 2030 transmission projects would lose (about 6.8 TWh: +0.010% if every project commissions at the end of its year, +0.027% if all six miss 2030), and on when a late grid would catch up. The central case is April 2035, when LCP Delta expects the 95% clean power goal on current plans and the early end of Cornwall Insight's range. If it caught up in 2032, the gain would be +0.005%; if it never did, +0.033%, the strongest case of all. Storage adds +0.007%.
- **Changing who pays is a bills and distribution policy; its growth effect depends on how it is funded.** On its own, taking the levies off bills raises GDP 0.038% over ten years, about 35p for each £1 it costs. The tax that pays for it takes back about 13p under VAT, 61p under the basic rate and £1.49 under the higher rate. So only VAT leaves GDP higher (+0.023%, at a cost to consumption); the basic rate gives -0.030% and the higher rate -0.127%. Borrowing first raises GDP for five years, then lowers it. At half the model's hours response, which is nearer the UK evidence below the higher rate, the basic-rate route raises GDP too (+0.011%).
- **Bill cuts and growth pull apart.** Taking the levies off bills cuts them most, but its growth effect turns on the tax that pays; the strongest growth case, cheaper finance, cuts them by nothing at first and £13 a year by 2040-41.
- **Living standards gain more than output where the costs removed were paid abroad.** Most generators are overseas-owned, so storage raises consumption 0.052%, far more than GDP (+0.007%). With the network on time consumption also rises more than GDP (+0.023% against +0.011%), as payments to overseas generators fall.

**The headlines rest on model choices.** A Bank rule that reacts to GDP rather than the gap from potential shrinks every result, gains and losses alike, by roughly a third to a half (31% to 52%); the hours response decides the income tax routes; whether markets count the public loans as debt decides cheaper finance and the packages; and how long the grid would stay late decides the network. The model choices table under Results gives each headline under each.

**3. The wider economy.**
- **Inflation and Bank Rate move by hundredths of a point** in every run.
- **Cheaper finance raises investment most:** +0.16% over ten years, against +0.05% with the network on time. Real wages rise about 0.04% with cheaper finance, the network on time or storage.
- **Taking the levies off bills does most for energy-intensive industry** (+0.4% over ten years).
- **Gas imports for power fall** £0.7bn a year with storage and £0.6bn with the network on time. Exports fall slightly as demand at home rises.
- **Public debt** (counting the public lender's loans as assets, as the debt rule does) ends 2033-34 within 0.2 points of GDP of the baseline wherever a tax pays as it goes, and lower in most runs; the borrowing routes raise it by 0.6 to 0.7 points.

How the model works is in [models/levy-reform/methodology.md](models/levy-reform/methodology.md); the evidence behind each intervention's size is in [docs/evidence-note.md](docs/evidence-note.md).

**No intervention is a free lunch.** Each moves income between groups and carries costs: the tax that pays, credit risk, bills paid sooner for the network, storage bought abroad, and local and political costs the model can't value. [docs/interventions.md](docs/interventions.md) appraises each one: what it consists of, whether it is feasible, its theory of change, and its costs and trade-offs, with those the results include sized by sensitivities.

**The effects are small, and they are changes in the level of GDP.** Each intervention moves GDP by hundredths of a per cent; the model has no channel for higher trend growth. Don't add interventions 3 and 4: they claim some of the same curtailed power.

## The interventions

| Group | # | Intervention | What it does |
|---|---|---|---|
| Change who pays | 1 | Pay the Renewables Obligation (RO) and Feed-in Tariff (FiT) levies from taxation instead of electricity bills | The Exchequer pays the legacy renewables subsidies on every bill from 2029 until the contracts end |
| Change who pays | | Bill support in a gas price spike, paid for by the Electricity Generator Levy | The levy's receipts from low-carbon generators' windfall pay an equal discount on households' gas and electricity bills while prices are high |
| Cut what the system costs | 2 | Lend public money to new clean power and transmission at gilts plus 0.5pp | A public lender replaces private project debt, cutting the cost of capital |
| Cut what the system costs | 3 | Connect new generation and build the transmission network on time | Deliver the planned network and connections without a year's slip: less clean power curtailed, less gas burned for balancing, less costly delay; the network paid for sooner, through fixed charges |
| Cut what the system costs | 4 | Build storage to use clean power that would otherwise be curtailed | Storage delivers surplus clean power when gas would run; paid for on bills |

Intervention 1 is shown first on its own (paid by a lump-sum tax, a benchmark with no tax distortion), then funded by VAT, the basic or the higher rate of income tax, or borrowing for five years then income tax or spending cuts. Interventions 2 to 4 have no direct Exchequer cost; the tax that steadies debt only moves a little. Paying the transmission residual network charge from taxation was dropped after review: since April 2023 the residual has been a fixed charge per site, so paying it from taxation is a lump-sum transfer that lowers GDP. What each intervention does, whether it is feasible and who pays are set out in [docs/interventions.md](docs/interventions.md); the evidence behind each size is in [docs/evidence-note.md](docs/evidence-note.md).

## Results

GDP and consumption are % changes from the baseline, averaged over the ten years 2029-30 to 2038-39, and the level of GDP in 2040-41. Present value adds up the GDP gain over 2029-30 to 2040-41 in £bn at 2025-26 prices, discounted at the Green Book's 3.0% (3.5% until HM Treasury's 2026 review). The bill is the change in a typical dual-fuel household bill, £ a year at 2025-26 bill levels, including fixed network charges.

<!-- generated:cbp-results -->
| Intervention (funding) | GDP 10 yrs | Consumption 10 yrs | Decile 1, 10 yrs | GDP in 2040-41 | GDP, present value | Bill 2029-30 | Bill 2040-41 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Levies: own effect (benchmark) | +0.038% | +0.040% | +0.059% | +0.013% | £11.3bn | -£78 | -£4 |
| 1 Levies (VAT) | +0.023% | -0.046% | -0.017% | +0.016% | £7.1bn | -£78 | -£4 |
| 1 Levies (basic-rate income tax) | -0.030% | -0.022% | +0.045% | +0.005% | -£8.0bn | -£79 | -£4 |
| 1 Levies (higher-rate income tax) | -0.127% | -0.087% | +0.087% | -0.033% | -£36.8bn | -£79 | -£4 |
| 1 Levies (borrow, then income tax) | -0.023% | +0.005% | +0.063% | -0.075% | -£9.4bn | -£78 | -£4 |
| 2 Public lending | +0.024% | +0.013% | +0.026% | +0.056% | £8.9bn | £0 | -£13 |
| 2 Public lending, loans counted as debt | -0.178% | +0.077% | +0.013% | -0.269% | -£60.9bn | £0 | -£10 |
| 3 Network on time | +0.011% | +0.023% | +0.020% | +0.005% | £3.3bn | -£8 | £0 |
| 4 Storage | +0.007% | +0.052% | +0.022% | +0.007% | £2.3bn | £0 | -£2 |
<!-- /generated:cbp-results -->

Public lending's two rows differ only in whether markets count the public lender's loans as debt. The debt rule counts them as assets, but gilt markets may still price the extra borrowing behind them; the model can't say which, so both are shown.

**Ranges** (ten-year averages; low and high combine each driver's swing across its bounds):

<!-- generated:cbp-ranges -->
| Intervention | GDP 10 yrs: low, central, high | Consumption 10 yrs: low, central, high | Biggest driver of GDP | Under a Bank rule on GDP (GDP, consumption) |
| --- | --- | --- | --- | --- |
| 1 Levies (VAT) | +0.023%, +0.023%, +0.028% | -0.047%, -0.046%, -0.036% | Plant closures (European mean to UK outturn) | +0.011%, -0.060% |
| 2 Public lending | +0.015%, +0.024%, +0.051% | +0.002%, +0.013%, +0.031% | Cost of capital cut (0.25pp to 1pp) | +0.015%, -0.014% |
| 3 Network on time | +0.005%, +0.011%, +0.038% | +0.007%, +0.023%, +0.063% | Grid catches up (2032 to never) | +0.007%, +0.018% |
| 4 Storage | -0.006%, +0.007%, +0.020% | 0.000%, +0.052%, +0.098% | Curtailed power delivered (4 to 12 TWh) | +0.005%, +0.046% |
<!-- /generated:cbp-ranges -->

**Model choices** (ten-year GDP): each headline under the choices it rests on. Blank where a choice doesn't apply.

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

Five-year results, who pays in £bn a year, the gilt premium at its upper bound, and the full bill paths are in [docs/interventions.md](docs/interventions.md) and `models/levy-reform/outputs/cbp/`.

### Households by income decile: who gains depends on who pays

An example for one intervention: taking the RO and FiT levies off bills (1), paid for in each of the ways the model runs. Each cell is the % change in that income decile's consumption from the baseline, averaged over the ten years 2029-30 to 2038-39; the last two rows give GDP over the same years and in 2040-41.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/levy-deciles-dark.svg">
  <img src="docs/img/levy-deciles-light.svg" alt="Six small bar charts of each income decile's change in consumption when the RO and FiT levies come off bills, one for each way of paying for it. The figures are in the table below.">
</picture>

<!-- generated:cbp-levy-deciles -->
| Decile | Own effect (lump-sum tax) | VAT | Basic rate | Higher rate | Borrow, then basic rate | Borrow, then spending cuts |
| --- | --- | --- | --- | --- | --- | --- |
| 1 (lowest incomes) | +0.059% | -0.017% | +0.045% | +0.087% | +0.063% | +0.110% |
| 2 | +0.044% | -0.021% | +0.014% | +0.042% | +0.036% | +0.099% |
| 3 | +0.047% | -0.040% | +0.002% | +0.024% | +0.023% | +0.098% |
| 4 | +0.039% | -0.038% | -0.021% | -0.001% | +0.005% | +0.102% |
| 5 | +0.035% | -0.043% | -0.034% | -0.026% | -0.007% | +0.099% |
| 6 | +0.033% | -0.047% | -0.037% | -0.037% | -0.011% | +0.098% |
| 7 | +0.033% | -0.051% | -0.048% | -0.078% | -0.024% | +0.100% |
| 8 | +0.035% | -0.059% | -0.048% | -0.101% | -0.026% | +0.096% |
| 9 | +0.032% | -0.055% | -0.053% | -0.160% | -0.027% | +0.093% |
| 10 (highest incomes) | +0.049% | -0.059% | -0.009% | -0.282% | +0.035% | +0.113% |
| All households | +0.040% | -0.046% | -0.022% | -0.087% | +0.005% | +0.101% |
| **GDP, 10 yrs** | +0.038% | +0.023% | -0.030% | -0.127% | -0.023% | -0.023% |
| **GDP in 2040-41** | +0.013% | +0.016% | +0.005% | -0.033% | -0.075% | -0.042% |
<!-- /generated:cbp-levy-deciles -->

- **On its own** (a lump-sum tax pays, with no distortion), the reform raises every decile's consumption, by 0.03% to 0.06%, and GDP by 0.038%.
- **VAT** lowers every decile's consumption, the top half's most (0.04% to 0.06%), yet GDP still rises (+0.023%): of the taxes, it does least harm to hours worked.
- **The basic rate** leaves deciles 1 to 3 better off and deciles 4 to 10 worse off, and lowers GDP (-0.030%).
- **The higher rate** falls on the top: decile 10's consumption is 0.28% lower and decile 9's 0.16%. Deciles 1 to 3 gain (decile 1 pays none of it) and decile 4 barely moves. It lowers GDP most (-0.127%), as higher-rate taxpayers cut their hours.
- **Borrowing for five years, then the basic rate,** leaves deciles 1 to 4 and 10 better off over ten years. GDP rises for five years, then falls as interest and the tax build up: -0.023% over ten years and -0.075% by 2040-41.
- **Borrowing, then spending cuts,** raises every decile's consumption by about 0.1%, while GDP falls (-0.023% over ten years, -0.042% by 2040-41). The cuts are to public services: they count in GDP, but the model doesn't value them for households (see Caveats).

`write_cbp_tables.py` and `write_cbp_charts.py` build the table and the chart from `models/levy-reform/outputs/cbp/years_central.csv`, where every run and decile is given by fiscal year (`cq_1` to `cq_10`), and GDP from `summary_central.csv`.

**World price shocks.** The same model runs world gas and oil price shocks (`models/levy-reform/price_shocks.py`; results in `models/levy-reform/outputs/price_shocks/`). A 2026-style doubling of world gas prices for a year cuts consumption by about £7.0bn a year over two years in the 2035 economy of the interventions, against £9.6bn in today's (2025) economy, because gas sets the electricity price less often and less of it is imported. With 2022-style market fear pushing up the forward prices that set the price cap, the costs are £10.1bn and £13.4bn. A doubling of world oil prices costs more: £12.4bn a year in 2035 and £23.1bn today. A 10% rise in world gas prices costs about 0.012% of GDP over two years in 2035 and adds about £31 to a typical bill; with storage and flexibility cutting how often gas sets the price, about 0.010% and £28. A doubling is far outside the range where a linear model is accurate, so these figures are indicative. The 2022 back-cast (`backcast_2022.py`; `outputs/backcast_2022/scorecard.csv`) matches households' bills and CPI gas by construction, sets 2022's fall in industrial gas use and energy-intensive output, and reports the rest against the outturns.

## Caveats

- **Levels, not growth rates.**
- **Delivery is assumed.** Each intervention is modelled as delivered as specified. Feasibility and politics (planning, supply chains, local opposition, fiscal room) are appraised in [docs/interventions.md](docs/interventions.md), not modelled; delivery risk enters only through the sensitivities.
- **The curtailment avoided by building the network on time** adds up NESO's single-project runs (no joint run is published) for a uniform one-year slip, on NESO's convention that a project counts for the year it is delivered: the projects due in 2030 miss it. If every project commissioned at the end of its year it would be 6.3 TWh, and if all six missed 2030, as for longer slips, 14.8 TWh: a ten-year GDP gain of +0.010% to +0.027%. Other projects due in 2030 are not in NESO's runs, so a real slip may lose more. It also assumes a late grid would stay a year behind the need until April 2035. No source measures how long a slip lasts, so the date is read from forecasts of when 95% clean power is reached. Catching up in 2032 gives a ten-year GDP gain of +0.005%; never catching up, +0.033% (in the ranges and the model choices table). On costs the model is cautious: NESO's runs put the extra constraint costs of a one-year slip at £4.6bn to £5.1bn in 2030.
- **Interventions 3 and 4 partly claim the same curtailed power,** so don't add their results together.
- **The higher-rate route** rests on a simulation of each decile's taxpayers fitted to HMRC's 2023-24 statistics, not microdata. Its GDP cost turns on how much higher-rate taxpayers cut their hours, set at the top of the evidence: at half that response it costs about as much GDP as the basic rate.
- **The Electricity Generator Levy route** treats the starting price as the levy's benchmark (it overstates receipts for a rise from below £82.61/MWh) and taxes the spot windfall, where the levy is charged on hedged receipts: with half the windfall hedged, the bill rises £24 rather than £18. A lasting rise in the return investors demand on clean capacity is shown as a bound: above about 0.03pp, it costs more GDP over ten years than the support gains in a 10% shock.
- **Energy-intensive output** is calibrated, through plant closures, to fall 11% relative to other output in the 2022 back-cast: the European mean. The UK fell 27.4%, partly for other reasons. Closures are symmetric in a linear model, so gains from cutting industrial energy costs are closures avoided, not plants reopening.
- **Storage's results turn on its cost,** set from 2025 battery revenues with half allocated to arbitrage and system services, and on where it sits: nearly all curtailment is Scottish wind.
- **Cheaper finance rests on markets looking through the public lender's loans,** as the debt rule does. If they counted a loan book of over £300bn in cash as debt, its GDP gain would turn into a loss.
- **The gilt premium is linear.** It cannot show a sudden repricing like September 2022's.
- **Borrowing then cutting spending** raises private consumption by shrinking public services. The model doesn't value those services.
- **Pounds are approximate.** They scale model units by forecast nominal GDP.

## How to run

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and the pinned packages from `uv.lock`.

```bash
uv sync                                   # once: create .venv with the locked dependencies
uv run python cli.py run                  # calibration, the interventions and the price shocks (about 30 minutes)
uv run python cli.py run --with-optional  # ... and the sensitivity runs for the ranges (about 40 minutes more)
uv run python cli.py validate             # locked baselines, sense checks, Python against every saved Dynare run
uv run pytest                             # the tests
uv run python cli.py status               # headline and anything stale
```

The intervention steps on their own, in order (after the calibration steps):

```bash
uv run python -I models/levy-reform/calibrate_eii_cbp.py        # energy-intensive firms recalibrated to 2022 (writes eii_2022.mod)
uv run python -I models/levy-reform/calibrate_cbp_households.py  # higher-rate incidence, fixed network charges by decile
uv run python -I models/levy-reform/build_flex_block.py         # the flexible-price economy for potential output
uv run python -I models/levy-reform/run_cbp.py                  # the four interventions: writes outputs/cbp/
uv run python -I models/levy-reform/backcast_2022.py            # the 2022 back-cast against the outturns
uv run python -I models/levy-reform/price_shocks.py             # world gas and oil price shocks, 2035 and 2025
uv run python -I models/levy-reform/review/sensitivity_cbp.py   # each driver at its bounds
uv run python -I models/levy-reform/review/ranges_cbp.py        # ranges and drivers from those runs
uv run python -I models/levy-reform/review/higher_rate_probe.py # the higher-rate route's calibrations and drivers
uv run python -I models/levy-reform/review/financing_matrix.py  # every intervention under every funding route
uv run python -I models/levy-reform/review/finance_risks_cbp.py # cheaper finance: loan book counted as debt, a write-off
uv run python -I models/levy-reform/write_cbp_tables.py         # the tables in this README and docs/
uv run python -I models/levy-reform/write_cbp_charts.py         # the levy reform's decile chart (docs/img/)
```

To refresh the data: `uv run python cli.py fetch` (downloads into `data/raw/` and stops with an error if any file differs from the vintage used), then `uv run python cli.py build`, then `run` and `validate`. Without uv: `python -m venv .venv`, activate it, `pip install -r requirements.txt` and `pip install -e .`, then drop `uv run` from the commands.

### Checking against Dynare

`models/levy-reform/uk_energy_dsge.mod` is the single statement of the model: Python reads it directly. In Octave with Dynare, `cd` to `models/levy-reform` and type `run_dynare` (about a minute). It runs the model with each interest rate rule and both perfect-foresight paths and writes the results to `validation/dynare/`, which `cli.py validate` and `pytest` compare with Python (`validation/check_dynare.py`). Python matches Dynare 6.0 to about 5e-11 (`validation/dynare/README.md`). On Linux, `apt-get install octave dynare` is enough.

## Layout

```
cli.py                        run order, validation and status; start with `python cli.py status`
src/climate_dsge/             the solver: .mod reader, QZ solver, impulse responses, perfect foresight, steady state
models/calibration/           rebuilds the base calibration's data-based parameters from public data · methodology.md
models/levy-reform/           the model, its calibration and its runs · methodology.md
  uk_energy_dsge.mod                the model, and its generated includes (*.mod)
  base_2025.mod                     the 2025 base calibration the calibrators start from (no model)
  economy-2025/                     the 2025 economy (electricity mix and households) for the 2022 back-cast
  cbp_sizes.csv                     the interventions' sizes, with sources and sign-off status
  calibrate_*.py                    the calibration steps
  run_cbp.py, funding.py, finance.py   the interventions, the funding routes and cheaper finance's paths
  price_shocks.py, backcast_2022.py    world gas and oil price shocks; the 2022 back-cast against the outturns
  run_dynare.m                      the model in Dynare
  outputs/cbp/                      the interventions' results; outputs/price_shocks/ and outputs/backcast_2022/ the
                                    price shocks and the back-cast; the rest of outputs/ the calibration outputs
  review/                           sensitivities, funding routes, packages, model choices and ranges
  write_cbp_tables.py, write_cbp_charts.py   the results tables in this README and docs/, and the decile chart
docs/                         interventions.md (the appraisal and full results), evidence-note.md (the evidence for each size);
                              img/ the README's chart, in light and dark versions
data/raw/<source>/            downloads (not committed) and manifest.md: URL, date, licence, SHA-256
data/processed/calibration/   the extracted inputs (small CSVs)
validation/                   Dynare reference runs (dynare/) and locked outputs (_baselines/)
tests/                        pytest
```

## Tests and checks

`uv run pytest` runs the tests; those that need inputs not yet present (the raw downloads, a Dynare run) skip. They cover the .mod reader and solver (closed-form and indeterminate cases), a unique stable solution with each interest rate rule, Python against every saved Dynare run, the calibration reproducing the base calibration's parameters, the model's features (the flexible-price block, plant closures, fixed network charges, the higher-rate calibration, the Electricity Generator Levy), the 2022 back-cast, and every results table in the documents matching the outputs. `uv run ruff format --check . && uv run ruff check .` lints.

## Quality assurance

Before release the code was checked against the methodology, every external figure against its source (two independent checks each), and every hand-typed figure in the documents against the outputs; a red team attacked the headline claims, and the methodology notes were reviewed. The changes these checks led to are in the model. Python matches Dynare to about 5e-11 (`validation/dynare/`).

## Credits

The model extends Sandra Batten and Stephen Millard's (2024) model: "Energy and climate policy in a DSGE model of the United Kingdom", [Bank of England Staff Working Paper No. 1,064](https://www.bankofengland.co.uk/working-paper/2024/energy-and-climate-policy-in-a-dsge-model-of-the-united-kingdom). It keeps their model's core and 27 of its parameter values; their original code is not included. The extensions, calibration and Python solver are by David Whitaker. Data sources and licences are listed in each `data/raw/<source>/manifest.md`.

## Licence

The code is released under the MIT licence: see [LICENSE](LICENSE). Data keep their own licences, set out in each `data/raw/<source>/manifest.md` (mostly the Open Government Licence v3.0).
