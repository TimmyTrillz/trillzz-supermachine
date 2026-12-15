# Batch 3 execution feasibility (AUDUSD, 0.01 lot, $5,000 provisional account)

Numbers: `outputs/BATCH3_EVENT_STUDY.csv` (group SHOCK_CS; 3-day horizon positions with no stop, as registered for
the diagnostic). No strategy was implemented because the diagnostic failed. This file documents what execution
would have involved. **No limit was modified.**

## Constraints
| Constraint | Requirement | S017 design / measured | Status |
|---|---|---|---|
| Aggregate gross notional | <= $1,000 | One AUDUSD position at a time (declustered); 0.01 lot = 1,000 AUD = **$640.60-$669.35** across the 10 events | Compliant |
| Per-trade risk budget | <= $12.50 | Registered stop min(1.5 x ATR20, 125 pips): 64-118 pips = **$6.40-$11.80** at 0.01 lot | Compliant |
| Minimum order | 0.01 lot | 0.01 lot (broker minimum; no scaling possible below it) | Compliant |
| Account | $5,000 | Worst single event (no stop): **-$11.77** all-in (2023-07-28, MAE -122.6 pips); total of 10 events -$17.94 | Within limits; not profitable |

## Costs (assumptions; nothing treated as zero)
| Component | BASE | STRESS | BOUND | Measured per event (BASE) |
|---|---|---|---|---|
| Spread | AUD 1.2 pips (x2 at 23:00-00:59) | 2.0 pips (x3) | as STRESS | Entries at 01:00 (normal spread). SELL exits at 01:00 close the 00:45 bar, which is inside rollover hours, so they pay a x2 spread |
| Slippage | 0.1 entry / 0.3 stop | 0.3 / 1.0 | as STRESS | included |
| Commission | $0.07 RT | $0.10 RT | as STRESS | 0.7-1.0 pip-equivalent |
| **Swap** (both sides, triple Wed->Thu) | **0.5 pip/night** | **1.0 pip/night** | **2.0 pip/night** | **2-5 nights per 3-day hold**: 1.0-2.5 pips BASE, up to 10 pips at BOUND |
| **All-in cost per event** | | | | **3.0-5.7 pips (mean 4.33)** |

Real AUDUSD swaps are unknown. Our general-knowledge estimate of the true long-AUD cost in 2023-24 is about
0.2-0.4 pip/night; the models deliberately exceed it.

## Gaps, weekends, floating drawdown
- **Weekend crossings:** 6 of 10 events (Thursday/Friday shocks give holds over the weekend). Weekend gaps fill at
  the first observable Monday open (engine v4 rule); no event showed a gap through a would-be stop.
- **Late exits / missing candles:** none (all 10 exits at the scheduled 01:00 deadline bar).
- **Stop exposure:** with the registered stop, **3 of 10 events** would have been stopped out (maximum adverse
  excursion, bid path, vs stop): 2023-07-28 -122.6 vs 109 pips; 2024-08-06 -85.4 vs 78; 2024-11-22 -98.7 vs 93.
  The closest miss was 2023-12-14 (-81.0 vs 99). Stop fills would add 0.3-1.0 pip slippage; none was a gap-through.
- **Floating drawdown:** worst open-position excursion was -122.6 pips = -$12.26 at 0.01 lot (0.25% of $5,000).
  One position at a time, so account-level floating drawdown equals single-position excursion.

## Funded-account realism ($5,000, e.g. FundedNext Stellar Lite rules as read 2026-11-20)
- Loss limits (4% daily = $200, 8% max = $400, funded 3% open risk = $150) would never be approached at 0.01 lot.
- **Frequency is the binding problem:** about 5 trades a year. Even a genuine edge of 10 pips per trade would earn
  about $5 a year at 0.01 lot, versus an 8% target of $400. It is not a realistic funded-account strategy at the
  permitted size, and the evidence shows no edge anyway.
- Holding over news and weekends is allowed in the challenge stage. Funded-stage news rules would apply only if an
  exit coincided with listed news (exits are at 01:00 broker time, normally news-free).
