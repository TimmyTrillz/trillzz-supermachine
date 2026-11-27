# Currency value: power analysis (before any directional test)

Date: 2026-11-20. Model: claude-opus-5-5.

**Preregistration:** `outputs/b8/VALUE_POWER_PREREGISTRATION.md`, sha256 `fff50a0a…`, sealed 23:48:15Z before any number
was computed. `src/b8_value_power.py` refuses to run on a hash mismatch (tested).

**Output:** `outputs/b8/value_power.json`.

**What was used:** effect sizes come **only from literature**. Data supply only unconditional magnitudes.

## Measured magnitudes (1999-01..2024-12; 312 months)
| Quantity | Value |
|---|---|
| Monthly cross-pair FX correlation (shared USD leg) | **0.66**, so **1.35 effective pairs**, not 4 |
| Annual FX volatility | AUD 14.1%, NZD 14.8%, EUR 9.8%, GBP 9.6% |
| Cross-sectional sd of the 5-year relative-REER change (signal dispersion, 4 currencies) | 10.9% |
| sd of the relative-REER level (deviation proxy) | AUD 20%, NZD 17%, EUR 14%, GBP 12% |
| Independent history | 26 years (EUR exists from 1999: a structural break). Valuation cycles last years, so 26 years holds only a handful of independent cycles |

## Expected t-statistics (80% power needs t ≥ **3.66** after the project-wide multiple-testing adjustment, α = 0.05/21; batch convention 3.34)
**Model A: MSSS cross-sectional slope** (0.027 per quarter, predictability about 4 quarters, 3 independent spreads):

| Holding horizon | 3 m | 6 m | 12 m | 24 m | 36 m |
|---|---|---|---|---|---|
| Primary 1999-2024 | 1.68 | 1.68 | 1.68 | 0.84 | 0.56 |
| Hypothetical 1975-2024, AUD/GBP/NZD only (not available in-project) | 1.90 | 1.90 | 1.90 | 0.95 | 0.63 |

**Model B: time-series PPP reversion vs USD** (Rogoff half-life; φ = share of adjustment through the exchange rate), primary sample:

| Half-life / φ | 3 m | 6 m | 12 m | 24 m | 36 m |
|---|---|---|---|---|---|
| 3 y / 1.0 (most optimistic) | 1.90 | 1.74 | 1.59 | 1.56 | 1.35 |
| 3 y / 0.5 | 0.95 | 0.87 | 0.80 | 0.78 | 0.67 |
| 5 y / 1.0 | 1.15 | 1.07 | 1.00 | 1.02 | 0.92 |
| 5 y / 0.5 | 0.58 | 0.54 | 0.50 | 0.51 | 0.46 |
| 8 y / 1.0 (bias-corrected sensitivity) | 0.73 | 0.68 | 0.64 | 0.67 | 0.62 |

The best case of all (hypothetical 50-year sample, 3-year half-life, φ = 1, 3-month horizon) is **t = 2.59**.

## Why power is low
- **Few independent observations:** valuation moves over years, so 26 years supplies a few dozen non-overlapping
  observations per pair. Overlapping monthly windows add no independent information.
- **Shared USD leg:** four pairs carry about 1.35 pairs' worth of information. The cross-section has only 3 spreads,
  against MSSS's about 21.
- **Short predictability:** the unadjusted signal predicts for about a year, so longer horizons add noise faster than
  signal (Model A falls to 0.56 at 36 months).
- **Structural breaks:** EUR before 1999 is a different currency; the post-2008 low-rate regime; publication in
  2016-17 (published anomalies usually weaken afterwards, not modelled, which is optimistic).
- **Financing uncertainty:** MSSS returns include interest differentials. Broker swaps are UNKNOWN and are not part of
  this power figure (VALUE_FUNDED_ACCOUNT_FEASIBILITY.md).
- **Multiple testing:** about 21 primary hypotheses have now been investigated in this project, which raises the bar
  from t = 2.5 to about 2.8 (one-sided).
- **The model is itself optimistic:** Model A implies a 4-currency Sharpe of about 0.33, already below MSSS's 0.44-0.51
  with 22 currencies.

## Result
**No horizon reaches the credible-power threshold (3.66), or even 3.34, under any evidence-supported assumption.**
Expected t is at most 1.9 in the available sample.

**Classification: INSUFFICIENT EVIDENCE.** The study stops before any directional return test.
