# Engine audit: internal development backtester

Code: `src/fxlab/engine.py`. Tests: `tests/test_engine_and_causality.py` (run `python -m pytest -q tests`; 5/5 passed
2026-11-20). This is a bar-based M15 simulator, **not tick-based backtesting**, and not the referee engine.

## Lookahead and repainting
| Check | How it is enforced | Evidence |
|---|---|---|
| Decision uses only completed bars | `signal_bar_open` = open time of bar *i*; strategies read only indices <= *i* | Truncation test: data cut at 2024-06-12 13:07; every strategy and variant emits identical signals before the cut (`test_no_lookahead_truncation`) |
| Higher-timeframe (daily) data | `prev_day_atr_pips` and daily closes use only broker days < day(*i*) | Same test; implementation in `indicators.py` |
| Fill timing | Entry at OPEN of bar *i+1*, never bar *i* | `test_fill_is_next_bar_open_and_buy_pays_spread` |
| Repainting | Signals written once from a single deterministic pass; no signal is revised later | No random number generator in any strategy; random seeds are used only by the random-entry baseline (seed 20261120+batch) |
| 2022 data | Used only for indicator warm-up; `allowed()` rejects signal bars before 2023-01-01 | Signal validator: 0 rows outside 2023-2024 |
| 2025+ data | `data.load` raises if any row is >= 2025-01-01 | No such rows exist (DATA_QUALITY.md) |

## Bid/ask and costs (hypotheses, not verified broker terms)
- Input prices are BID. Ask = bid + spread.
- **BUY**: entry at ask open of the next bar plus slippage. Exits use bid prices.
- **SELL**: entry at bid open minus slippage. Exits use ask prices (bid + spread on each bar).
- Effective spread per bar = max(assumed spread, recorded `spread_points`/10). Recorded spreads alone are rejected as a
  cost: 17-56% of rows show 0.

| Model | EURUSD | GBPUSD | AUDUSD | NZDUSD | Rollover 23:00-00:59 | Entry slip | Stop slip | Commission (0.01 lot RT) |
|---|---|---|---|---|---|---|---|---|
| BASE | 1.0 | 1.4 | 1.2 | 1.6 pips | x2 | 0.1 pip | 0.3 pip | $0.07 |
| STRESS | 1.6 | 2.2 | 2.0 | 2.6 pips | x3 | 0.3 pip | 1.0 pip | $0.10 |
| ZERO_DIAGNOSTIC | 0 | 0 | 0 | 0 | x1 | 0 | 0 | $0 |

ZERO is a diagnostic for gross predictability. It is never used to accept a strategy.

## Exit logic
- If stop and target are both inside one bar, **stop is assumed first** (conservative; tested).
- If a bar opens beyond the stop or target (gap), the fill is at that bar's open. Adverse gaps include stop slippage.
- Time exit is at the close of bar `entry + max_hold - 1`. The data ends 2024-12-31; trades still open there exit at
  the last close and are flagged `END_OF_DATA`.
- No position is ever opened without a stop. There is no martingale, grid or averaging down.

## Exposure and overlaps
- One open position per strategy per symbol. A new signal on a symbol already held by that strategy is dropped (causal:
  the earlier exit is known by then). The signal files contain only accepted signals, so the referee sees exactly
  the trades simulated here.
- Acceptance is decided under BASE costs. STRESS and ZERO re-simulate the same accepted list and never re-select.
- Two-leg strategies (S007, S008) open one position per leg. Legs exit independently because the interface has no
  pair exit. A pair-level cooldown (S007) or a weekly schedule (S008) prevents stacking.
- Several strategies can hold the same symbol at once. Portfolio aggregation is not done; every strategy stands alone.

## Timestamps, timezone and DST
- Timestamps are kept exactly as in the input CSV (`YYYY.MM.DD HH:MM:SS`, broker local).
- Inferred broker clock: UTC+2 in winter, UTC+3 in EU summer time. The US payroll spike sits at broker 15:30 in most
  months but at 14:30 on 2023-11-03 and 2024-11-01, the weeks when the EU is already off DST and the US is not. Week
  bars run Monday 00:00 to Friday 23:45. **Unverified.**
- Consequence: London-anchored times (London open 08:00 = broker 10:00; 4pm fix = broker 18:00) are fixed all year.
  New York-anchored times shift by 1 hour for about 3 weeks in March and 1 week in Oct/Nov.
  `src/fxlab/tz.py` implements the conversion, but no batch-1 strategy needs NY time except S002's documentation.

## Missing data
- 114-115 weekend gaps per pair. Intraweek gaps: Christmas Day closures (2023-12-25, 2024-12-25), 2024-07-02 12:00 to
  2024-07-03 00:00 on all four pairs (broker outage or holiday close), and a few short NZD holiday gaps.
- `allowed()` blocks a signal if the next bar is more than 1 hour away, so no fill ever crosses a data hole. An open
  trade carried through a gap is filled at the next available open if that open is beyond a level.
- Bad OHLC rows: 0 (DATA_QUALITY.md).

## Sample size
2023 and 2024 each have about 24,800 bars per pair. Gates require at least 30 trades per year. Daily-horizon strategies
yield only 60-200 trades per year, mostly correlated, so their statistical power is low.

## Sizing
0.01 lot = 1,000 units, $0.10 per pip for all four USD-quote pairs, on a $5,000 paper balance. Notional is not
multiplied and nothing compounds. Daily mark-to-market equity is computed from each day's last-bar close, with SELL
positions marked at ask.
