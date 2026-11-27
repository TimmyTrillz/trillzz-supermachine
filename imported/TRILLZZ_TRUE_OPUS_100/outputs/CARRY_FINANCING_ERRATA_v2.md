# Carry errata v2: fixed-lot account dollars (independent referee correction, 2026-11-20)

This errata supersedes the **dollar** statements in:
- the batch-5 files (CARRY_RISK_AND_EXECUTION.md, CARRY_FINAL_VERDICT.md, CARRY_VISUAL_DASHBOARD.html,
  outputs/v10/carry_results.json `account_scaling_P1_4x0.01`);
- CARRY_FINANCING_ERRATA.md (v1) item E2.

All of those are preserved unchanged.

**Unchanged:**
- S019 stays **RESEARCH ONLY**. Its parameters are not revisited.
- Broker swaps remain **UNKNOWN**. Every financing figure below is theoretical or a labelled scenario.

## What was wrong
Batch 5 converted the **equal-dollar research portfolio** (one quarter of capital per currency, returns in %) into
account dollars by multiplying by $3,463, the Dec-2024 value of four 0.01-lot legs. The physical account book is a
**different portfolio**: 1,000 base-currency units per active leg. Its dollar weights change with each pair's price,
and EURUSD and GBPUSD carried far more dollars than NZDUSD in the 2000s.

Errata v1 (E2) partly fixed this using a spot-only daily path, but still omitted financing. The referee's
position-by-position reconstruction is confirmed exactly by `src/carry_fixed_lot_v11.py`.

## Two portfolios, kept distinct
| Portfolio | Definition | Where |
|---|---|---|
| **EQUAL_DOLLAR_RESEARCH** (academic) | 1/4 per currency; % returns | outputs/v10 (unchanged): +3.44%/yr theoretical, Sharpe 0.45 |
| **FIXED_LOT_0.01** (physical account) | 1,000 units per active leg; USD P&L per position | outputs/v11/S019_FIXED_LOT_MONTHLY.csv (every month, 2000-2022), s019_fixed_lot.json |

## Corrected account figures (FIXED_LOT_0.01, unstopped, 273 months, Dec 1999-Sep 2022)
| Measure | Batch-5 (wrong scaling) | **Corrected** | Referee |
|---|---|---|---|
| Theoretical (spot + theoretical financing) | +$119.08/yr | **+$75.04/yr** | +$75.04 |
| S1: 1% financing markup + costs ($0.07 commission) | +$76.08/yr | **+$24.58/yr** | +$24.58 |
| S1 with the official "$7 per side" reading ($0.14 round trip) | - | **+$21.32/yr** | - |
| S3: flat 0.5 pip/night swap + costs | −$12.66/yr | **−$66.09/yr** | −$66.08 (truncated) |
| Worst theoretical month | −$413.80 ("Sep 2008") | **−$511.79**, opened **30 Sep 2008**, closed **31 Oct 2008** | −$511.79, same dates |
| Months with active notional > P1 $5,000 | not reported | **13**; maximum **$5,282.50** (position opened 30 Jun 2008) | 13 / $5,282.50 |
| Months with active notional > P0 $1,000 | - | **273 of 273** | - |

**Decomposition (per year):** spot +$14.54, theoretical financing +$60.50, costs −$9.78 (at $0.07). The account
version earns almost nothing from price moves; nearly all of it is theoretical interest that the broker's real swap may
not pay.

**Development data 2023-24 (fixed lot):** theoretical −$46.83/yr, S1 −$93.07/yr, S3 −$159.03/yr. The worst month
opened 31 Oct 2023 (−$68.34).

## Corrections to v1
- **E2 (v1):**
  - "Oct 2008 −$524" was **spot only** (noon-to-noon daily path). Including theoretical financing, the October 2008
    position lost **−$511.79**.
  - "Aug 2008-Feb 2009 −$1,003" and "max drawdown $1,029" are spot-only daily-path figures. They are retained only as
    spot-only intramonth observations, used for the daily-limit analysis.
- **E3 (v1)** stands: daily-limit breaches need daily data. That analysis (25 days below −$50; 0 days below −$200 at
  noon-fixing resolution; −$150 reached 5 Sep 2008, −$400 reached 6 Oct 2008) is spot-only and a lower bound.

## Not risk-compliant
All figures are **unstopped** positions held a full month. They are **not** risk-compliant profits:
- **P0:** cannot hold any month of this book (notional always above $1,000).
- **P1:** would have rejected 13 months (notional above $5,000).
- **Stop budget:** the $12.50/$25 stop budgets would have stopped 56-70% of legs (spot-path estimate), turning the
  book into a different strategy.

## New safeguards
- **Separate accounting:** `src/fxlab/carry_accounting.py` separates the two portfolios. `scale_percent_to_dollars`
  refuses to scale equal-dollar returns to a fixed-lot account.
- **Tests:** `tests/test_v11_carry_scaling.py`:
  - refuses wrong scaling;
  - fixed-lot hand calculation;
  - a synthetic book where the two portfolios differ ($0 vs +$50);
  - a regression lock on the referee-verified figures and every monthly component identity.
