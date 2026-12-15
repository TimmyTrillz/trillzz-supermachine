# Bid/ask tick data quality (HistData sample, 2018-2024)

> **v12 revision note:** the NY_LOCAL convention used here is wrong in 2019-24 mismatch weeks; the v12 convention is EU-DST (HISTDATA_TIMEZONE_AUDIT.md). The 30,830 "weekend-window" ticks are the normal Sunday open shifted one hour by that error: the ambiguity is **resolved**. Re-derived figures for the same 52 files are in outputs/v12/ticks_v12/; their impact is in TICK_CONVENTION_ERRATA_v12.md. This file is otherwise unchanged; original in archive_pre_v12/.

**Run:** `python -I src/tick_quality.py NY_LOCAL`.

**Outputs:**
- `outputs/v11/TICK_QC.csv`: per file.
- `M15_RECONCILIATION.csv`: per month.
- `BIDASK_M15_SAMPLE/`: derived bid and ask M15 bars, broker time.
- `outputs/EXECUTION_COST_DISTRIBUTIONS.csv`.
- `OBSERVED_SPREAD_BY_HOUR.json`.

The first pass under the provider's stated "EST fixed" convention is kept in `outputs/v11/first_pass_EST_FIXED/`.

**These are HistData's quotes, not FundedNext prices or fills.**

## 1. Integrity checks (52 files, 100,873,004 ticks)
| Check | Result |
|---|---|
| SHA-256 re-verified against the manifest before processing | 52/52 |
| Ticks at or after 2025-01-01 UTC (embargo) | **0** |
| Exact duplicate ticks | 0 |
| Out-of-order timestamps | 0 |
| Crossed quotes (ask < bid) | 0 |
| Zero-spread quotes | 0 |
| "Extreme" spreads (above max(10× median, 99.9th percentile) per file) | 55,977 ticks (0.055%). Concentrated at the daily rollover and in March 2020 |
| Mid jumps > 20 pips between consecutive ticks | 137. Only **4** reverse within 5 seconds (bad-tick candidates); the rest are real fast moves |
| Intraweek gaps > 10 minutes | **709**. Mostly in **Feb 2023 (37-48 per pair) and May 2023 (131-135 per pair)**: repeated gaps of about 2 hours (max 120-180 min). These are missing data in HistData's files; the project's own candles exist for those hours (220-680 "project-only" bars). One 6-hour gap in NZDUSD Nov 2024 |
| Ticks inside the nominal weekend window | 30,830 (0.03%). Almost all Sunday 20:00-21:00 UTC in **March** files. This falls in the weeks when US and EU daylight-saving dates differ, where no project candles exist to reconcile. **Ambiguity left open:** an early Sunday open or a time-stamp nuance in those weeks |

## 2. Time stamps and reconciliation with the project's M15 BID candles (2023-24, 32 pair-months)
- **Spec reading (EST fixed):** every US-summer month was best aligned only after a +1 hour shift.
- **NY-local reading (adopted):** **all 32 pair-months align at shift 0**.
  - Median absolute difference of bid closes: **0.1-0.5 pips**; 95th percentile under about 1 pip. Highs and lows are
    similar.
  - The project's broker clock (UTC+2 winter / UTC+3 EU summer) is thereby **independently confirmed** by a second
    data source.
- **Bar coverage:** in the months without HistData gaps, the project has 28 bars a month that HistData lacks. These are
  the broker's first Monday bars before HistData's Sunday open, about 1 hour a week. HistData-only bars: 0-1 a month.
- **Spreads:**
  - The project's recorded `spread_points` field is often **smaller** than HistData's quoted spread (median 0.0-1.1 vs
    0.2-1.3 pips).
  - Its meaning is undocumented. It is not used as truth; the frozen models use max(assumed, recorded).

## 3. Observed spreads (`EXECUTION_COST_DISTRIBUTIONS.csv`)
Spreads are minute-sampled and given as median / p90 / p99 in pips, for 2023-24.

| Pair | Liquid sessions (London, overlap, NY) | Asia | Rollover 21-22 UTC | BASE model |
|---|---|---|---|---|
| EURUSD | 0.2-0.3 / 0.4 / 0.6 | 0.3 / 0.6 / 2.9 | **0.7 / 2.8 / 5.2** | 1.0 |
| GBPUSD | 0.8-0.9 / 1.0-1.1 / 1.3-1.5 | 1.0 / 1.4 / 6.4 | **1.4 / 5.6 / 11.0** | 1.4 |
| AUDUSD | 1.0 / 1.2 / 1.4-1.6 | 1.0 / 1.3 / 4.4 | **1.8 / 4.9 / 9.3** | 1.2 |
| NZDUSD | 1.1 / 1.2-1.4 / 1.5-2.5 | 1.1 / 1.4 / 5.1 | **1.8 / 5.8 / 12.6** | 1.6 |

**Reading the table:**
- Outside the rollover hour, HistData's quoted spreads are at or **below** the BASE assumptions.
- Inside the rollover hour, the 90th percentile is 3-6× BASE. The frozen model doubles spreads there, which is
  reasonable at the median but light in the tail.
- 2018-22 March samples show wider New York-session tails (p99 5-15 pips), driven by the March 2020 stress.
- **Two kinds of cost, kept separate:**
  - **Quote-derived costs:** the spread, from HistData quotes.
  - **FundedNext-specific costs (assumptions):** commission ($7 per side per lot from the official page, lot basis
    unconfirmed), slippage and swaps. FundedNext's own spreads are "raw from 0.0 pips" with live values only on its
    Symbols page.

## 4. Limitations
- **Sample coverage:** a fixed sample of months, not full history. The 2023 Feb and May files have provider gaps.
- **No depth or fills:** HistData volumes are zero, so there is no order-book depth or fill information.
- **Not the broker's quotes:** HistData is not the broker's price stream. Spreads at FundedNext can differ in either
  direction.
