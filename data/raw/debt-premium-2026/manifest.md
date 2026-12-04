# debt-premium-2026: raw dataset manifest

- **Source:** hand-compiled from the publications named in each row: NBER Working Paper 34018 (also Dallas Fed Working Paper 2513), CBO Working Paper 2019-01, IMF Working Paper 2025/142, Federal Reserve FEDS 2026-031, the OBR's July 2026 Fiscal risks and sustainability report (Box 5.1) and the DMO's Quarterly Review for April to June 2026
- **Retrieved:** 2026-11-29, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public research papers and Open Government Licence v3.0 publications (OBR, DMO)
- **Consumed by:** `models/levy-reform/uk_energy_dsge.mod` (the values `psib`, `omegak`, `fgilt`, `lbk` and `phif` are set there) and the bounds in `review/sensitivity_cbp.py`
- **Files:**
  - `premium_evidence.csv`: name, value, unit, status, source, url, retrieved

## Dataset notes

The premium is the rise in the government's borrowing rate per percentage point of debt to GDP. The evidence is mostly American: long-term forward rates regressed on projected debt (Laubach's method) give about 3bp, with three quarters of it in term premia. The OBR's UK overlapping-generations model, in which rates are set by domestic saving, implies about 1bp over very large rises in debt. UK-specific estimates of this kind were not found; the UK's higher gilt yields since 2022 and its larger overseas holdings argue against going below the US range, but no source pins a UK figure. The model is linear, so it cannot show the abrupt rises that become more likely as debt grows (the OBR's box warns of them; September 2022 was one).

Assumptions in this file, not data: `omegak` (how much of the premium reaches firms), `lbk` (whether markets count the public lender's loans as debt) and `phif` (how fast debt is brought back). The OBR per-pp figure is derived here from the box's numbers.

## Versions

- **v1 (2026-11-29):** first compilation, signed off 2026-11-29.
