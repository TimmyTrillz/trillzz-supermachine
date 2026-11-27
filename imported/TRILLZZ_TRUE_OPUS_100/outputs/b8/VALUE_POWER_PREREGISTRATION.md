# Currency-value power analysis: preregistration (batch 8)

Date: 2026-11-20. Model: claude-opus-5-5. Hashed in `outputs/b8/VALUE_POWER_SEAL_SHA256.txt` **before** any power
number was computed.

**No signal is combined with any FX return.** Data supply only unconditional magnitudes:
- FX return volatility at each horizon;
- cross-pair correlation;
- signal dispersion.

Effect sizes come **only** from the published literature.

## Universe and sample
- **Pairs:** AUDUSD, EURUSD, GBPUSD, NZDUSD (4 foreign currencies vs USD).
- **Primary sample:** 1999-01..2024-12 (EUR era; 26 years).
  - FX: Fed H.10 1999-01..2022-09, then project candles 2022-10..2024-12, using month-end values.
  - Signal-magnitude proxy: BIS broad REER (1994-2024) relative to the US REER. Magnitudes only; it is a revised
    vintage, not point-in-time.
- **Hypothetical long sample (best case, information only):** 1975-2024 for AUD, GBP and NZD (EUR excluded before 1999:
  a different currency, a structural break). Not downloaded.

## Effect-size models (from literature, fixed now)
| Model | Basis | Assumptions |
|---|---|---|
| **A: cross-sectional value** | MSSS (2017 draft) Table 3, panel slope b = 0.027 per quarter per unit of the 5-year log-RER change, with time fixed effects | Predictability lasts **4 quarters** for the unadjusted signal (their local projections). Our cross-section has 4 currencies, so **3** independent demeaned spreads per quarter. Post-publication haircut **none** (optimistic) |
| **B: time-series PPP reversion vs USD** | Rogoff (1996) consensus half-life of **3-5 years** (via Cashin and McDermott, IMF Staff Papers 2003); sensitivity **8 years** (least-squares half-lives are biased downward) | The expected h-month return equals φ × (1 − 2^(−h/HL)) × the deviation. φ is the share of real adjustment through the nominal rate: **1.0 (optimistic)** and **0.5 (central)**. The deviation is measured as the demeaned log relative REER |

## Horizons (all reported; none chosen by profit)
3, 6, 12, 24, 36 months, using non-overlapping observations. Overlapping sampling adds no independent information.

## Dependence
- **Cross-pair correlation:** measured from data and converted to effective pairs, m_eff = 4 / (1 + 3ρ̄).
- **Model A:** uses 3 spreads per period.
- **Structural break:** EUR before 1999 is excluded.

## Thresholds for "credible power"
| Rule | Requirement |
|---|---|
| **Project-wide multiple testing (binding)** | About 21 primary hypotheses investigated (S001-S019, H1, value), so one-sided α = 0.05/21 → z = 2.82. 80% power needs expected **t ≥ 3.66** |
| Batch convention (reported) | Expected t ≥ 3.34 (t = 2.5 plus 0.84) |
| Decision | A horizon has credible power only if **expected t ≥ 3.66 in the primary sample under at least the optimistic version of Model A or B**. If no horizon qualifies, the verdict is **B: INSUFFICIENT EVIDENCE** |

These rules are not changed after the numbers are seen.
