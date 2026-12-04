# household-evidence-2026: raw dataset manifest

- **Source:** hand-compiled from published studies named in each row: Resolution Foundation (2025) on savings by income, Kaplan, Violante and Weidner (2014), Bargain, Orsini and Peichl (2014, IZA DP 6735) for labour supply elasticities by quintile
- **Retrieved:** 2026-11-27, by hand (no download script; this file is committed)
- **Licence:** figures quoted from public publications, with attribution
- **Consumed by:** `models/levy-reform/calibrate_households.py` (`lam_j`, `sigh_j`; decile values are interpolated from these quintile values, keeping each quintile's average)
- **Files:** `household_evidence.csv`: name, q1 to q5, status, source, url, retrieved

## Dataset notes

| name | Q1 to Q5 | what it is |
|---|---|---|
| htm_share_proposed | 0.49, 0.37, 0.27, 0.19, 0.11 | Hand-to-mouth share by quintile. Q1 from the 49% of the poorest fifth with under £1,000 of accessible savings; the top half's 15% bounds Q4 and Q5; mean 0.29 matches Gas-TANK (0.3) and KVW (UK above 30%) |
| labour_elasticity_gradient_crosscountry | 1.32, 1.06, 0.90, 0.83, 0.88 | Relative labour supply elasticity by quintile, average across countries (used) |
| labour_elasticity_gradient_uk | 1.01, 1.05, 1.10, 1.01, 0.84 | Same, UK 2001 columns (sensitivity run) |

The gradients are relative: the model scales them so the labour-income-weighted mean equals the base calibration's Frisch elasticity (0.43). Signed off on 2026-11-27: the hand-to-mouth shares as proposed, and the cross-country gradient with the UK profile as a sensitivity.

## Versions

- **v1 (2026-11-27, current):** first compilation, proposed values.
