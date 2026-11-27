# M01-TSMOM one-shot descriptive replay: preregistration

Date: 2026-11-26. Model: claude-opus-5-5. Sealed in `M01_TSMOM_REPLAY_SEAL_SHA256.txt` before the replay ran.

## Status
The M01 gate **FAILED on power** (sealed 72554366). The owner then chose, in chat, to run ONE locked replay as a
descriptive mechanics check ("can we test it right now", then "yes go on"). This is recorded in the ledger as
`OWNER_OVERRIDE_DESCRIPTIVE_REPLAY`.
- The gate FAIL stands.
- **Nothing in this replay counts as proof of an edge.**
- The replay runs once. It is not rerun with changed rules, whatever the result. Any changed rule is a new strategy
  and goes back to stage 1.

## Strategy S-M01A (frozen)
**Universe:** AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD. MetaQuotes-Demo M15 bid bars,
`external_data/mt5_demo/hist/`, 2010-2024. Nothing after 2024-12-31 is read.

**Signal:** at each month-end, using the close of the month's last M15 bar:
- `r12 = ln(C_t / C_{t-12})`;
- `vol12` = standard deviation of the last 12 monthly log returns;
- `score = |r12| / vol12`.
- The **3 pairs with the highest score** are selected (ties go to list order).
- Direction = sign(r12): BUY if positive, SELL if negative. No trade if r12 = 0.

**Entry:** the open of the first M15 bar at or after **10:00 server time** on the first trading day of the next month.
This avoids the rollover and weekend-open spreads.

**Size:** 0.01 lot.

**Stop:** a stop distance such that planned risk (stop + round-trip cost) = **$50** at the entry price.

**Target:** **4R**, i.e. 4 x the stop distance.

**Exit:** the first of these:
- stop;
- target;
- time exit at the open of the next month's entry bar;
- risk-policy liquidation.

Positions are closed and reopened every month, paying full costs each time.

**First signal:** month-end 2010-12, using 2010 as warm-up. Trades run 2011-01 to 2024-12. Any position still open on
the last bar of 2024 closes at that bar's close.

## Execution and costs (conservative; `trillzz-costs`)
- Price levels are BID bars. Spread is charged as a cost: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6,
  USDJPY 1.0, USDCHF 1.5, USDCAD 1.5 pips.
- Slippage: 0.3 pip per side.
- Commission: C14, $0.14 per round trip.
- **Stop and target checks:** a BUY stops if the bar low <= stop and hits target if the bar high >= target. A SELL
  stops if the bar high >= stop and hits target if the bar low <= target. **If both happen in one bar, the stop is
  assumed.** Stops fill at the stop level; there is no extra gap modelling beyond slippage (stated limitation).
- **Swaps:** the owner's demo rates in points (10 points = 1 pip), charged per rollover. A rollover is crossing
  server midnight on a weekday, and Wednesday counts x3. **Debits are charged; credits count as 0** (conservative,
  since the rates are today's and not historical).
- **USD P&L:** pips x pip value at the exit price. USD-quote pairs: $0.10/pip. USD-base pairs: 1,000 x pip / price.

## Risk policy: SLEEVE_C
Loaded with `fxlab.risk_policies.get_policy("SLEEVE_C")`, which verifies the seal.
- Every entry must pass `check_policy_order`: $50 per trade, $150 total, 3 positions, $100 daily, $300 overall,
  $5,000 notional, target >= 3R, hold >= 480 bars.
- Equity is marked **every M15 bar at the worst bar extreme** for each open position.
  - If equity relative to the day's start (server day) is <= -$100: close everything at those worst prices. No new
    entries that day.
  - If total equity (realised + floating) is <= -$300: close everything and **shut down permanently**. The
    shutdown date is reported.

## Reported (all of it, good or bad)
- Trades, win rate, net $ total and per year, and gross $ before costs.
- Max drawdown, worst month, every daily or overall limit event, and whether and when the account shut down.
- Descriptive annual Sharpe and t-stat. **These are not evidence**, because the gate already showed the sample is
  too small.
- Benchmark: do nothing = $0.
- A per-year and per-pair table, and a trade list CSV.
