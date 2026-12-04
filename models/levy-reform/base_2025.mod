// base_2025.mod: the 2025 base calibration that the model's calibration steps start from.

// The parameter and steady-state block of Batten and Millard's (2024) model with world energy prices,
// recalibrated to 2024-25 UK data, with a two-technology electricity sector. It has no model block and
// is not a model.

// Read by models/levy-reform/calibrate_households.py and calibrate_mix.py (through
// climate_dsge.modfile.read_parameters), which derive the 2035 economy's energy shares and the 2030s
// electricity mix from it, and checked by models/calibration/calibrate.py, which rebuilds its
// data-based parameters from public data (models/calibration/methodology.md).

parameters beta delta chibf eta chi sigmac sigmah sigmaen sigmap
           sigman sigmaq phik psie psip psig psinp psing alphaq
           alphakq alphab alphaku alphahu thetarg thetapdot thetay
           iotapm xipm psix etax varomegapc varomegagc varomegapq
           varomegagq varomegage rhotauc rkbar cbar Govbar qbar
           Ipbar Igqbar Iebar Mnebar knebar qebar Igebar kebar kbar Ibar
           Mgbar Mobar Obar Gbar Xbar ybar hnebar hebar
           mg_share mo_share rhopgw rhoppw
           mcbar  // steady-state real marginal cost
           sgen mgen cfdt cr omegag zetag phie epsr lambdae fown
           thetakn klcbar knbar; // steady state

// Parameters

beta = 0.9925;
delta = 0.025;    // checked against ONS capital stocks excluding dwellings
                  // (10.4% a year on average, 2015-24); unchanged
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
// The ten shares below come from the 2024 ONS supply and use tables
// (models/calibration).
psie = 0.0586;    // energy share of household spending, excluding imputed rent
psip = 0.4556;    // refined products' share of household energy
psig = 0.2133;    // gas share of household energy
psinp = 0.4530;   // refined products' share of firms' energy
psing = 0.1289;   // gas share of firms' energy
alphaq = 0.0324;  // energy share of non-energy firms' costs, net of profits
alphakq = 0.2075; // capital share of the non-energy bundle, net of profits
alphab = 0.2957;  // imports' share of the non-energy bundle, net of profits
alphaku = 0.8017; // capital share in electricity; gas fuel share = 1 - alphaku - alphahu = 0.0910
alphahu = 0.1073; // labour share in electricity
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

// Share of UK gas and oil use met by net imports in steady state (0 for both gives Batten and
// Millard's closed economy). Sources: DUKES 2026, 2023-25 averages (models/calibration):
//   Gas: Table 4.1.1, (imports - exports) / total consumption = 0.478
//   Oil: Table 3.1.1, net imports of crude and products / inland
//        deliveries = 0.539
mg_share = 0.48;
mo_share = 0.54;

// Persistence of world energy price shocks (quarterly AR(1)).
// 0.9 means about half the shock is gone after 6-7 quarters.
rhopgw = 0.9;
rhoppw = 0.9;

// Electricity market. Sources and workings: models/calibration.
sgen = 0.36;      // generation (wholesale, incl. CfDs) share of the retail electricity price
mgen = 0.3056;    // gas share of electricity generation, 2024 (DUKES 5.6)
cfdt = 0.15;      // share of generation on fixed-price CfDs, 2025
cr = cfdt/(1-mgen); // share of low-carbon output on fixed-price CfDs
omegag = 0.6;     // share of the time gas sets the wholesale price (DESNZ, 2026; UKERC: 0.9 in 2025)
zetag = 0;        // slope of the gas plants' supply curve (0: all gas plants have the same cost)
phie = 260;       // installation cost of low-carbon capacity (half-life of about 3 years)
epsr = 1;         // long-run elasticity of low-carbon capacity to its excess return
lambdae = 0;      // retail price lag (0: bills follow costs at once; 0.75: about a year of hedging)
fown = 0;         // share of low-carbon generators' excess returns paid to foreign owners

//  Steady-state values
rkbar = 1/beta-(1-delta);
// Non-energy firms charge a markup eta/(eta-1), so in steady state real
// marginal cost is (eta-1)/eta and inputs are paid mcbar times revenue.
// Setting mcbar = 1 gives the steady state with no markup.
mcbar = (eta-1)/eta;
cbar = 1;
Govbar = 0.1711;  // matches the 2024 government share of GDP (22.9%, excluding owner-occupied housing)

// qbar includes the extra exports needed to pay for net energy
// imports. With mg_share = mo_share = 0 it is identical to the original.
qbar = (1-psie+delta*alphaku*psie*(1-psip-psig)/rkbar
        +mg_share*psie*(psig+(1-alphaku-alphahu)*(1-psip-psig))
        +mo_share*psie*psip)
       /(1-mcbar*(delta*((1-alphaq)*alphakq+alphaku*alphaq*(1-psinp-psing))/rkbar+(1-alphaq)*alphab
                  +mg_share*alphaq*(psing+(1-alphaku-alphahu)*(1-psinp-psing))
                  +mo_share*alphaq*psinp)
         -Govbar);  // firms' input terms scaled by mcbar

Ipbar = mcbar*alphaq*psinp*qbar;             // * mcbar
Igqbar = mcbar*alphaq*psing*qbar;            // * mcbar
Iebar = mcbar*alphaq*(1-psinp-psing)*qbar;   // * mcbar
Mnebar = mcbar*(1-alphaq)*alphab*qbar;       // * mcbar
knebar = mcbar*(1-alphaq)*alphakq*qbar/rkbar; // * mcbar
qebar = psie*(1-psip-psig)+Iebar;
Igebar = (1-alphaku-alphahu)*qebar;
kebar = alphaku*qebar/rkbar;
klcbar = sgen*(1-mgen)*qebar/rkbar;     // low-carbon capacity (revenue sgen*(1-mgen) of electricity sales)
knbar = (1-alphahu-sgen)*qebar/rkbar;  // networks and supply capital (gas plants' capital is the rest of kebar)
thetakn = (1-alphahu-sgen)/(1-sgen);   // capital share of networks and supply
kbar = kebar + knebar;
Ibar = delta*kbar;
Mgbar = mg_share*(psie*psig+Igqbar+Igebar);
Mobar = mo_share*(psie*psip+Ipbar);        
Gbar = psie*psig+Igqbar+Igebar-Mgbar;
Obar = psie*psip+Ipbar-Mobar;
Xbar = Mnebar + Mgbar + Mobar;
ybar = cbar + Ibar + Govbar*qbar;
hnebar = mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar/(alphahu*qebar)/(1+mcbar*(1-alphaq)*(1-alphakq-alphab)*qbar/(alphahu*qebar)); // * mcbar
hebar = 1-hnebar;
