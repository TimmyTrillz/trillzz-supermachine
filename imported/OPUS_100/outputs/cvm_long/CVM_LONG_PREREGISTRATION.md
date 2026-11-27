# CVM long-history test: pre-registration (sealed before ANY of its data was downloaded), 2026-11-26

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Owner request (in chat):** "CVM LONG-HISTORY ROUTE … Write and seal ONE pre-registration".
- **Gate:** CVM failed only on power on 14 years of data (`premia_gate/CVM_GATE_RESULT.md`, seal `dd3059f4`). This is the long-history test that gate pointed to.
- **Data:** none of it is on disk when this file is sealed. The download list awaits owner approval (`DATA_SOURCES_FOR_APPROVAL.md`).

## Honest framing
- **1976–2009 is a REPLICATION.** The published carry and value research was largely *found* on these years. This part only shows whether our implementation, at today's broker costs, reproduces the published premium.
- **2010–2024 is POST-PUBLICATION.** It overlaps the 2010–2024 MT5 data used for the earlier T15A and gate work: prices were seen, but no CVM signal return was ever computed on them.
- **The 2025–2026 holdout stays unopened.** Downloads are cut at 2024-12-31.
- **A PASS here is not enough to trade.** It would only allow an untouched demo forward test.

## Universe and data
- **Currencies against USD:** AUD, NZD, GBP, JPY, CHF and CAD from 1976; EUR from 1999-01. No DEM before 1999 (see the data list). Traded as AUDUSD, NZDUSD, GBPUSD, USDJPY, USDCHF, USDCAD and EURUSD.
- **Month-end price:** the last available daily H.10 noon rate of each calendar month, expressed as USD per unit of the foreign currency, S.
- **Interest rate:** OECD 3-month interbank rate, monthly average, for month t.
- **CPI:** last value published as of month-end t, approximated with a lag:
  - monthly CPI: the value for month t−2;
  - quarterly CPI (AUD, NZD): the latest quarter ending at least 4 months before t, carried forward.
  - Revisions are ignored (disclosed).
  - US CPI = CPIAUCNS; EUR CPI = euro-area HICP.
- **Signal months:** 1976-01 to 2024-11. Each position is held to the next month-end, so the last holding month is 2024-12.
- **Warm-up:** 1971–1975.

## Signals (computed at each month-end t, using only data available at t)
| Signal | Definition |
|---|---|
| carry c_i | r_i − r_USD |
| momentum m_i | ln(S_t / S_{t−12}) |
| value v_i | −ln(Q_t / Q_{t−60}), where Q = S × CPI_i / CPI_USD (real exchange rate); a currency that has become cheap scores high |

- **Ranking:** each signal is ranked across the currencies that have it that month, then centred and scaled to [−1, +1]: (rank − (n+1)/2) / ((n−1)/2).
- **Combined score:** the equal-weight mean of the **available** scaled ranks. A currency needs at least 2 of the 3 signals; otherwise it is not eligible that month.
- **Positions:** the 3 eligible currencies with the largest |combined score|, ties broken in list order AUD, NZD, GBP, JPY, CHF, CAD, EUR. A positive score means long the currency against USD; a score of exactly 0 means no trade.
- **Holding:** a position whose direction is unchanged is carried over at no cost. Opening, closing or flipping pays costs.

## Trade mechanics (SLOW strategy under ACCOUNT_C v4, sealed `152698d5`)
- **Size:** 0.01 lot each, i.e. 1,000 units of the pair's base currency.
- **Stop:** the widest stop whose loss plus round-trip cost equals the **40** per-trade cap at 0.01 lot, measured at entry. It is checked on **daily closes**. If a daily close is beyond the stop, the position exits at that close, which is worse than the stop (conservative). It re-enters only at the next month-end if still selected.
- **Take-profit:** none. The exits are month-end rebalance, the stop, or the end of data. The default 4R take-profit is replaced, as the policy allows, by this strategy's own fixed rule, stated here before any test.
- **Maximum hold:** until the next month-end rebalance.
- **P&L (USD):**
  - XXXUSD: 1,000 × ΔS × direction.
  - USDXXX: 1,000 × Δ(price) in the quote currency × direction, converted at the exit rate.
  - Carry accrual per month = USD notional × (r_i − r_USD) / 12 × direction (the interest gap a broker swap would roughly pay or charge), pro-rated for partial months.

## Costs (decisive)
- **Spread per round trip** (conservative): EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCHF 1.5, USDCAD 1.5 pips.
- **Slippage:** 0.3 pip per side.
- **Commission:** C14 = $0.14 per round trip.
- **Swap markup:** **today's MT5-demo swap markup** = −(long + short) / 2 per night, from `DATA_EXT/mt5_spec_20261126`. It is charged on every position for every night held, with 30.4 nights per month and Wednesday triples included.
- **Disclosed limitation:** real historical swaps are unknown.
- **Stress (reported only):** spread × 1.5, 1.0 pip slippage, swap markup × 2.

## Statistics
- **Random-twin null:**
  - 20,000 twins over 1976–2024, seed 20261119.
  - Each twin keeps the same positions, months, entry and exit days.
  - Each position-month gets a random direction. The carry accrual sign follows the twin's direction; costs and markup are identical.
  - One-sided p is the share of twins with total net ≥ actual. The larger of the empirical and analytic-normal p is used.
- **Reality Check:** p_RC = min(1, **102** × p).
- **Monthly block bootstrap:** 12-month blocks, 5,000 resamples. Reports a 95% CI of total net, per period.
- **Also reported:** annual Sharpe, worst month, worst 12 months, the 2008 crash and 2020, and results by currency and by signal. These are descriptive only; signal-only contributions are diagnostics, never decision inputs.

## Decision rule (fixed)
- **PASS only if all three hold** at decisive costs, with unconstrained 0.01 lot per position:
  1. net > 0 over **1976–2009**;
  2. net > 0 over **2010–2024**;
  3. the twin null over 1976–2024 is beaten with **p_RC < 0.01**.
- **Otherwise REJECT and close CVM.** No variant, no re-weighting, and no other lookback is tried afterwards.
- **Thresholds are not changed after the numbers are seen.**

## FundedNext Stellar Lite $5,000 scorecard (reported beside the decision, never replacing it)
- **Account path:** the strategy is replayed as one account under ACCOUNT_C v4:
  - danger total 120;
  - 40 per trade;
  - brakes cut positions 3 → 2 → 1;
  - daily stop 100 and total stop 300 on daily-close equity;
  - target lock.
- **FundedNext lines:** daily −200, total −400 (equity), phase 1 +400, phase 2 +200, at least 2 trading days.
- **Rolling starts:** a new attempt starts at every month-end within each period. Reported:
  - the share that pass phase 1 and then phase 2;
  - the share that fail;
  - the share still running at period end;
  - the median and 90th-percentile months to pass.
- **Two readings of the realised-loss rule:**
  - **strict:** realised losses since the phase start count fully toward the danger total, and profits do not offset them;
  - **net:** only the net realised loss counts, if it is negative.
- **Known consequence of the strict reading:** about three full losing trades (3 × 40) can freeze new entries for the rest of the phase. The scorecard will show this. FundedNext applies its 3% rule only to **funded** accounts, so the challenge phases are bound only by the firm's daily and total limits plus our own.
