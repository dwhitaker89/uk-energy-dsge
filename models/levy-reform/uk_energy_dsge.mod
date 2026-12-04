// uk_energy_dsge.mod: a UK energy DSGE model of bills, taxes and households
//
// An extension of the model in Sandra Batten and Stephen Millard (2024), 'Energy and climate policy in a DSGE
// model of the United Kingdom', Bank of England Staff Working Paper No. 1,064. Their original code is not
// included. models/levy-reform/methodology.md describes every block, its calibration and its sources.
//
// BLOCKS
//   Households: ten income deciles (-Dnq=5 gives quintiles), each with savers (Euler equation, a share of
//     firms' cash flow) and hand-to-mouth members (spend their income each quarter), with their own energy
//     budget shares, VAT exposure, marginal tax rates and labour supply; heat pumps and electric vehicles
//     chosen as boilers and cars are replaced, in response to expected running costs.
//   Firms: three groups by energy intensity (1 energy-intensive manufacturing, 2 other electricity-intensive
//     firms, 3 the rest), each with its own costs, price, Phillips curve, exports and electricity price.
//     Domestic demand is shared between the groups by relative price; labour and capital move between them
//     at a cost. Firms adjust their fuel mix gradually (lamg); energy-intensive plants close when energy
//     costs squeeze their margins (npl_g, kplant_g; imports take their home sales: msub); gas-fired heating
//     plant is replaced by electric plant as it wears out.
//   Electricity: gas-fired and clean generators; gas sets the wholesale price a share omegag of the time;
//     a share cfdt of generation on fixed-price CfDs; the 2030s mix with Clean Power 2030 met
//     (mix_2030s.mod); only a share dg of extra clean output displaces gas, the rest is curtailed or
//     exported; a merit-order effect (mo). Clean capacity responds to its return, produces ttb quarters
//     after it is committed (build_lag.mod), is paid for curtailed output on bills (cbill; generators bear
//     it with cgen = 1) and gets cheaper with UK experience (learning by doing; supply.mod).
//   Retail prices: each user (households and each firm group) pays its own electricity price, with its
//     share of the RO and FiT levies (exempt supply pays none). Households' prices are capped as by
//     Ofgem: the wholesale part is priced from forward prices for the delivery period with Ofgem's lag
//     (retail.mod: clw0 to clw4; fwd); gas prices move by the wholesale share of the bill (wgh, wgb,
//     weh). Price-level wedges (nlgh to nleb_3, nlpg, nlpe), forward premia (premg, preme), shifts in
//     non-wholesale costs (nwg, nwe) and the Energy Price Guarantee (epgg, epge) are zero except in the
//     2022 back-cast and large-shock runs.
//   Government: a budget with debt and cash debt interest; receipts from labour taxes, VAT, fuel duty,
//     the electricity levies and the carbon tax. A premium tp on government borrowing rises with debt to
//     GDP (psib bp a year per point) and reaches the stock as it reprices (tpe); a share fgilt of the extra
//     interest goes abroad and a share omegak of the premium reaches firms' cost of capital. lbk = 1 also
//     counts the public lender's loan book (lbook).
//   Monetary policy: Batten and Millard's rule, looking through VAT changes. With -Dgaprule=1 (the central set-up)
//     it reacts to the gap between GDP and potential, the same economy with flexible prices (flex_vars.mod
//     and flex_block.mod, written by build_flex_block.py); with -Dgaprule=0 it reacts to GDP.
//   The rest of the world: net imports of gas and oil at world prices; uncovered interest parity; foreign
//     owners of generators (fown) and network owners (fownn) (-Downers=0 sets both to zero).
//
// FUNDING SWITCHES (set one route; the closure rule decides how debt is held)
//   sinc = 1: basic rate of income tax      shr = 1: higher rate of income tax
//   svat = 1: VAT standard rate              sgov = 1: government consumption
//   sls  = 1: lump-sum tax on savers (a benchmark with no distortion)
//   sgas = 1: levy on gas bills; sct = 1: council tax (in the file, not used as routes)
//   segl = 1: the Electricity Generator Levy on rising prices (tauegl of low-carbon receipts outside CfDs;
//     new stations exempt unless eglnew = 1); with ssup = 1 its receipts pay a discount on households'
//     energy prices (dsup); eps_sup is the same support paid some other way.
//   onh = 1 / onb = 1 take the RO and FiT levies off households' / businesses' bills; oncm = 1 also takes
//   the CfD and capacity market levies off every bill (path dlev2).
//   The instrument raises xfin = fstat*(static cost of the measure) + phif*bg(-1): fstat = 1 pays as it
//   goes (other fiscal effects go to debt and are corrected gradually); fstat = 0 borrows, and phif sets
//   how fast debt is brought back (phif = 0 while debt builds up).
//
// INTERVENTIONS (exogenous paths; sizes in cbp_sizes.csv and docs/evidence-note.md)
//   dlev: the RO and FiT levies paid from taxation.
//   dfin, an, gmarg, floss, rlc: public lending to clean power and transmission (the transfer part of the
//     saving, a share fownf abroad; the real part as productivity of networks and supply; the lender's
//     margin; write-offs; the cut in the return new capacity must earn).
//   fcon, dcon, rdel, dnet: the network on time (clean output no longer constrained off; the rest of the
//     constraint costs off bills; a lower cost of delay on new clean capacity; the network built sooner,
//     recovered through fixed charges, nfix, with households paying wnfix of them).
//   fstor, dstor: storage (clean output delivered instead of curtailed; its cost on bills, a share fstorf
//     leaving the UK).
//   Kept but not used: network charges paid from taxation (dgrid, ongh, ongb, gridsub); fixed network
//     costs shared over more demand (sfix); connecting data centres and factories sooner (wcon).
//
// TO RUN (Octave): keep this file and its generated includes (build_lag.mod, supply.mod, retail.mod,
// switching.mod, mix_2030s.mod, energy_2035.mod, decile_params.mod, quintile_params.mod, sector_params.mod,
// eii_2022.mod, cbp_household_params.mod, levy_path_shocks.mod, finance_path_shocks.mod, flex_vars.mod,
// flex_block.mod) in one folder with no spaces in its path, cd there, then type run_dynare, or:
//   dynare uk_energy_dsge -Dgaprule=1
// -Dgaprule=0 for the rule on GDP; -Dnq=5 for quintiles; -Deii=0 without the 2022 recalibration of
// energy-intensive firms; -Downers=0 without foreign owners.

@#ifndef nq
@#define nq = 10
@#endif
// pf = 1 (dynare uk_energy_dsge -Dpf=1) runs the levy reform as a perfect-foresight path with
// the default funding (income tax pays as it goes); pf = 2 runs the central cheaper-finance
// path with the same funding; pf = 0 gives impulse responses (run_dynare.m).
@#ifndef pf
@#define pf = 0
@#endif
// Quarters from an investment decision in clean capacity to its output (build_lag.mod, from
// calibrate_supply.py: 12); -Dttb=0 for none.
@#include "build_lag.mod"

var
c      // Aggregate consumption (sum over quintiles)
cen    // Energy Consumption
cn     // Non-Energy Consumption
cp     // Petrol Consumption
cg     // Gas Consumption
ce     // Electricity Consumption
rg     // Bank Rate
w      // Real wage
rk     // Return on Capital
Qk     // Tobin's Q
pc     // Relative price of aggregate consumption (consumer prices, VAT included)
pp     // Relative price of petrol
pg     // Relative price of gas
pe     // Relative price of electricity
pm     // Relative price of imports
mu     // Real marginal cost in terms of CPI
pdot   // Quarterly rate of non-energy price inflation
pcdot  // Quarterly rate of CPI inflation
pcdot4 // Annual rate of CPI inflation
pmdot  // Quarterly rate of import price inflation
I      // Investment
k      // Aggregate capital stock
kne    // Capital in the non-energy sector
ke     // Capital in the electricity sector
h      // Aggregate employment
hne    // Employment in the non-energy sector
he     // Employment in the electricity sector
q      // Output of non-energy goods
b      // Bundle of non-energy inputs in non-energy production
en     // Energy input in non-energy production
Mne    // Imported intermediates
Mg     // Net imports of gas
Mo     // Net imports of oil
X      // Exports of non-energy
Ip     // Petrol input in non-energy production
Igq    // Gas input in non-energy production
Ige    // Gas input in electricity production
Ie     // Electricity input in non-energy production
qe     // Electricity output
Prod   // Labour productivity
tauc   // Carbon tax
s      // Real exchange rate
bf     // Net foreign asset holdings
ye     // GDP - expenditure measure
yo     // GDP - output measure
Xo     // Net oil exports
Xg     // Net gas exports
rr     // Real interest rate
pdot4  // Annual rate of non-energy price inflation
rmc    // Real marginal cost in terms of non-energy price
pgw    // World price of gas
ppw    // World price of oil/petrol
tb     // Trade balance, share of steady-state GDP
qlc    // low-carbon generation
qg     // gas-fired generation
klc    // low-carbon generating capacity (capital)
kn     // capital in networks and supply
mcg    // cost of the marginal gas plant (fuel and carbon)
pw     // wholesale electricity price
plc    // price received by low-carbon generators
pgen   // generation cost to suppliers (wholesale and CfDs)
pnet   // cost of networks and supply
pet    // retail electricity price if bills followed costs at once
rente  // low-carbon generators' excess returns, share of steady-state GDP
// Clean power supply
spill  // curtailed clean output: the part of extra clean output above demand that displaces nothing (share of electricity output)
dcur   // curtailment payments by bill payers, share of the retail price
plce   // revenue low-carbon generators get per unit of capacity (plc less any curtailment they bear)
@#for j in 1:ttb
plcf_@{j}  // plce expected j quarters ahead
@#endfor
expr   // UK experience of clean capacity installs (% of the planned build's)
lcost  // fall in the cost of new clean capacity from learning
lfleet // fall in the clean fleet's average cost, as vintages built with learning produce
anl    // productivity of networks and supply equal to the learning saving on bills
// Households, by income group (deciles by default)
@#for j in 1:nq
cS_@{j} cH_@{j} hS_@{j} hH_@{j} aS_@{j}
cq_@{j} pcq_@{j} cnq_@{j} cenq_@{j} cpq_@{j} cgq_@{j} ceq_@{j} pcdotq_@{j} ydq_@{j} hq_@{j}
@#endfor
// Government (levels are in model units, like bf)
bg     // government debt
ieff   // effective interest rate on the debt stock
def    // primary deficit
ltrev  // receipts from taxes on labour income
vatrev // VAT receipts
fdrev  // fuel duty receipts
levrev // electricity levy receipts (RO and FiT)
glrev  // gas levy receipts
ctrev  // carbon tax receipts
indtax // all indirect taxes
xfin   // funding instrument, in receipts a quarter
xinc   // change in the basic rate of income tax (0.01 = 1p)
vat    // change in the standard rate of VAT (0.01 = 1 percentage point)
glev   // gas levy, as a share of the gas price
gov    // government consumption (percentage deviation)
kinc   // households' capital income (firms' cash flow plus interest on the debt)
cf     // firms' cash flow to their domestic owners
cval   // household spending at consumer prices
ptr    // price index for uprating transfers and the levies (CPI with a lag)
vatcpi // direct effect of VAT changes on the CPI (the Bank looks through it)
// New funding routes, electrification and the costing
xct    // council tax raised (level, model units)
xcomp  // compensation paid out of the gas levy (level)
hpx    // expected running-cost advantage of a heat pump over a gas boiler (log points)
hps    // heat pump share of household gas heating (deviation from baseline)
evx    // expected running-cost advantage of an EV from the electricity price (log points)
evs    // EV share of household road fuel use (deviation from baseline)
intc   // debt interest, cash terms (level)
psnb   // public sector net borrowing, cash terms (level): primary deficit plus intc
tp     // premium on new government borrowing (quarterly rate), rising with debt to GDP
tpe    // the premium on the debt stock (quarterly rate): new borrowing's premium as the debt reprices
// Three groups of firms (1 energy-intensive manufacturing, 2 other electricity-intensive, 3 the rest)
@#for g in 1:3
q_@{g} b_@{g} en_@{g} mu_@{g} pdot_@{g} p_@{g} hne_@{g} kne_@{g} Mne_@{g} Ip_@{g} Igq_@{g} Ie_@{g}
X_@{g} w_@{g} rk_@{g} pet_@{g} pe_@{g} indx_@{g} ind_@{g} I_@{g}
@#endfor
pgh    // households' retail gas price (capped: wholesale part lagged; Ofgem's lag weights; Ofgem's cap before support)
pgb    // businesses' retail gas price
pgenh  // generation cost in households' capped electricity price (lagged; Ofgem's lag weights; forward prices)
pgc    // wholesale gas cost in households' capped gas price (forward prices, in price levels)
fg1 fg2 fg3 fg4  // expected wholesale gas price 1 to 4 quarters ahead
fe1 fe2 fe3 fe4  // expected generation cost 1 to 4 quarters ahead
premg preme      // forward premia on the cap's gas and generation costs
pghp pehp        // households' gas and electricity prices as paid (the cap less the EPG)
epgcost          // the EPG's cost to government (level a quarter, model units)
peth   // households' retail electricity price if bills followed costs at once
peh    // households' retail electricity price
dabs   // domestic demand for non-energy goods (consumption, investment and government)
qliab  // electricity sales liable to the levies (weights: liable MWh)
xhr    // change in the higher rate of income tax (0.01 = 1p)
gridsub // Exchequer payments of users' network charges (level a quarter, model units)
@#for g in 1:3
npl_@{g}  // the group's active plants (share of its markets it serves); only group 1's move (kplant_1)
@#endfor
msub   // imports replacing the domestic sales of plants that close (level a quarter, model units)
xnfix  // households' fixed network charges for the network built sooner (level a quarter, model units)
eglrev // Electricity Generator Levy receipts from a price rise (level a quarter, model units; segl = 1)
plcn   // the price low-carbon generators keep after the Electricity Generator Levy
dsup   // bill support, a discount on households' gas and electricity prices (log points; ssup = 1: the levy's receipts)
;
@#ifndef gaprule
@#define gaprule = 0
@#endif
@#if gaprule
// The flexible-price economy that defines potential output (generated: do not edit by hand)
@#include "flex_vars.mod"
@#endif

varexo nlgh nlgb nleh nleb_1 nleb_2 nleb_3  // price-level wedges (zero unless a large-shock runner sets them)
nlpg nlpe   // price-level wedges on the cap's averages of forward prices
eps_premg eps_preme  // forward premium shocks
nwg nwe     // shifts in the cap's non-wholesale costs (log points; set by the back-cast)
epgg epge   // Energy Price Guarantee discounts on households' gas and electricity prices (log points)
eps_tauc
eps_pgw  // World gas price shock
eps_ppw  // World oil price shock
dlev     // change in the electricity levies, share of the retail price (negative = removed)
dlev2    // CfD and capacity market levies taken off bills, share of the retail price (with oncm = 1)
dfin     // cheaper finance, transfer part of the bill saving, share of the retail price (negative = cheaper)
an       // cheaper finance, real part: productivity of networks and supply (log points)
gmarg    // public lender's margin less expected losses (level a quarter, model units; income)
floss    // write-off of public loans beyond expected losses, a transfer to the projects' investors (level a quarter)
rlc      // cut in the required return on new low-carbon capacity from cheaper finance (log points of the rental rate)
lbook    // the public lender's loan book (level, model units; counts towards the premium only with lbk = 1)
rdel     // faster connections, cut in the cost of delay on new clean capacity (log points of the rental rate)
fcon     // faster connections, clean output no longer constrained off (share of electricity output)
dcon     // faster connections, constraint costs off bills beyond curtailment payments (share of the retail price)
dnet     // faster connections, the network built sooner, paid for on bills (share of the retail price)
wcon     // connecting new data centres and factories sooner: cost of delay on their investment (log points of their cost of capital; negative = lower)
dgrid    // network charges paid from taxation (share of the user's retail price; negative = off bills)
fstor    // storage, clean output delivered instead of curtailed (share of electricity output)
dstor    // storage paid for on bills (share of the retail price)
eps_sup  // bill support paid some other way (log points of households' energy prices; the borrowing comparison)
;

parameters beta delta chibf eta chi sigmac sigmah sigmaen sigmap
           sigman sigmaq phik psie psip psig psinp psing alphaq
           alphakq alphab alphaku alphahu thetarg thetapdot thetay
           iotapm xipm psix etax varomegapc varomegagc varomegapq
           varomegagq varomegage rhotauc rkbar cbar Govbar qbar
           Ipbar Igqbar Iebar Mnebar knebar qebar Igebar kebar kbar Ibar
           Mgbar Mobar Obar Gbar Xbar ybar hnebar hebar
           mg_share mo_share rhopgw rhoppw mcbar
           sgen mgen cfdt cr omegag zetag phie epsr lambdae fown
           thetakn klcbar knbar
           // Data primitives by income group (decile_params.mod or quintile_params.mod)
@#for j in 1:nq
           lam_@{j} sE_@{j} sL_@{j} sK_@{j} sTR_@{j} sIT_@{j} sFD_@{j} taua_@{j} taum_@{j}
           kapm_@{j} vstd_@{j} sigh_@{j} psie_@{j} psip_@{j} psig_@{j}
@#endfor
           trw fdhc fdfc it1y vat1y debty rhom slev
           // Model-unit levels and weights derived below
@#for j in 1:nq
           E_@{j} EH_@{j} ES_@{j} L_@{j} LH_@{j} LS_@{j} TR_@{j} TRH_@{j} TRS_@{j}
           ITH_@{j} ITS_@{j} kapv_@{j} En_@{j} Eel_@{j} Eg_@{j} Ep_@{j} FD_@{j} YD_@{j} lsw_@{j}
           wCn_@{j} wCen_@{j} wCp_@{j} wCg_@{j} wCe_@{j}
@#endfor
           chia vatbar vate wbill trbar it1 fdh fdf bbar lbar gshare vbase gtot Kbar
           vatw ilshare rhotr
           // Funding switches
           sinc svat sgas sgov sls fstat phif
           // New routes, electrification, sums
           sct thetac kh kv dh dv betah betav rh rv lswden qebarx
@#for j in 1:nq
           ctw_@{j} ehj_@{j} evj_@{j} cw_@{j}
@#endfor
           // Firm groups, electricity users and variants
@#for g in 1:3
           she_@{g} shg_@{g} sho_@{g} shl_@{g} shk_@{g} xint_@{g} rho_@{g} lw_@{g} etax_@{g}
           Iebar_@{g} Igqbar_@{g} Ipbar_@{g} Lw_@{g} Kw_@{g} Mw_@{g} Cs_@{g} qbar_@{g} Xbar_@{g} Dbar_@{g}
           alphaq_@{g} alphakq_@{g} alphab_@{g} psinp_@{g} psing_@{g} dsh_@{g} sq_@{g} hw_@{g} kw_@{g}
           mw_@{g} xw_@{g} bw_@{g} enw_@{g} ei_@{g} vx_@{g} rhon_@{g} slev_@{g}
@#endfor
           rho_h lw_h vx_h rhon_h slev_h rhosum wlh wlb wqh Lne Kne xsum Dbar
           sigs phir phil ki ri di betai onh onb oncm
           // Higher-rate income tax and employer National Insurance routes
           shr ihr1y ihr1 fstorf ongh ongb sfix
           nfix   // share of the network built sooner recovered through fixed charges
           wnfix  // households' share of those fixed charges (the domestic band's share of the demand residual)
           segl tauegl ssup ebillh eglnew  // the Electricity Generator Levy as shock-time funding
@#for j in 1:nq
           sHR_@{j} kaph_@{j} HRS_@{j} HRH_@{j} nfw_@{j}
@#endfor
           // Group-specific substitution (energy-intensive recalibration)
@#for g in 1:3
           sigman_@{g} sigs_@{g} wconw_@{g} kplant_@{g}
@#endfor
           fownf  // foreign investors' share of the transfer and of the lender's margin
           fownn  // network owners' foreign share (fown is generators')
           rplant // persistence of plant numbers (quarterly)
           mo     // merit-order effect: % fall in the wholesale price per 1% rise in the low-carbon share
           dg     // share of extra clean output (above demand) that displaces gas; the rest is curtailed or exported
           lrate lloc blearn kdep dlc invg iotaq  // learning by doing (rate, UK share, elasticity, fading), retirement, planned build
           cbill cgen  // shares of curtailed clean output's value paid by bill payers and borne by generators
           wgh wgb clw0 clw1 clw2 clw3 clw4  // wholesale shares of households' and businesses' gas prices; the cap's lag weights
           lamg  // share of last quarter's energy input mix firms keep (gradual fuel switching)
           weh fwd rhoprem  // households' wholesale share of electricity costs; forward pricing switch; premium persistence
           psib omegak fgilt lbk  // debt premium (bp a year per pp of debt to GDP); share reaching firms; overseas share; loan book switch
           ;

// Parameters (the 2025 base calibration, base_2025.mod)

beta = 0.9925;
delta = 0.025;
chibf = 0.001;
eta = 11;
chi = 117;
sigmac = 0.66;
sigmah = 0.43;
sigmaen = 0.4;
sigmap = 0.1;
sigman = 0.5;
sigmaq = 0.15;
phik = 5.74;
psie = 0.0586;
psip = 0.4556;
psig = 0.2133;
psinp = 0.4530;
psing = 0.1289;
alphaq = 0.0324;
alphakq = 0.2075;
alphab = 0.2957;
alphahu = 0.1073;
thetarg = 0.81;
thetapdot = 1.5;
thetay = 0.125;
iotapm = 0.17;
xipm = 0.6;
psix = 0.24;
etax = 1.5;
varomegapc = 1.586;
varomegagc = 4.568;
varomegapq = 2.081;
varomegagq = 4.568;
varomegage = 4.568;
rhotauc = 0.9999;
mg_share = 0.48;
mo_share = 0.54;
rhopgw = 0.9;
rhoppw = 0.9;
sgen = 0.36;
// The 2030s mix (Clean Power 2030 met): mgen, cfdt, omegag, alphaku and dg. 2025 values:
// mgen = 0.3056, cfdt = 0.15, omegag = 0.6, alphaku = 0.8017, dg = 1 (one-for-one).
@#include "mix_2030s.mod"
cr = cfdt/(1-mgen);
// Clean power supply (supply.mod, from calibrate_supply.py): learning rate and UK share, quarterly
// fading of experience, clean capacity retirement a quarter, planned generation investment (share of
// GDP) and who pays for curtailed clean output.
@#include "supply.mod"
blearn = -log(1-lrate)/log(2)*lloc;  // cost elasticity to UK experience
// Retail prices (retail.mod, from calibrate_retail.py): wholesale shares of households' (wgh) and
// businesses' (wgb) gas prices, and the price cap (weights clw0 to clw4 on wholesale costs 0 to 4
// quarters back, from Ofgem's formula).
@#include "retail.mod"
// Firms' energy inputs adjust gradually (switching.mod, from calibrate_switching.py: lamg).
@#include "switching.mod"
// The cap is priced from forward prices (fwd = 1; 0 gives lagged spot prices). A forward
// premium is expected to fade like the gas price itself (assumption: rhoprem = rhopgw).
fwd = 1;
rhoprem = 0.9;
// Each percentage point of debt to GDP raises the government's borrowing rate by psib basis points
// a year (US estimates of 2 to 4bp, the OBR's OLG model about 1bp; data/raw/debt-premium-2026/)
// half of it reaches firms' cost of capital; a third of the extra interest goes to overseas holders
// (DMO: 33.6% of gilts, 2026 Q1); the public lender's loans count only in the loan-book bound.
psib = 3;
omegak = 0.5;
fgilt = 0.336;
lbk = 0;
zetag = 0;
phie = 260;
epsr = 1;
lambdae = 0;
fown = 0;
fownn = 0;         // network owners' foreign share; set with -Downers=1 (the default) below

// Steady-state values (the 2025 base calibration)
rkbar = 1/beta-(1-delta);
mcbar = (eta-1)/eta;
cbar = 1;
Govbar = 0.1711;
// Energy spending at 2035 shares of GDP, NESO Holistic Transition (generated by
// calibrate_households.py from calibrate_demand.py's factors; the 2025 economy's in economy-2025/electricity_2025.mod)
@#include "energy_2035.mod"
qbar = (1-psie+delta*alphaku*psie*(1-psip-psig)/rkbar
        +mg_share*psie*(wgh*psig+(1-alphaku-alphahu)*(1-psip-psig))
        +mo_share*psie*psip)
       /(1-mcbar*(delta*((1-alphaq)*alphakq+alphaku*alphaq*(1-psinp-psing))/rkbar+(1-alphaq)*alphab
                  +mg_share*alphaq*(wgb*psing+(1-alphaku-alphahu)*(1-psinp-psing))
                  +mo_share*alphaq*psinp)
         -Govbar);
Ipbar = mcbar*alphaq*psinp*qbar;
Igqbar = mcbar*alphaq*psing*qbar;
Iebar = mcbar*alphaq*(1-psinp-psing)*qbar;
Mnebar = mcbar*(1-alphaq)*alphab*qbar;
knebar = mcbar*(1-alphaq)*alphakq*qbar/rkbar;
qebar = psie*(1-psip-psig)+Iebar;
Igebar = (1-alphaku-alphahu)*qebar;
kebar = alphaku*qebar/rkbar;
klcbar = sgen*(1-mgen)*qebar/rkbar;
knbar = (1-alphahu-sgen)*qebar/rkbar;
thetakn = (1-alphahu-sgen)/(1-sgen);
kbar = kebar + knebar;
Ibar = delta*kbar;
Mgbar = mg_share*(wgh*psie*psig+wgb*Igqbar+Igebar);  // imports valued at the wholesale part of gas bills
Mobar = mo_share*(psie*psip+Ipbar);
Gbar = psie*psig+Igqbar+Igebar-Mgbar;
Obar = psie*psip+Ipbar-Mobar;
Xbar = Mnebar + Mgbar + Mobar;
ybar = cbar + Ibar + Govbar*qbar;
iotaq = invg*ybar/klcbar;  // planned clean installs a quarter, share of the low-carbon capital stock
hnebar = mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar/(alphahu*qebar)/(1+mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar/(alphahu*qebar));
hebar = 1-hnebar;

// Household groups and the government. Sources and workings:
// models/levy-reform/methodology.md and outputs/household_calibration.csv.
@#if nq == 10
@#include "decile_params.mod"
@#else
@#include "quintile_params.mod"
@#endif

// Electrification (sources in methodology.md). Running-cost ratios at 2025 prices:
// Compensation from the gas levy is shared out with weights cw (default: benefits received)
@#for j in 1:nq
cw_@{j} = sTR_@{j};
@#endfor
rh = 4.1*0.88/2.8;  // heat pump vs gas boiler, per unit of heat: price ratio 4.1 (Nesta), boiler 0.88, heat pump SPF 2.8
rv = 5.6/11.8;      // EV vs petrol car, per mile: 5.6p and 11.8p (AA, March 2025)
dh = 0.07/4;        // share of heating systems replaced a quarter (about 7% a year)
dv = 0.06/4;        // share of cars replaced a quarter (about 6% a year)
betah = 1.125^(-0.25)*(1-dh);  // weight on next quarter's running costs: 12.5% a year discount, asset survival
betav = 1.125^(-0.25)*(1-dv);
kh = 0.34*0.15;     // heat pump share of replacements per log point of running-cost advantage: 0.34 (DESNZ 2024) x 15% baseline share
kv = 0.1*0.5;       // EV share of new cars per log point fall in the electricity price: 0.1 (Bushnell et al. 2022) x 50% baseline

chia = 0.001;     // savers' interest premium per unit of bonds (keeps each quintile's bonds stationary)
vatbar = 0.20;    // VAT standard rate
vate = 0.05;      // VAT on domestic electricity and gas
wbill = mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar + alphahu*qebar;  // wage bill
trbar = trw*wbill;                // cash transfers: ETB ratio to earnings, applied to the wage bill
it1 = it1y*ybar;                  // receipts from +1.0 on the basic rate, a quarter (HMRC 2027-28 yield, held as a share of GDP)
fdh = fdhc*cbar;                  // fuel duty paid by households
fdf = fdfc*cbar;                  // fuel duty paid by firms
bbar = debty*4*ybar;              // government debt (quarterly model)
qebarx = qebar - vate/(1+vate)*psie*(1-psip-psig)*cbar;  // electricity spending excluding VAT on household bills
lbar = slev*qebarx;                // RO and FiT levies (and the payments to generators they fund)
gshare = Govbar*qbar;             // government consumption
Kbar = ybar - wbill - Ibar + (1/beta-1)*bbar;  // households' capital income, approximate (for reporting)

@#for j in 1:nq
E_@{j} = sE_@{j}*cbar;
EH_@{j} = lam_@{j}*E_@{j};
ES_@{j} = E_@{j} - EH_@{j};
L_@{j} = sL_@{j}*wbill;
LH_@{j} = lam_@{j}*L_@{j};
LS_@{j} = L_@{j} - LH_@{j};
TR_@{j} = sTR_@{j}*trbar;
TRH_@{j} = lam_@{j}*TR_@{j};
TRS_@{j} = TR_@{j} - TRH_@{j};
ITH_@{j} = lam_@{j}*sIT_@{j}*it1;
ITS_@{j} = (1-lam_@{j})*sIT_@{j}*it1;
kapv_@{j} = vstd_@{j}/(1+vatbar);
En_@{j} = (1-psie_@{j})*E_@{j};
Eel_@{j} = psie_@{j}*(1-psip_@{j}-psig_@{j})*E_@{j};
Eg_@{j} = psie_@{j}*psig_@{j}*E_@{j};
Ep_@{j} = psie_@{j}*psip_@{j}*E_@{j};
FD_@{j} = sFD_@{j}*fdh;
YD_@{j} = (1-taua_@{j})*L_@{j} + TR_@{j} + sK_@{j}*Kbar;
wCn_@{j} = En_@{j}/(1-psie);
wCen_@{j} = psie_@{j}*E_@{j}/psie;
wCp_@{j} = Ep_@{j}/(psie*psip);
wCg_@{j} = Eg_@{j}/(psie*psig);
wCe_@{j} = Eel_@{j}/(psie*(1-psip-psig));
ehj_@{j} = rh*Eg_@{j}/Eel_@{j};  // electricity added per unit of gas heating switched to heat pumps
evj_@{j} = rv*Ep_@{j}/Eel_@{j};  // electricity added per unit of road fuel switched to EVs
@#endfor
lswden = (1-lam_1)
@#for j in 2:nq
  + (1-lam_@{j})
@#endfor
  ;
@#for j in 1:nq
lsw_@{j} = (1-lam_@{j})/lswden;
@#endfor
vbase = (vstd_1*En_1 + Ep_1
@#for j in 2:nq
  + vstd_@{j}*En_@{j} + Ep_@{j}
@#endfor
  )/(1+vatbar);
gtot = (Eg_1
@#for j in 2:nq
  + Eg_@{j}
@#endfor
  )/(1+vate) + Igqbar;
vatw = sE_1*((1-psie_1)*kapv_1 + psie_1*psip_1/(1+vatbar))
@#for j in 2:nq
  + sE_@{j}*((1-psie_@{j})*kapv_@{j} + psie_@{j}*psip_@{j}/(1+vatbar))
@#endfor
  ;
ilshare = 0.25;   // index-linked share of the debt (assumption, about a quarter of gilts)
rhotr = 0.75;     // transfers and levies are uprated with a lag of about a year

// Groups of firms. Data shares (ONS supply and use tables 2024; electricity prices and
// exemptions by user) are generated in sector_params.mod by calibrate_sectors.py; sources and
// workings in methodology.md. Each group's costs are its shares of the aggregate costs, so the
// groups add up to a single non-energy firm.
@#include "sector_params.mod"
sigs = 0.5;        // substitution between the groups' goods in domestic demand
phil = 5;          // wage premium (log points) for a group whose employment grows 1% faster than the rest in a quarter
phir = 15;         // the same for the return on capital (capital is harder to move)
// Group-specific substitution. Equal to the common values until group 1 (energy-intensive)
// is recalibrated to 2022 (docs/evidence-note.md, section 3).
@#for g in 1:3
sigman_@{g} = sigman;
sigs_@{g} = sigs;
@#endfor
@#for g in 1:3
kplant_@{g} = 0;                  // plants' response to profit per plant (0: no closures; group 1 set by the 2022 recalibration)
@#endfor
rplant = 0.9;                     // plant numbers adjust gradually (half-life about 6.6 quarters; judgement)
wconw_1 = 1;                      // groups whose investment waits for grid connections (data centres, factories); wcon is not run
wconw_2 = 1;
wconw_3 = 0;
// Higher-rate income tax (evidence note, section 4).
// Yields: HMRC, Direct effects of illustrative tax changes (June 2025), 2027-28, held as shares of
// GDP in proportion to the basic-rate yield the model already uses (£8,250m per 1p).
ihr1y = it1y*2150/8250;           // £2,150m per 1p on the higher rate
ihr1 = ihr1y*ybar;
shr = 0;                          // higher-rate income tax pays for the measure
fstorf = 0.6;                     // signed off: share of storage costs on bills that leaves the UK (imported equipment, owners abroad)
ongh = 1;                         // network charges paid from taxation on households' bills (1) or not (0)
ongb = 1;                         // the same for businesses' bills
sfix = 0;                         // share of network costs fixed in total (residual charges); 0 in every run (signed off: not used)
// The higher rate's incidence (sHR_j) and exposure at the margin (kaph_j), from the basic rate's decile
// simulation, and households' fixed network charges by decile (nfw_j, in proportion to households): written by
// calibrate_cbp_households.py.
@#include "cbp_household_params.mod"
// The network built sooner is paid through TNUoS, and since April 2023 the transmission demand residual,
// 98% of demand revenue (NESO, Five-Year View, 2031/32: £11.66bn of £11.85bn), is a fixed charge per site.
// So 98% of dnet is recovered through fixed charges (households: a lump sum by decile; businesses: from their
// cash flow) and 2% through unit prices. nfix = 0 recovers it all through unit prices.
nfix = 0.98;
// Households pay the domestic band's share of the demand residual: each band's share of residual revenue is
// fixed using actual consumption, 38.8% for the domestic band (NESO, 2026/27 tariffs, RIIO-ET3; cbp_sizes.csv).
// Was households' share of electricity sales (wqh, 0.47).
wnfix = 0.388;
// The Electricity Generator Levy (evidence note, section 6) takes tauegl of in-scope generators' receipts
// above a benchmark price: 55% above £82.61/MWh from 1 July 2026 (GOV.UK). In scope here: low-carbon output not
// on CfDs, (1-cr) of it (CfD generators pay back receipts above their strike price instead). The model is linear,
// so the levy is held only on rising price paths from a price at the benchmark: it takes tauegl of the rise in
// those receipts. With ssup = 1 its receipts pay an equal discount on households' gas and electricity prices,
// paid to suppliers as the EPG is (ebillh: households' gas and electricity spending, model units). Stations whose
// decision to proceed came on or after 22 November 2023 are exempt (GOV.UK), so new capacity's revenue does not
// carry the levy (eglnew = 0); eglnew = 1 is a sensitivity, as if an extended levy brought them in.
segl = 0;
tauegl = 0.55;
ssup = 0;
eglnew = 0;
ebillh = Eg_1 + Eel_1
@#for j in 2:nq
  + Eg_@{j} + Eel_@{j}
@#endfor
  ;
@#for j in 1:nq
HRH_@{j} = lam_@{j}*sHR_@{j}*ihr1;
HRS_@{j} = (1-lam_@{j})*sHR_@{j}*ihr1;
@#endfor
etax_1 = 3;        // export price elasticity: energy-intensive manufacturing (commodity-like goods)
etax_2 = 1;        // other electricity-intensive firms (mostly services)
ki = 0.05;         // industrial electrification: electric share of heating plant replacements per log point of running-cost advantage
ri = 2;            // electricity cost per unit of gas cost replaced: price ratio 4.8 (QEP) x gas boiler 0.85 / electric COP 2
di = 0.05/4;       // share of industrial heating plant replaced a quarter (about 20-year life)
betai = 1.125^(-0.25)*(1-di);  // weight on next quarter's running costs (12.5% a year discount, plant survival)
onh = 1;           // variants: RO and FiT levies off households' bills
onb = 1;           //           ... and off businesses' bills
oncm = 0;          //           CfD and capacity market levies off every bill too
fownf = 0;         // foreign share of the cheaper-finance transfer (set by finance.py)
mo = 0.6;          // merit-order effect, half the GB short-run estimate (1.67% per point of wind share)
@#if pf == 2
fownf = 0.5;       // the central cheaper-finance run (the Dynare check in run_dynare.m)
@#endif
Lne = mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar;  // the non-energy wage bill
Kne = mcbar*(1-alphaq)*alphakq*qbar;             // and capital costs
@#for g in 1:3
Iebar_@{g} = she_@{g}*Iebar;
Igqbar_@{g} = shg_@{g}*Igqbar;
Ipbar_@{g} = sho_@{g}*Ipbar;
Lw_@{g} = shl_@{g}*Lne;
Kw_@{g} = shk_@{g}*Kne;
Mw_@{g} = Mnebar*(Lw_@{g} + Kw_@{g})/(Lne + Kne);  // imported intermediates in proportion to labour and capital
Cs_@{g} = Iebar_@{g} + Igqbar_@{g} + Ipbar_@{g} + Lw_@{g} + Kw_@{g} + Mw_@{g};
qbar_@{g} = Cs_@{g}/mcbar;
alphaq_@{g} = (Iebar_@{g} + Igqbar_@{g} + Ipbar_@{g})/Cs_@{g};
psinp_@{g} = Ipbar_@{g}/(Iebar_@{g} + Igqbar_@{g} + Ipbar_@{g});
psing_@{g} = Igqbar_@{g}/(Iebar_@{g} + Igqbar_@{g} + Ipbar_@{g});
alphakq_@{g} = Kw_@{g}/(Lw_@{g} + Kw_@{g} + Mw_@{g});
alphab_@{g} = Mw_@{g}/(Lw_@{g} + Kw_@{g} + Mw_@{g});
@#endfor
xsum = xint_1*qbar_1 + xint_2*qbar_2 + xint_3*qbar_3;
Dbar = qbar - Xbar;
@#for g in 1:3
Xbar_@{g} = Xbar*xint_@{g}*qbar_@{g}/xsum;  // exports in proportion to export intensity
Dbar_@{g} = qbar_@{g} - Xbar_@{g};
dsh_@{g} = Dbar_@{g}/Dbar;
sq_@{g} = qbar_@{g}/qbar;
hw_@{g} = Lw_@{g}/Lne;
kw_@{g} = Kw_@{g}/Kne;
mw_@{g} = Mw_@{g}/Mnebar;
xw_@{g} = Xbar_@{g}/Xbar;
bw_@{g} = (Lw_@{g} + Kw_@{g} + Mw_@{g})/(Lne + Kne + Mnebar);
enw_@{g} = (Iebar_@{g} + Igqbar_@{g} + Ipbar_@{g})/(Iebar + Igqbar + Ipbar);
ei_@{g} = ri*Igqbar_@{g}/Iebar_@{g};  // electricity added per unit of gas heating electrified
vx_@{g} = Iebar_@{g}/qebarx;              // share of electricity sales, excluding VAT
@#endfor
etax_3 = (etax - xw_1*etax_1 - xw_2*etax_2)/xw_3;  // the rest: export-weighted average stays at Batten and Millard's etax (the 2022 recalibration keeps etax_1 at 3, signed off, so the average is unchanged)
vx_h = psie*(1-psip-psig)*cbar/(1+vate)/qebarx;
// Levy shares by user: rho (relative to the average share slev), normalised so that the levy
// taken off bills equals the levy's cost to the Exchequer.
rhosum = vx_h*rho_h + vx_1*rho_1 + vx_2*rho_2 + vx_3*rho_3;
rhon_h = rho_h/rhosum;
slev_h = rhon_h*slev;
@#for g in 1:3
rhon_@{g} = rho_@{g}/rhosum;
slev_@{g} = rhon_@{g}*slev;
@#endfor
wlh = vx_h*rhon_h;                     // households' share of the levies
wlb = vx_1*rhon_1 + vx_2*rhon_2 + vx_3*rhon_3;          // businesses' share
wqh = psie*(1-psip-psig)*cbar/qebar;   // households' share of electricity sales (as in qe)

// Funding route (default: income tax pays for the measure as it goes)
sinc = 1;
svat = 0;
sgas = 0;
sgov = 0;
sls = 0;
fstat = 1;
phif = 0.04;       // was 0.02; the debt premium needs debt brought back faster (stable to psib = 4 in every route)
// Further routes (off by default)
sct = 0;          // council tax pays for the measure
thetac = 0;       // share of gas levy receipts paid back as compensation (with sgas = 1)

// Industrial gas use and energy-intensive output recalibrated to 2022 (calibrate_eii_cbp.py)
// -Deii=0 keeps the uncalibrated values.
@#ifndef eii
@#define eii = 1
@#endif
@#if eii
@#include "eii_2022.mod"
@#endif

// Foreign ownership (signed off 2 December 2026); -Downers=0 sets both to zero.
// Generators: about 82% of UK offshore wind capacity is owned by companies located overseas (Common Wealth,
// from Crown Estate data). Network owners: SP Transmission is Spanish-owned, a quarter of SSEN Transmission is
// Canadian-owned and overseas investors hold 58.8% of UK quoted shares (ONS, 2024), so about 0.6.
@#ifndef owners
@#define owners = 1
@#endif
@#if owners
fown = 0.8;
fownn = 0.6;
@#endif

//  Log-linearized model equations

model (linear);

// Households, by quintile
@#for j in 1:nq
// Savers: Euler equation (own CPI; premium on own bonds), budget, labour supply
cS_@{j} = cS_@{j}(1) - sigmac*(rg - chia*aS_@{j} - pcdotq_@{j}(1));
ES_@{j}*(pcq_@{j} + cS_@{j}) + aS_@{j} - aS_@{j}(-1)/beta = LS_@{j}*(1-taum_@{j})*(w + pc + hS_@{j}) - ITS_@{j}*xinc - HRS_@{j}*xhr + TRS_@{j}*ptr + sK_@{j}*kinc - sls*lsw_@{j}*xfin - (1-lam_@{j})*ctw_@{j}*xct + (1-lam_@{j})*cw_@{j}*xcomp - (1-lam_@{j})*nfw_@{j}*xnfix;  // xnfix
w + pc - pcq_@{j} - kapm_@{j}*xinc/(1-taum_@{j}) - kaph_@{j}*xhr/(1-taum_@{j}) = hS_@{j}/sigh_@{j} + cS_@{j}/sigmac;
// Hand-to-mouth: spend this quarter's income; labour supply
EH_@{j}*(pcq_@{j} + cH_@{j}) = LH_@{j}*(1-taum_@{j})*(w + pc + hH_@{j}) - ITH_@{j}*xinc - HRH_@{j}*xhr + TRH_@{j}*ptr - lam_@{j}*ctw_@{j}*xct + lam_@{j}*cw_@{j}*xcomp - lam_@{j}*nfw_@{j}*xnfix;  // xnfix
w + pc - pcq_@{j} - kapm_@{j}*xinc/(1-taum_@{j}) - kaph_@{j}*xhr/(1-taum_@{j}) = hH_@{j}/sigh_@{j} + cH_@{j}/sigmac;
// Quintile consumption, prices and demands (as a single household's, with the quintile's shares)
cq_@{j} = (1-lam_@{j})*cS_@{j} + lam_@{j}*cH_@{j};
pcq_@{j} = kapv_@{j}*vat + (cnq_@{j} - cq_@{j})/sigmaen;
pp + tauc*varomegapc + vat/(1+vatbar) = pcq_@{j} + (cq_@{j} - cenq_@{j})/sigmaen + (cenq_@{j} - cpq_@{j} - evs)/sigmap;  // EVs replace road fuel
pghp + tauc*varomegagc + glev = pcq_@{j} + (cq_@{j} - cenq_@{j})/sigmaen + (cenq_@{j} - cgq_@{j} - hps)/sigmap;  // heat pumps replace gas (retail price; as paid)
pehp = pcq_@{j} + (cq_@{j} - cenq_@{j})/sigmaen + (cenq_@{j} - ceq_@{j} + ehj_@{j}*hps + evj_@{j}*evs)/sigmap;  // and use electricity (households' price; as paid)
cq_@{j} = psie_@{j}*cenq_@{j} + (1-psie_@{j})*cnq_@{j};
cenq_@{j} = psip_@{j}*cpq_@{j} + psig_@{j}*cgq_@{j} + (1-psip_@{j}-psig_@{j})*ceq_@{j};
pcdotq_@{j} = pdot + pcq_@{j} - pcq_@{j}(-1);
// Reporting: hours and real disposable income (in the quintile's own prices)
hq_@{j} = (LS_@{j}*hS_@{j} + LH_@{j}*hH_@{j})/L_@{j};
ydq_@{j} = (LS_@{j}*(1-taum_@{j})*(w + pc + hS_@{j}) + LH_@{j}*(1-taum_@{j})*(w + pc + hH_@{j}) - (ITS_@{j}+ITH_@{j})*xinc - (HRS_@{j}+HRH_@{j})*xhr + TR_@{j}*ptr + sK_@{j}*kinc + (1/beta-1)*aS_@{j}(-1) - sls*lsw_@{j}*xfin - ctw_@{j}*xct + cw_@{j}*xcomp - nfw_@{j}*xnfix)/YD_@{j} - pcq_@{j};
@#endfor

// Aggregates (replace a single household's equations)
c = sE_1*cq_1
@#for j in 2:nq
  + sE_@{j}*cq_@{j}
@#endfor
  ;
pc = sE_1*pcq_1
@#for j in 2:nq
  + sE_@{j}*pcq_@{j}
@#endfor
  ;
cn = wCn_1*cnq_1
@#for j in 2:nq
  + wCn_@{j}*cnq_@{j}
@#endfor
  ;
cen = wCen_1*cenq_1
@#for j in 2:nq
  + wCen_@{j}*cenq_@{j}
@#endfor
  ;
cp = wCp_1*cpq_1
@#for j in 2:nq
  + wCp_@{j}*cpq_@{j}
@#endfor
  ;
cg = wCg_1*cgq_1
@#for j in 2:nq
  + wCg_@{j}*cgq_@{j}
@#endfor
  ;
ce = wCe_1*ceq_1
@#for j in 2:nq
  + wCe_@{j}*ceq_@{j}
@#endfor
  ;
h = (LS_1*hS_1 + LH_1*hH_1
@#for j in 2:nq
  + LS_@{j}*hS_@{j} + LH_@{j}*hH_@{j}
@#endfor
  )/wbill;
bf = aS_1
@#for j in 2:nq
  + aS_@{j}
@#endfor
  - bg;

// Investment and capital utilisation

k = (1-delta)*k(-1) + delta*I;
Qk = pdot(1)-rg-omegak*tp+beta*(rkbar*rk(1)+(1-delta)*Qk(1));  // part of the debt premium reaches firms
Qk = phik*(I-I(-1))-beta*phik*(I(1)-I);

// Real UIP

s = s(1) + rg + chibf*bf;

// Non energy producing firms (three groups, each with its own costs)
@#for g in 1:3
// Production functions
q_@{g} = (1-alphaq_@{g})*b_@{g}+alphaq_@{g}*en_@{g};
b_@{g} = alphakq_@{g}*kne_@{g}+alphab_@{g}*Mne_@{g}+(1-alphakq_@{g}-alphab_@{g})*hne_@{g};
en_@{g} = psinp_@{g}*Ip_@{g}+psing_@{g}*Igq_@{g}+(1-psinp_@{g}-psing_@{g})*Ie_@{g};
// Factor demands: the group's own wage, return on capital and electricity price
hne_@{g} = mu_@{g}-w_@{g}+q_@{g}/sigmaq+(sigmaq-1)*b_@{g}/sigmaq;
kne_@{g} = mu_@{g}+pc-rk_@{g}-wconw_@{g}*wcon+q_@{g}/sigmaq+(sigmaq-1)*b_@{g}/sigmaq;
Mne_@{g} = mu_@{g}+pc-pm+q_@{g}/sigmaq+(sigmaq-1)*b_@{g}/sigmaq;
Ip_@{g} = lamg*Ip_@{g}(-1) + (1-lamg)*sigman_@{g}*(mu_@{g}+pc-pp-tauc*varomegapq+q_@{g}/sigmaq+(1/sigman_@{g}-1/sigmaq)*en_@{g});  // gradual
Igq_@{g} = lamg*(Igq_@{g}(-1) + ind_@{g}(-1)) + (1-lamg)*sigman_@{g}*(mu_@{g}+pc-pgb-tauc*varomegagq-glev+q_@{g}/sigmaq+(1/sigman_@{g}-1/sigmaq)*en_@{g}) - ind_@{g};  // retail price; gradual (electrification apart)
Ie_@{g} = lamg*(Ie_@{g}(-1) - ei_@{g}*ind_@{g}(-1)) + (1-lamg)*sigman_@{g}*(mu_@{g}+pc-pe_@{g}+q_@{g}/sigmaq+(1/sigman_@{g}-1/sigmaq)*en_@{g}) + ei_@{g}*ind_@{g};  // gradual (electrification apart)
// Phillips curve: marginal cost against the group's own price p (relative to the domestic price index)
pdot_@{g} = beta*pdot_@{g}(1)+(eta-1)*(mu_@{g}+pc-p_@{g})/chi;
// Reallocation costs: a group whose employment or capital grows faster than the rest's pays a premium
w_@{g} = w + phil*(hne_@{g} - hne_@{g}(-1) - hne + hne(-1));
rk_@{g} = rk + phir*(kne_@{g} - kne_@{g}(-1) - kne + kne(-1));
// Demand: domestic demand shared by relative price, and exports priced against foreign goods
q_@{g} = (Dbar_@{g}*(dabs - sigs_@{g}*p_@{g} + npl_@{g}) + Xbar_@{g}*X_@{g})/qbar_@{g};  // fewer plants, a smaller share of home demand (imports take the rest: msub)
X_@{g} = psix*X_@{g}(-1)-(1-psix)*(etax_@{g}*(s + p_@{g}) - npl_@{g});  // and of export markets
// Plants close (open) when energy costs squeeze their margins: the energy cost share times the
// rise in the group's energy prices (oil, gas, electricity, with carbon costs and levies) over its own price
npl_@{g} = rplant*npl_@{g}(-1) - kplant_@{g}*alphaq_@{g}*(psinp_@{g}*(pp + tauc*varomegapq) + psing_@{g}*(pgb + tauc*varomegagq + glev)
           + (1-psinp_@{g}-psing_@{g})*pe_@{g} - p_@{g});
// Industrial electrification: gas-fired heating plant is replaced by electric plant as it wears out
// (share di a quarter), in response to expected running costs (as households' heat pumps)
indx_@{g} = (1-betai)*(pgb + tauc*varomegagq + glev - pe_@{g}) + betai*indx_@{g}(+1);
ind_@{g} = (1-di)*ind_@{g}(-1) + di*ki*indx_@{g};
// Investment by group (reporting): what the change in the group's capital implies
I_@{g} = (kne_@{g}(+1) - (1-delta)*kne_@{g})/delta;
@#endfor

// Relative prices: the domestic non-energy price index (weights dsh) is the numeraire, so the
// last group's relative price follows from the others'
pdot = dsh_1*pdot_1 + dsh_2*pdot_2 + dsh_3*pdot_3;
@#for g in 1:2
p_@{g} = p_@{g}(-1) + pdot_@{g} - pdot;
@#endfor
p_3 = -(dsh_1*p_1 + dsh_2*p_2)/dsh_3;

// Aggregates of the groups (single-firm variables)
q = sq_1*q_1 + sq_2*q_2 + sq_3*q_3;
msub = -(Dbar_1*npl_1 + Dbar_2*npl_2 + Dbar_3*npl_3);  // home demand met by imports when plants close
b = bw_1*b_1 + bw_2*b_2 + bw_3*b_3;
en = enw_1*en_1 + enw_2*en_2 + enw_3*en_3;
mu = sq_1*mu_1 + sq_2*mu_2 + sq_3*mu_3;
hne = hw_1*hne_1 + hw_2*hne_2 + hw_3*hne_3;
kne = kw_1*kne_1 + kw_2*kne_2 + kw_3*kne_3;
Mne = mw_1*Mne_1 + mw_2*Mne_2 + mw_3*Mne_3;
Ip = sho_1*Ip_1 + sho_2*Ip_2 + sho_3*Ip_3;
Igq = shg_1*Igq_1 + shg_2*Igq_2 + shg_3*Igq_3;
Ie = she_1*Ie_1 + she_2*Ie_2 + she_3*Ie_3;
X = xw_1*X_1 + xw_2*X_2 + xw_3*X_3;

// Electricity sector

qe = (1-mgen)*qlc + mgen/dg*qg + (fstor + fcon)/dg;  // stored and unconstrained clean output displaces gas one for one; a share dg of extra clean output above demand displaces gas (dg = 1)
@#if ttb > 0
qlc = klc(-@{ttb});  // capacity decided @{ttb} quarters ago produces now (time to build)
@#else
qlc = klc;
@#endif
Ige = qg;
plce = plc - eglnew*segl*tauegl*(1-cr)*pw - cgen*spill/(1-mgen);  // new stations exempt from the levy unless eglnew = 1; revenue per unit of capacity, less the curtailment generators bear
@#if ttb > 0
plcf_1 = plce(+1);
@#for j in 2:ttb
plcf_@{j} = plcf_@{j-1}(+1);
@#endfor
rk - rlc - rdel - lcost + phie*(klc - klc(-1)) - beta*phie*(klc(+1) - klc) = plcf_@{ttb} - klc/epsr;  // rlc; learning, revenue once built
@#else
rk - rlc - rdel - lcost + phie*(klc - klc(-1)) - beta*phie*(klc(+1) - klc) = plce - klc/epsr;  // rlc; learning
@#endif
spill = (1-dg)*((1-mgen)*qlc - qe) - fstor - fcon;  // less curtailed; curtailed clean output (negative: demand absorbs output curtailed before)
dcur = cbill*sgen*spill;             // bill payers pay generators for it, at the generation price
expr = (1-kdep)*expr(-1) + kdep*(klc - (1-dlc)*klc(-1))/iotaq;  // experience from extra installs, fading
lcost = blearn*expr;                 // learning cuts the cost of new clean capacity
@#if ttb > 0
lfleet = (1-iotaq)*lfleet(-1) + iotaq*lcost(-@{ttb});  // cheaper vintages join the fleet as they produce
@#else
lfleet = (1-iotaq)*lfleet(-1) + iotaq*lcost;
@#endif
anl = sgen*(1-mgen)*lfleet/(1-sgen-slev);  // the fleet's saving on bills, as network and supply productivity (as an)
qe = an + anl + thetakn*kn + (1-thetakn)*he;  // an, real resource saving from cheaper finance; anl, learning
w = pnet - pc + qe - he;
rk = pnet + qe - kn;
ke = (klcbar*klc + knbar*kn)/kebar;
mcg = pg + tauc*varomegage + zetag*qg;
pw = omegag*mcg + (1-omegag)*pc - mo*(qlc - qe + fstor/(1-mgen));  // storage delivers clean output when gas would set the price; gas sets the price less often when low-carbon output meets more of demand
plc = cr*pc + (1-cr)*pw;
plcn = plc - segl*tauegl*(1-cr)*pw;  // what low-carbon generators keep after the Electricity Generator Levy
eglrev = segl*tauegl*sgen*(1-mgen)*(1-cr)*qebar*pw;  // the levy's receipts (rising price paths only)
dsup = ssup*eglrev*(1+vate)/ebillh + eps_sup;  // the receipts returned as an equal discount on households' energy prices
pgen = cfdt*pc + (1-cfdt)*pw;
// The levies are a share slev of the bill, fixed in real terms in total (so their price
// per MWh falls as sales rise); dlev moves them off bills (negative) or back on.
// Each user pays its own retail price. The part that is not levies follows costs; the levies
// are the share slev_u of the user's price, spread over liable sales only (exempt supply pays none).
// Households' prices are capped: the wholesale part reflects past costs (weights clw0 to clw4)
// levies, network charges, dfin and dcur pass through on time. Gas prices move by the wholesale share.
// The cap's wholesale costs are the forward prices observed k quarters before delivery (the
// expected price plus a premium), weighted as in Ofgem's formula; fwd = 0 gives lagged spot prices.
pgenh = clw0*pgen + fwd*(clw1*fe1(-1) + clw2*fe2(-2) + clw3*fe3(-3) + clw4*fe4(-4))
        + (1-fwd)*(clw1*pgen(-1) + clw2*pgen(-2) + clw3*pgen(-3) + clw4*pgen(-4)) + preme + nlpe;  // forward prices
pgc = clw0*pg + fwd*(clw1*fg1(-1) + clw2*fg2(-2) + clw3*fg3(-3) + clw4*fg4(-4))
      + (1-fwd)*(clw1*pg(-1) + clw2*pg(-2) + clw3*pg(-3) + clw4*pg(-4)) + premg + nlpg;
fg1 = pg(+1);
fg2 = fg1(+1);
fg3 = fg2(+1);
fg4 = fg3(+1);
fe1 = pgen(+1);
fe2 = fe1(+1);
fe3 = fe2(+1);
fe4 = fe3(+1);
premg = rhoprem*premg(-1) + eps_premg;
preme = rhoprem*preme(-1) + eps_preme;
pgh = wgh*pgc + (1-wgh)*nwg + nlgh;  // lag weights; price-level wedge; forward prices, non-wholesale costs
pgb = wgb*pg + nlgb;  // price-level wedge
// Households' own wholesale share of electricity costs (weh); non-wholesale costs can shift (nwe)
peth = weh*pgenh + (1-slev_h-weh)*((1-sfix)*pnet - sfix*qe) + ongh*dgrid + slev_h*(ptr - qliab) + rhon_h*(onh*dlev + oncm*dlev2) + (1-slev_h)/(1-slev)*(dfin + dcur + dcon + (1-nfix)*dnet + dstor) + (1-weh)*nwe + nleh;  // nfix; dfin; dcur; nleh; weh, nwe
peh = lambdae*peh(-1) + (1-lambdae)*peth;
pghp = pgh - epgg - dsup;  // the EPG; dsup
pehp = peh - epge - dsup;
@#for g in 1:3
pet_@{g} = (1-slev_@{g})*(sgen*pgen + (1-sgen-slev)*((1-sfix)*pnet - sfix*qe))/(1-slev) + ongb*dgrid + slev_@{g}*(ptr - qliab) + rhon_@{g}*(onb*dlev + oncm*dlev2) + (1-slev_@{g})/(1-slev)*(dfin + dcur + dcon + (1-nfix)*dnet + dstor) + nleb_@{g};  // nfix; dfin; dcur; nleb
pe_@{g} = lambdae*pe_@{g}(-1) + (1-lambdae)*pet_@{g};
@#endfor
qliab = lw_h*ce + lw_1*Ie_1 + lw_2*Ie_2 + lw_3*Ie_3;
pet = wqh*peth + (1-wqh)*(she_1*pet_1 + she_2*pet_2 + she_3*pet_3);  // average over users (sales weights)
pe = wqh*peh + (1-wqh)*(she_1*pe_1 + she_2*pe_2 + she_3*pe_3);
rente = sgen*(1-mgen)*qebar*(plcn - rk)/ybar;  // after the levy

// Rest of the world

pp = - s + ppw;
pg = - s + pgw;
pmdot = iotapm*pmdot(-1)/(1+beta*iotapm)+beta*pmdot(1)/(1+beta*iotapm)
        +(1-xipm)*(1-beta*xipm)*(-s-pm)/(xipm*(1+beta*iotapm));
// Exports by group are in the firm block

// Taylor rule

@#if gaprule
rg = thetarg*rg(-1) + (1-thetarg)*(thetapdot*(pcdot - vatcpi + vatcpi(-1))+thetay*(ye - ye_f));  // the gap from potential
@#include "flex_block.mod"
@#else
rg = thetarg*rg(-1) + (1-thetarg)*(thetapdot*(pcdot - vatcpi + vatcpi(-1))+thetay*ye);  // looks through VAT
@#endif

//  Market clearing

h = hnebar*hne + hebar*he;
kne = kbar*k(-1)/knebar - kebar*ke/knebar;
Mg = (wgh*psie*psig*cg+wgb*Igqbar*Igq+Igebar*Ige);  // volumes valued at the wholesale part of gas bills
Mo = (psie*psip*cp+Ipbar*Ip);
qe = psie*(1-psig-psip)*ce/qebar+Iebar*Ie/qebar;
Dbar*dabs = (1-psie)*cn+Ibar*I+gshare*gov;  // shared between the groups in the firm block (government consumption can move)
ye = c/ybar + Ibar*I/ybar + Xbar*X/ybar + gshare*gov/ybar - Mnebar*Mne/ybar - Mg/ybar - Mo/ybar - msub/ybar;  // msub
yo = qbar*q/ybar + qebar*qe/ybar - Igqbar*Igq/ybar - Ipbar*Ip/ybar - Iebar*Ie/ybar - Igebar*Ige/ybar -Mnebar*Mne/ybar;

// Government
levrev = lbar*ptr + qebarx*((onh*wlh + onb*wlb)*dlev + oncm*dlev2);  // levies are charged before VAT; variants
ltrev = taum_1*(LS_1*(w + pc + hS_1) + LH_1*(w + pc + hH_1))
@#for j in 2:nq
      + taum_@{j}*(LS_@{j}*(w + pc + hS_@{j}) + LH_@{j}*(w + pc + hH_@{j}))
@#endfor
      + it1*xinc + ihr1*xhr;  // higher rate
vatrev = vbase*vat
@#for j in 1:nq
       + vatbar*vstd_@{j}*En_@{j}/(1+vatbar)*cnq_@{j}
       + vate/(1+vate)*(Eel_@{j}*(pehp + ceq_@{j}) + Eg_@{j}*(pghp + tauc*varomegagc + glev + cgq_@{j}))  // VAT on the price paid
       + vatbar/(1+vatbar)*Ep_@{j}*(pp + tauc*varomegapc + cpq_@{j})
@#endfor
       ;
fdrev = FD_1*cpq_1
@#for j in 2:nq
  + FD_@{j}*cpq_@{j}
@#endfor
  + fdf*Ip;
glrev = gtot*glev;
ctrev = tauc*(varomegapc*psie*psip*cbar + varomegagc*psie*psig*cbar + varomegapq*Ipbar + varomegagq*Igqbar + varomegage*Igebar);
indtax = vatrev + fdrev + levrev + glrev + ctrev;
def = gshare*gov + trbar*ptr + lbar*ptr + xcomp - ltrev - indtax - sls*xfin - xct - gmarg + floss + epgcost + gridsub - eglrev;  // eglrev; gridsub; compensation, council tax; lender; EPG
// The EPG: government pays suppliers the discount on households' spending before VAT
epgcost = (Eg_1*(epgg + dsup) + Eel_1*(epge + dsup)
@#for j in 2:nq
  + Eg_@{j}*(epgg + dsup) + Eel_@{j}*(epge + dsup)
@#endfor
  )/(1+vate);  // dsup
bg = bg(-1)/beta + (1-ilshare)*bbar*(ieff(-1) - pdot)/beta + bbar*tpe(-1)/beta + def;  // the premium on the stock
ieff = rhom*ieff(-1) + (1-rhom)*rg;
tp = 0.0025*psib*(bg + lbk*lbook)/(4*ybar);  // bp a year per pp of debt to annual GDP, as a quarterly rate
tpe = rhom*tpe(-1) + (1-rhom)*tp;           // reaches the stock as the debt reprices
intc = (1/beta-1)*bg(-1) + (1-ilshare)*bbar*ieff(-1)/beta + ilshare*bbar*pcdot/beta + bbar*tpe(-1)/beta;  // cash debt interest; premium
psnb = def + intc;
xfin = fstat*(-qebarx*((onh*wlh + onb*wlb)*dlev + oncm*dlev2) + gridsub) + phif*bg(-1);  // gridsub
gridsub = -qebarx*(ongh*wqh + ongb*(1-wqh))*dgrid;  // the Exchequer pays the charges taken off bills
ptr = rhotr*ptr(-1) + (1-rhotr)*pc(-1);
vatcpi = vatw*vat;
xinc = sinc*xfin/it1;
vat = svat*xfin/vbase;
glev = sgas*(xfin + xcomp)/gtot;  // the gas levy also pays for any compensation
xcomp = thetac*glrev;
xct = sct*xfin;
xhr = shr*xfin/ihr1;
xnfix = nfix*wnfix*qebarx*dnet;  // households' share of the fixed charges (the domestic band's, NESO)
gov = -sgov*xfin/gshare;
kinc = cf + (1-ilshare)*bbar*(ieff(-1) - pdot)/beta + (1-fgilt)*bbar*tpe(-1)/beta;  // overseas holders get fgilt of the premium
cf = ybar*tb + cval + gshare*gov - wbill*(w + pc + h) - indtax + lbar*ptr + epgcost - fown*sgen*(1-mgen)*qebar*(plcn - rk) - eglrev
     - (1-fownf)*(gmarg - floss) - fownf*qebarx*dfin - fown*qebarx*(dcur + dcon) - fownn*qebarx*dnet - fstorf*qebarx*dstor + gridsub + xnfix;  // eglrev (firms pay the levy; overseas owners bear fown of it through plcn); xnfix (households' fixed charges reach network owners; businesses' pass between firms); dcon (generators abroad: fown), dnet (network owners abroad: fownn), dstor; the Exchequer pays network owners the charges taken off bills; investors pay the lender's margin and gain any write-off; foreigners bear fownf; foreign generators get fown of curtailment payments
cval = ES_1*(pcq_1 + cS_1) + EH_1*(pcq_1 + cH_1)
@#for j in 2:nq
     + ES_@{j}*(pcq_@{j} + cS_@{j}) + EH_@{j}*(pcq_@{j} + cH_@{j})
@#endfor
     ;

// Electrification. Heat pumps and EVs are chosen when boilers and cars are replaced
// (shares dh and dv a quarter), in response to expected running costs over the asset's life.
hpx = (1-betah)*(pghp + tauc*varomegagc + glev - pehp) + betah*hpx(+1);  // retail gas price (as paid)
hps = (1-dh)*hps(-1) + dh*kh*hpx;
evx = -(1-betav)*pehp + betav*evx(+1);  // as paid
evs = (1-dv)*evs(-1) + dv*kv*evx;

// Definitions

Xo = -Mo;
Xg = -Mg;
Prod = yo - h;
pcdot = pdot + pc - pc(-1);
pmdot = pdot + pm - pm(-1);
pcdot4 = pcdot+pcdot(-1)+pcdot(-2)+pcdot(-3);
pdot4 = pdot+pdot(-1)+pdot(-2)+pdot(-3);
rr = rg - pcdot(1);
rmc = mu + pc;
tb = (Xbar*X + Xbar_1*p_1 + Xbar_2*p_2 + Xbar_3*p_3 - Mnebar*(pm+Mne)-(Mgbar*pg+Mg)-(Mobar*pp+Mo) - msub)/ybar;  // msub  // export prices by group

// Carbon tax shock
tauc = rhotauc*tauc(-1) + eps_tauc;

// World energy prices
pgw = rhopgw*pgw(-1) + eps_pgw;
ppw = rhoppw*ppw(-1) + eps_ppw;

end;

@#if pf
@#if pf == 2
// The cheaper-finance path, central scenario (generated by run_cbp.py)
shocks;
@#include "finance_path_shocks.mod"
end;
@#else
// the levy reform path (generated by calibrate_households.py from outputs/levy_path.csv)
shocks;
@#include "levy_path_shocks.mod"
end;
@#endif

perfect_foresight_setup(periods=400);  // long enough that the end point does not bind early quarters
perfect_foresight_solver;
@#else
// Shock variances

shocks;

var eps_tauc = 0.081^2; // Carbon Tax
var eps_pgw = 0.1^2;    // 10% rise in world gas prices
var eps_ppw = 0.1^2;    // 10% rise in world oil prices
var dlev = 0.01^2;      // one-quarter levy cut of 1% of the retail price (for checks)
var dfin = 0.01^2;      // cheaper-finance shocks (for checks)
var an = 0.01^2;
var gmarg = 0.01^2;
var floss = 0.01^2;
var rlc = 0.01^2;       // cheaper finance for new low-carbon capacity (for checks)
var rdel = 0.01^2;      // faster connections and storage (for checks)
var fcon = 0.01^2;
var dcon = 0.01^2;
var dnet = 0.01^2;
var wcon = 0.01^2;
var fstor = 0.01^2;
var dstor = 0.01^2;
var dgrid = 0.01^2;

end;

check;

stoch_simul(irf=21) c ye yo q qe rg pcdot4 h pe pc pg pp tb bf rente klc qg pw plc qlc dcur lcost pgh peh pgc pgenh
                    bg def xfin xinc xhr gridsub spill vat glev gov cf kinc xct xcomp hps evs psnb tp tpe
                    q_1 q_2 q_3 X_1 X_2 X_3 pe_1 pe_2 pe_3 p_1 p_2 p_3 ind_1 ind_2 ind_3
@#for j in 1:nq
                    cq_@{j} ydq_@{j} hq_@{j}
@#endfor
                    ;
@#endif
