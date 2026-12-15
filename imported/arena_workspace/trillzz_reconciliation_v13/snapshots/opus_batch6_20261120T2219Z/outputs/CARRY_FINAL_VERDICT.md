# Carry final verdict: S019 = RESEARCH ONLY (no strategy implemented)

> **SUPERSEDED-v12:** SUPERSEDED (account-dollar figures only). This page's dollar figures (+$119/yr textbook carry, -$414 worst month, and other amounts scaled from equal-dollar % returns) applied equal-dollar returns to a fixed-lot book and are WRONG for a 0.01-lot account. Corrected fixed-lot figures (2000-2022, unstopped, NOT risk-compliant): theoretical +$75.04/yr; S1 +$24.58/yr; S3 -$66.09/yr; worst position -$511.79 (opened 30 Sep 2008, closed 31 Oct 2008). See CARRY_FINANCING_ERRATA_v2.md. The equal-dollar research % results, the gates and the classification S019 = RESEARCH ONLY are unchanged. Actual broker swaps remain UNKNOWN. Original bytes: outputs/archive_superseded_v12/.

Date: 2026-11-20. Model: claude-opus-5-5.

**Run:** the register was frozen at 16:15:45Z (`outputs/v10/CARRY_SEAL_SHA256.txt`), then the study ran once
(`python -I src/carry_study_v10.py run`). There were no post-run changes.

## Gates (frozen rule)
| Gate | Result | Pass? |
|---|---|---|
| C1 theoretical total return (spot + rate gap) > 0, Holm | +3.44%/yr, Sharpe 0.45, block-bootstrap p = **0.0247** (≤ 0.025) | ✓ (narrowly) |
| C2 beyond USD exposure, Holm | +0.20%/yr, p = 0.31 | ✗ |
| C3 positive in ≥ 2 of 3 eras | 2000-07 +6.75%; 2008-14 +0.29%; 2015-22 +2.52% | ✓ |
| C4 ≥ 240 independent months | 273 | ✓ |
| C5 executable (S1 markup, after costs) | +2.20%/yr, p = 0.11 | ✗ |
| F historical broker swaps reconstructable | FundedNext publishes none | ✗ |
| Project-wide Bonferroni (0.05/19 = 0.0026), reported | C1 p = 0.0247 | ✗ |

**Decision by the frozen rule: RESEARCH ONLY.** C1, C3 and C4 pass; C2, C5 and F fail. No strategy file was created,
and nothing is promoted to the holdout.

## What the evidence says, by mechanism
- **A, spot alone:** +1.84%/yr, p = 0.15. With the carry signs, spot moves were not reliably favourable.
- **B, gross rate gap:** +1.60%/yr earned almost mechanically. It is a **proxy** for forward carry (C), which was not
  observed.
- **A+B theoretical:** +3.44%/yr, consistent in sign with the literature. It is weaker than published carry (Sharpe
  0.45 vs about 0.5-0.75 in the papers, with only 4 currencies). It is **not significant project-wide**, and the prior
  exposure makes its p optimistic.
- **Beyond USD exposure (C2):** about zero. Across 2000-2022 the four-currency book was mostly net long or net short the
  dollar. Its return comes from **dollar timing**: the regression of A+B on the passive equal-weight basket gives an
  alpha of +2.8%/yr (p = 0.027), and on AUD, NZD and the basket +2.4%/yr (p = 0.045). That resembles Lustig-Roussanov-
  Verdelhan's dollar carry, not cross-sectional carry. These regressions are secondary and were not gates.
- **D, broker swap:** unknown. Under the project's conservative 0.5 pip/night charge (S3) carry earns −0.37%/yr. **A
  positive rate gap does not mean a positive broker swap**, and the swap assumption alone decides the sign.
- **E, executable:** not demonstrated. In 2023-24 (24 months, development data) theoretical carry returned −0.53%/yr,
  −1.85% under S1 and −3.85% under S3.
- **Crashes:**
  - GFC (Aug 2008-Feb 2009): −15.3%.
  - Worst month, Sep 2008: −11.9%.
  - Maximum drawdown: −26.8%.
  - Skew: −0.74.
- **Account fit:** not executable under P0 (the basket exceeds $1,000). Under P1 the required 55-113 pip stops would
  stop out 56-70% of leg-months, turning carry into a different strategy. One bad month (−$414 on the P1 book)
  breaches every internal and firm loss limit.

## Status of other IDs (unchanged)
- S018 REJECTED.
- S017 REJECTED.
- S011 RESEARCH ONLY.
- S008 original results INVALID.

No live trading, credentials, paid data or 2025-26 prices were used. The risk policy was not changed.

## What would be needed to go further (not authorised here)
1. FundedNext's actual per-symbol swap long/short rates, ideally with history (e.g. from the platform's symbol
   specification).
2. Forward points or interbank rates to measure C directly.
3. A risk policy that tolerates month-long exposures with crash risk. That would mean changing the owner's limits,
   which this study does **not** recommend.
