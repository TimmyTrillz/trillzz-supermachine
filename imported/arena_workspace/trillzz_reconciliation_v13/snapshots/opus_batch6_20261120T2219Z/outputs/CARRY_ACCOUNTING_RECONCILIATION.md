# S019 carry accounting reconciliation

> **Revision note (same day):** §5's dollar figures were spot-only or based on equal-dollar scaling. The referee-confirmed
> fixed-lot figures are in **CARRY_FINANCING_ERRATA_v2.md**: worst position −$511.79, opened 30 Sep 2008 and closed
> 31 Oct 2008; theoretical +$75.04/yr; S1 +$24.58/yr; S3 −$66.09/yr. §1-§4 are unaffected.

Date: 2026-11-20. Model: claude-opus-5-5.

**Method:** `src/carry_accounting_audit.py` is an **independent re-implementation**. It does not import
`carry_study_v10.py`. It rebuilds every month from the raw point-in-time rate and H.10 FX files.

**Evidence:** `outputs/v11/carry_accounting_audit.json`, `outputs/v11/GFC_DAILY_PATH.csv`.

## 1. Reproduction
The independent rebuild matches the frozen monthly series (`outputs/v10/CARRY_MONTHLY_SERIES.csv`, 273 months) for
every component.

| Component | Maximum absolute difference per month |
|---|---|
| A, B, A+B, E_S1, E_S3 | ≤ 5.0 × 10⁻⁷ |

That difference equals the 6-decimal rounding of the stored CSV. **The decomposition is reproduced.**

## 2. The three calculations
| # | Definition | Result (2000-2022, %/yr) | Status |
|---|---|---|---|
| 1 | **Academic theoretical return** = spot P&L + theoretical rate differential (A + B) | **+3.44** | Reproduced |
| 2 | **CFD return with actual broker financing** = spot + actual swap credits/debits − execution costs | **Not computable** | FundedNext publishes no per-symbol swap rates or history. No swap quotes were invented |
| 3 | **CFD proxy** = spot + theoretical differential − explicit 1.0%/yr markup − execution costs (S1) | **+2.20** (BASE commission). **+2.11** with the officially stated $7 per-side commission | Reproduced; commission corrected in the errata |

## 3. Double-counting and markup checks
- **A + B:** the differential B enters once per active leg. TR − A − B = 0 to 4 × 10⁻¹⁸. **No double counting.**
- **S1:** S1 = A + (B − markup) − cost. The markup is an explicit 1%/yr deduction from the differential, not an added
  charge on top of a swap. **Correct.**
- **S3 (0.5 pip per night):** a **full replacement** of the financing (S3 = A − charge − cost). B is not credited. S3 is
  therefore not "an incremental markup", and it must not be read as "B minus 0.5 pip". The batch-5 text described the
  S0→S3 gap ($10/month) as an "adverse swap change". It is the loss of the whole theoretical credit plus a charge; the
  errata clarifies the wording. **No numerical error.**
- **Weekends and triple Wednesday:** S3 charges one unit per calendar night, i.e. 7 units a week. That equals 5 weekday
  rolls with Wednesday counted ×3, so the weekend is neither missed nor double-counted. Calendar nights are counted, not
  business days.

## 4. Sensitivity of B (not errors; frozen choice disclosed)
| Accrual convention | B, %/yr |
|---|---|
| Frozen: signal-time differential, ACT/365 | 1.596 |
| Rates actually in force each night | 1.589 |
| ACT/360 | 1.619 |

These are immaterial.

## 5. The 2008 crash claim, with daily observations
`GFC_DAILY_PATH.csv` uses H.10 noon-to-noon changes, a fixed 1,000 units (0.01 lot) per leg, 2008 prices and the
carry signs of each month.

| Claim in batch-5 reports | Audit finding |
|---|---|
| "Worst month **Sep 2008**: −11.9%" | **Mislabelled.** The −11.9% month is the holding month from 30 Sep to 31 Oct 2008 (the series is labelled by its start date). It is **October 2008** |
| "−$414 on the P1 book" | Computed as −11.9% × $3,463 (Dec-2024 prices). In 2008 the same 0.01-lot legs were worth **$4,841**. The lot-based loss was **−$524 in Oct 2008** and −$193 in Sep 2008 |
| "breaches all three limits" (from a monthly figure) | A **monthly** loss cannot show a **daily** breach. With daily noon fixings (Aug 29 2008 to Feb 27 2009): **25 days** lost more than the $50 internal daily stop; **0 days** lost more than the firm's $200 daily limit (worst day −$164, 6 Oct 2008); cumulative loss passed −$150 on **5 Sep 2008** and −$400 on **6 Oct 2008**; maximum drawdown $1,029. Noon fixings miss intraday extremes, so true breaches can only be more frequent: these are lower bounds |
| GFC crash "−$529" | −15.3% × $3,463. Lot-based at 2008 prices: **−$1,003** cumulative by 27 Feb 2009 |

**Conclusions on the 2008 claim:**
- Internal stops: the $50 daily and $150 overall stops would have been hit early in September 2008.
- Firm limits: the firm's $400 maximum loss would have been hit on 6 October 2008. The firm's $200 daily limit is not
  shown breached at daily-fixing granularity.
