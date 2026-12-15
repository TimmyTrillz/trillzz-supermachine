# Development report

All numbers are from the internal M15 development backtester (not the referee engine). They cover 0.01 lot per signal on a $5,000 paper balance, and all costs are hypotheses (ENGINE_AUDIT.md). 2023 is in-sample development. 2024 is chronological validation of parameters fixed beforehand, **not** a holdout. Every implemented strategy is reported, failures included.

Configurations evaluated so far (BASE rows in TRIAL_LEDGER.csv): **27**. Bonferroni-adjusted two-sided 5% |t| threshold for that many trials: **3.11**.

## Benchmarks

- **Do nothing**: $0.00 P&L, $0 drawdown in both years. Every strategy below must beat this after costs.
- **Passive 0.01-lot buy-and-hold / short-and-hold per calendar year (BASE entry/exit cost):**

| Pair-year | Buy & hold $ | Short & hold $ |
|---|---|---|
| AUDUSD_2023 | -0.18 | -0.18 |
| AUDUSD_2024 | -62.66 | 62.08 |
| EURUSD_2023 | 33.34 | -33.64 |
| EURUSD_2024 | -69.64 | 69.24 |
| GBPUSD_2023 | 65.03 | -65.47 |
| GBPUSD_2024 | -21.64 | 20.84 |
| NZDUSD_2023 | -1.14 | 0.66 |
| NZDUSD_2024 | -73.33 | 72.69 |

Passive results show the USD strengthened against all four currencies in 2024. A strategy that is simply net-short XXXUSD in 2024 could look skilled without being so.

## Batch 1

Run 2026-11-20T09:22:42.656900 to 2026-11-20T09:23:05.960021 UTC. Cost models:

- BASE: spread_pips={'EURUSD': 1.0, 'GBPUSD': 1.4, 'AUDUSD': 1.2, 'NZDUSD': 1.6}, rollover_mult(23:00-00:59)=2.0, max(assumed, recorded)=True, entry_slip=0.1p, stop_slip=0.3p, commission=$0.07/0.01-lot RT
- STRESS: spread_pips={'EURUSD': 1.6, 'GBPUSD': 2.2, 'AUDUSD': 2.0, 'NZDUSD': 2.6}, rollover_mult(23:00-00:59)=3.0, max(assumed, recorded)=True, entry_slip=0.3p, stop_slip=1.0p, commission=$0.1/0.01-lot RT
- ZERO_DIAGNOSTIC: spread_pips={'EURUSD': 0.0, 'GBPUSD': 0.0, 'AUDUSD': 0.0, 'NZDUSD': 0.0}, rollover_mult(23:00-00:59)=1.0, max(assumed, recorded)=False, entry_slip=0.0p, stop_slip=0.0p, commission=$0.0/0.01-lot RT

| ID | Name | Trades | 2023 BASE $ | 2024 BASE $ | STRESS 23-24 $ | ZERO-cost 23-24 $ | Avg pips BASE | PF | t | Max DD $ (daily MTM) | Sharpe (daily) | Random-entry pct | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S001 | Daily time-series momentum | 363 | -145.40 | -124.33 | -322.66 | -182.06 | -6.73 | 0.83 | -1.34 | 409.35 | -0.73 | 22 | REJECT_DEV |
| S002 | London-open half-hour -> late-session momentum | 598 | -78.89 | -98.17 | -253.91 | -52.96 | -2.26 | 0.26 | -8.57 | 178.67 | -5.34 | 0 | REJECT_DEV |
| S003 | Post-London-fix dollar reversal | 2072 | -66.94 | -196.43 | -532.78 | 173.87 | -0.57 | 0.77 | -1.97 | 316.50 | -1.71 | 100 | REJECT_DEV |
| S004 | Month-end equity-hedge rebalancing at the London fix | - | - | - | - | - | - | - | - | - | - | - | BLOCKED_DATA |
| S005 | Compressed Asian-range breakout at London open | 913 | -39.20 | -86.05 | -269.39 | 87.33 | -0.67 | 0.90 | -0.69 | 160.17 | -0.77 | 88 | REJECT_DEV |
| S006 | Asian-session band fade | 2504 | -268.26 | -263.65 | -901.70 | 13.53 | -1.42 | 0.63 | -6.11 | 552.71 | -4.33 | 82 | REJECT_DEV |
| S007 | AUDUSD/NZDUSD spread reversion | 192 | -17.41 | -48.61 | -93.43 | -10.64 | -2.74 | 0.84 | -0.85 | 87.26 | -1.63 | 38 | REJECT_DEV |
| S008 | Weekly cross-sectional currency momentum | 122 | 73.51 | -12.19 | 45.24 | 86.46 | 5.73 | 1.16 | 0.71 | 55.17 | 0.51 | 78 | REJECT_VAL |
| S009 | Home-hours currency weakness | 2074 | -335.86 | -267.68 | -874.85 | -171.01 | -2.21 | 0.72 | -4.23 | 622.58 | -3.08 | 12 | REJECT_DEV |
| S010 | Big-figure first-touch rejection | 423 | -57.28 | -36.22 | -184.75 | -2.34 | -1.51 | 0.64 | -2.91 | 100.71 | -2.66 | 72 | REJECT_DEV |

### Per-strategy detail

#### S001: Daily time-series momentum (Trend persistence (time-series))

- **Rule:** Once per day, decision on the completed 09:45 broker bar (just before London open). Side = sign(close of previous completed day - close L completed days before). No trade if |ret| < 0.5*ATRd. Exit: Stop = k_stop*ATRd, target = k_tgt*ATRd, time exit after hold_bars.
- **Why it might work:** Moskowitz-Ooi-Pedersen (2012) document time-series momentum in currency futures; proposed causes are slow information diffusion and under-reaction followed by delayed over-reaction, and hedging-demand flows that move gradually. Edge could persist because it is a risk/behavioural premium that pays off in trending macro regimes and loses in choppy ones (limits to arbitrage).
- **Why it can fail:** Range-bound, mean-reverting years; sharp policy reversals; costs if re-entry is frequent.
- **Primary params:** `{"lookback_days": 20, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5}`. Raw signals 1808, accepted (non-overlapping) 363.
- **Gross (zero-cost) avg pips/trade:** 2023 -5.34, 2024 -4.69 (t -1.00). **BASE avg:** -6.73 pips, win 45.2%.
- **Exit mix (BASE):** {'STOP': 61, 'TIME': 291, 'TARGET': 5, 'STOP_GAP': 2, 'END_OF_DATA': 4}
- **Worst day (BASE, daily MTM):** $-40.14; max drawdown $409.35 (8.19% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-167.60, p10 $-347.25, p90 $43.76; strategy percentile 22.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 44 | -84.79 | 47 | -14.45 |
| EURUSD | 48 | -14.60 | 45 | -18.41 |
| GBPUSD | 44 | 21.18 | 45 | -71.98 |
| NZDUSD | 45 | -67.19 | 45 | -19.49 |

2024 quarters (BASE $): Q1 -148.24 (n=43), Q2 4.45 (n=46), Q3 -51.39 (n=48), Q4 70.85 (n=45)

Variants (sensitivity only):

- V1 `{"lookback_days": 60, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5}`: BASE n=354, 2023 $-213.30, 2024 $-95.33, STRESS $-354.23
- V2 `{"lookback_days": 10, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5}`: BASE n=352, 2023 $46.25, 2024 $-163.84, STRESS $-168.72

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S002: London-open half-hour -> late-session momentum (Intraday momentum)

- **Rule:** Signal on completed 21:45 bar; side = sign(close(10:15) - open(10:00)); require |r1| >= min_r1_atr*ATRd. Exit: Time exit after 4 bars (22:00-22:45 bars), stop 0.5*ATRd, target 1.0*ATRd.
- **Why it might work:** Elaut-Frommel-Lampaert (2018) find a positive first-half-hour / last-half-hour relation in an FX market with explicit hours, linked to liquidity providers' aversion to overnight inventory and to informed trading; Gao-Han-Li-Zhou (2018) show the analogous effect in US equities. The London open is the largest liquidity arrival; late-day position squaring may push in the same direction.
- **Why it can fail:** Days dominated by US macro news (direction resets at 15:30 broker); thin late-session liquidity.
- **Primary params:** `{"min_r1_atr": 0.1, "hold_bars": 4, "k_stop": 0.5, "k_tgt": 1.0}`. Raw signals 598, accepted (non-overlapping) 598.
- **Gross (zero-cost) avg pips/trade:** 2023 -0.52, 2024 -1.26 (t -3.33). **BASE avg:** -2.26 pips, win 28.8%.
- **Exit mix (BASE):** {'TIME': 593, 'STOP': 5}
- **Worst day (BASE, daily MTM):** $-7.60; max drawdown $178.67 (3.57% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-130.91, p10 $-153.77, p90 $-106.12; strategy percentile 0.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 66 | -17.38 | 70 | -22.13 |
| EURUSD | 93 | -20.53 | 79 | -21.40 |
| GBPUSD | 75 | -21.56 | 80 | -32.08 |
| NZDUSD | 69 | -19.42 | 66 | -22.56 |

2024 quarters (BASE $): Q1 -34.56 (n=86), Q2 -31.47 (n=69), Q3 -14.85 (n=68), Q4 -17.29 (n=72)

Variants (sensitivity only):

- V1 `{"min_r1_atr": 0.2, "hold_bars": 4, "k_stop": 0.5, "k_tgt": 1.0}`: BASE n=122, 2023 $-12.77, 2024 $-8.95, STRESS $-37.14
- V2 `{"min_r1_atr": 0.1, "hold_bars": 8, "k_stop": 0.5, "k_tgt": 1.0}`: BASE n=598, 2023 $-96.25, 2024 $-115.16, STRESS $-376.48

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S003: Post-London-fix dollar reversal (Benchmark fixing / dealer inventory)

- **Rule:** Signal on the completed 18:00 broker bar (fix window ends 16:02:30 London inside this bar); BUY all four XXXUSD at 18:15 open. Exit: Time exit after hold_bars; stop k_stop*ATRd; target k_tgt*ATRd.
- **Why it might work:** Krohn-Mueller-Whelan (2024, JF) report USD appreciation before major fixes and depreciation after them across 21 years, attributed to dealers hedging inventory taken on to meet fix demand for dollars. London 16:00 = broker 18:00 all year under the EU-DST broker clock. Persistence: fix demand is benchmark-driven and price-insensitive.
- **Why it can fail:** Post-2015 fix-window reform (5-minute window) may have diluted the effect; US data days.
- **Primary params:** `{"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": false, "fix_hhmm": [18, 0]}`. Raw signals 2072, accepted (non-overlapping) 2072.
- **Gross (zero-cost) avg pips/trade:** 2023 1.44, 2024 0.23 (t 2.90). **BASE avg:** -0.57 pips, win 45.1%.
- **Exit mix (BASE):** {'TIME': 2010, 'TARGET': 26, 'STOP': 36}
- **Worst day (BASE, daily MTM):** $-18.02; max drawdown $316.50 (6.33% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-460.20, p10 $-523.85, p90 $-391.97; strategy percentile 100.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 259 | -29.23 | 259 | -48.04 |
| EURUSD | 259 | -23.17 | 259 | -32.53 |
| GBPUSD | 259 | 17.07 | 259 | -57.97 |
| NZDUSD | 259 | -31.61 | 259 | -57.89 |

2024 quarters (BASE $): Q1 -43.38 (n=256), Q2 -12.44 (n=260), Q3 -65.83 (n=260), Q4 -74.78 (n=260)

Variants (sensitivity only):

- V1 `{"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": true, "fix_hhmm": [18, 0]}`: BASE n=1092, 2023 $-79.87, 2024 $-151.11, STRESS $-372.30
- V2 `{"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": false, "fix_hhmm": "TOKYO"}`: BASE n=2073, 2023 $-129.08, 2024 $-166.21, STRESS $-564.78

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S004: Month-end equity-hedge rebalancing at the London fix (Institutional rebalancing flow)

**Blocked.** Needs point-in-time equity index returns (e.g. S&P 500 vs Euro Stoxx / FTSE / ASX in USD). Only FX bars are available. Using FX itself as a proxy would be an invented proxy and is rejected per the brief.

#### S005: Compressed Asian-range breakout at London open (Compression / expansion + session liquidity)

- **Rule:** Asian width <= max_width_atr*ATRd. First completed bar between 10:00 and 12:45 broker whose close is beyond the range by >= 0.05*ATRd -> trade in breakout direction. One trade per symbol per day. Exit: Stop = clamp(width, 0.3, 1.0)*ATRd from entry; target = tgt_mult*stop; time exit at ~22:45 broker.
- **Why it might work:** Intraday FX volatility has a strong deterministic session pattern and volatility clusters (Andersen-Bollerslev 1998; Ito-Hashimoto 2006). The London open is when European order flow and information accumulated overnight arrive; Osler (2003) shows stop-loss orders cluster just beyond recent extremes, so a break of a tight range can trigger stop cascades.
- **Why it can fail:** False breaks (stop runs that reverse); quiet summer/holiday sessions; news-driven US afternoon reversals.
- **Primary params:** `{"max_width_atr": 0.6, "tgt_mult": 1.5, "buffer_atr": 0.05}`. Raw signals 913, accepted (non-overlapping) 913.
- **Gross (zero-cost) avg pips/trade:** 2023 1.59, 2024 0.31 (t 0.99). **BASE avg:** -0.67 pips, win 44.0%.
- **Exit mix (BASE):** {'STOP': 383, 'TIME': 302, 'TARGET': 221, 'STOP_GAP': 6, 'TARGET_GAP': 1}
- **Worst day (BASE, daily MTM):** $-14.00; max drawdown $160.17 (3.20% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-219.06, p10 $-286.91, p90 $-111.32; strategy percentile 88.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 70 | -35.40 | 74 | -27.27 |
| EURUSD | 153 | 8.39 | 155 | -26.50 |
| GBPUSD | 159 | -0.39 | 155 | -26.46 |
| NZDUSD | 79 | -11.80 | 68 | -5.82 |

2024 quarters (BASE $): Q1 -72.73 (n=111), Q2 4.71 (n=113), Q3 28.50 (n=115), Q4 -46.53 (n=113)

Variants (sensitivity only):

- V1 `{"max_width_atr": 0.45, "tgt_mult": 1.5, "buffer_atr": 0.05}`: BASE n=729, 2023 $48.92, 2024 $-48.38, STRESS $-114.29
- V2 `{"max_width_atr": 0.6, "tgt_mult": 2.5, "buffer_atr": 0.05}`: BASE n=913, 2023 $-38.99, 2024 $-89.62, STRESS $-287.72

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S006: Asian-session band fade (Range reversion / liquidity provision)

- **Rule:** Signal bars with broker time 02:00-08:45 only. If close > mean + k*std -> SELL; close < mean - k*std -> BUY. Require std*k >= 0.08*ATRd (ignore microscopic bands). Exit: Target = distance to mean at signal (min 3 pips); stop = stop_mult*target; time exit hold_bars.
- **Why it might work:** Short-horizon FX returns show reversal where price moves reflect liquidity demand rather than information; activity and information flow are lowest outside London/NY hours (Ito-Hashimoto 2006). Dealers who absorb flow are compensated by subsequent reversal.
- **Why it can fail:** Asia-session news (RBA/RBNZ/BoJ decisions, China data) producing trends; 2022-style trend markets.
- **Primary params:** `{"n": 32, "k": 2.0, "stop_mult": 1.5, "hold_bars": 12}`. Raw signals 8220, accepted (non-overlapping) 2504.
- **Gross (zero-cost) avg pips/trade:** 2023 0.13, 2024 -0.02 (t 0.24). **BASE avg:** -1.42 pips, win 45.1%.
- **Exit mix (BASE):** {'TARGET': 693, 'TIME': 1259, 'STOP': 549, 'TARGET_GAP': 3}
- **Worst day (BASE, daily MTM):** $-43.67; max drawdown $552.71 (11.05% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-590.53, p10 $-658.53, p90 $-516.78; strategy percentile 82.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 389 | -103.76 | 394 | -76.40 |
| EURUSD | 272 | -34.33 | 239 | -38.13 |
| GBPUSD | 250 | -39.43 | 236 | -51.55 |
| NZDUSD | 371 | -90.74 | 353 | -97.57 |

2024 quarters (BASE $): Q1 -86.36 (n=318), Q2 -36.85 (n=297), Q3 -58.62 (n=328), Q4 -81.82 (n=279)

Variants (sensitivity only):

- V1 `{"n": 32, "k": 2.5, "stop_mult": 1.5, "hold_bars": 12}`: BASE n=1493, 2023 $-158.43, 2024 $-170.36, STRESS $-539.51
- V2 `{"n": 64, "k": 2.0, "stop_mult": 1.5, "hold_bars": 12}`: BASE n=1155, 2023 $-70.79, 2024 $-76.75, STRESS $-308.08

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S007: AUDUSD/NZDUSD spread reversion (Cross-pair relative value)

- **Rule:** When z crosses above +z_in: SELL AUDUSD and BUY NZDUSD; below -z_in: BUY AUDUSD and SELL NZDUSD. Pair cooldown = hold_bars so both legs are flat before a new pair signal. Exit: Each leg: stop k_stop*ATRd, target k_tgt*ATRd, time exit hold_bars. Legs exit independently (interface limit).
- **Why it might work:** Pairs trading of close substitutes earns a reversion premium (Gatev-Goetzmann-Rouwenhorst 2006). AUD/NZD are among the most economically linked currency pairs; temporary divergences come from idiosyncratic flows. Risk: genuine monetary-policy divergence (RBA vs RBNZ) makes the spread trend.
- **Why it can fail:** Policy divergence (RBA/RBNZ surprises); trending spread; legs exiting asymmetrically.
- **Primary params:** `{"window": 960, "z_in": 2.0, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192}`. Raw signals 192, accepted (non-overlapping) 192.
- **Gross (zero-cost) avg pips/trade:** 2023 0.00, 2024 -1.11 (t -0.17). **BASE avg:** -2.74 pips, win 51.6%.
- **Exit mix (BASE):** {'STOP': 55, 'TARGET': 65, 'TIME': 69, 'TARGET_GAP': 3}
- **Worst day (BASE, daily MTM):** $-5.93; max drawdown $87.26 (1.75% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-47.75, p10 $-123.35, p90 $23.72; strategy percentile 38.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 48 | -28.79 | 48 | -20.04 |
| EURUSD | 0 | 0.00 | 0 | 0.00 |
| GBPUSD | 0 | 0.00 | 0 | 0.00 |
| NZDUSD | 48 | 11.38 | 48 | -28.57 |

2024 quarters (BASE $): Q1 -14.38 (n=26), Q2 -17.34 (n=30), Q3 -2.93 (n=20), Q4 -13.96 (n=20)

Variants (sensitivity only):

- V1 `{"window": 960, "z_in": 2.5, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192}`: BASE n=99, 2023 $9.16, 2024 $-8.58, STRESS $-9.64
- V2 `{"window": 1920, "z_in": 2.0, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192}`: BASE n=140, 2023 $-34.79, 2024 $-33.19, STRESS $-87.95

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S008: Weekly cross-sectional currency momentum (Relative strength (cross-sectional))

- **Rule:** Every Monday, decision on the completed 09:45 broker bar. Rank 20-day returns (completed days). BUY top-ranked pair, SELL bottom-ranked pair. Require spread between them >= 1.0 average ATRd. Exit: Each leg stop 2.5*ATRd, target 5*ATRd, time exit 480 bars (~1 week of M15 bars).
- **Why it might work:** Menkhoff-Sarno-Schmeling-Schrimpf (2012) find a winner-minus-loser currency spread up to ~10% p.a., partly eaten by costs, consistent with under-/over-reaction and limits to arbitrage. Long winner / short loser is roughly dollar-neutral, unlike S001.
- **Why it can fail:** Momentum crashes at turning points; only four assets so ranking is noisy.
- **Primary params:** `{"lookback_days": 20, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0}`. Raw signals 192, accepted (non-overlapping) 122.
- **Gross (zero-cost) avg pips/trade:** 2023 13.90, 2024 0.04 (t 0.88). **BASE avg:** 5.73 pips, win 54.1%.
- **Exit mix (BASE):** {'TIME': 115, 'STOP': 6, 'END_OF_DATA': 1}
- **Worst day (BASE, daily MTM):** $-12.58; max drawdown $55.17 (1.10% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-11.58, p10 $-132.53, p90 $116.36; strategy percentile 78.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 15 | 24.25 | 18 | -15.80 |
| EURUSD | 16 | -3.35 | 14 | 12.51 |
| GBPUSD | 15 | 42.51 | 13 | -61.32 |
| NZDUSD | 16 | 10.10 | 15 | 52.42 |

2024 quarters (BASE $): Q1 -8.85 (n=13), Q2 7.34 (n=14), Q3 7.20 (n=18), Q4 -17.88 (n=15)

Variants (sensitivity only):

- V1 `{"lookback_days": 60, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0}`: BASE n=120, 2023 $52.73, 2024 $-100.42, STRESS $-72.30
- V2 `{"lookback_days": 5, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0}`: BASE n=110, 2023 $-15.53, 2024 $63.29, STRESS $33.74

**Decision: REJECT_VAL**. 2024 chronological validation failed (net<=0, PF<=1.05 or n<30)

#### S009: Home-hours currency weakness (Time-of-day segmentation)

- **Rule:** EUR & GBP leg: SELL EURUSD and GBPUSD on the completed 09:45 broker bar (enter at London 08:00 open). AUD & NZD leg: SELL AUDUSD and NZDUSD on the completed 00:45 broker bar (enter 01:00 broker, after rollover, inside Sydney/Wellington business hours). Exit: EUR/GBP: time exit after 20 bars (London 08:00-13:00, before US participation). AUD/NZD: 32 bars (broker 01:00-09:00). Stop/target k*ATRd (wide, mostly time exits).
- **Why it might work:** Ranaldo (2009, JBF) documents home currencies weakening in domestic hours and strengthening in foreign hours across years and pairs, attributed to domestic-currency bias plus segmentation; Breedon-Ranaldo (2013, JMCB) find the same pattern in order flow (participants are net buyers of FX in their own hours).
- **Why it can fail:** News in home hours dominating (central-bank decisions); pattern arbitraged since 2009 publication.
- **Primary params:** `{"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ["EU", "AP"]}`. Raw signals 2075, accepted (non-overlapping) 2074.
- **Gross (zero-cost) avg pips/trade:** 2023 -1.16, 2024 -0.49 (t -1.58). **BASE avg:** -2.21 pips, win 42.1%.
- **Exit mix (BASE):** {'TIME': 1908, 'TARGET': 81, 'STOP': 84, 'STOP_GAP': 1}
- **Worst day (BASE, daily MTM):** $-22.00; max drawdown $622.58 (12.45% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-476.93, p10 $-609.21, p90 $-346.33; strategy percentile 12.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 258 | -149.95 | 260 | -93.41 |
| EURUSD | 259 | -16.46 | 260 | -40.70 |
| GBPUSD | 259 | -16.97 | 260 | -56.39 |
| NZDUSD | 258 | -152.48 | 260 | -77.18 |

2024 quarters (BASE $): Q1 -32.80 (n=256), Q2 -74.05 (n=260), Q3 -115.79 (n=264), Q4 -45.04 (n=260)

Variants (sensitivity only):

- V1 `{"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ["EU"]}`: BASE n=1038, 2023 $-33.43, 2024 $-97.09, STRESS $-256.01
- V2 `{"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ["AP"]}`: BASE n=1036, 2023 $-302.43, 2024 $-170.59, STRESS $-618.84

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

#### S010: Big-figure first-touch rejection (Order clustering at round numbers)

- **Rule:** SELL if bar high reaches within 1 pip of figure F above, close >= 3 pips below F, and the prior 8 bars' highs were all >= 3 pips below F (first touch). Mirror for BUY at a figure below. Exit: Stop stop_pips (i.e. a few pips beyond the figure), target tgt_pips, time exit hold_bars.
- **Why it might work:** Osler (2000, FRBNY EPR; 2003, JF) uses actual dealer order books: take-profit orders cluster at round numbers (reversals), stop-loss orders cluster just beyond them (acceleration). A tight stop just beyond the figure is the logical exit if the level breaks.
- **Why it can fail:** Trending sessions where figures are run through (stop-loss cascades); spread cost on small targets.
- **Primary params:** `{"step": 0.01, "stop_pips": 10, "tgt_pips": 15, "hold_bars": 8, "lookback": 8}`. Raw signals 423, accepted (non-overlapping) 423.
- **Gross (zero-cost) avg pips/trade:** 2023 0.12, 2024 -0.38 (t -0.11). **BASE avg:** -1.51 pips, win 36.9%.
- **Exit mix (BASE):** {'TARGET': 95, 'STOP': 226, 'TIME': 100, 'TARGET_GAP': 2}
- **Worst day (BASE, daily MTM):** $-4.84; max drawdown $100.71 (2.01% of $5,000).
- **Random-entry baseline (BASE, 40 sets):** mean $-104.49, p10 $-121.70, p90 $-82.57; strategy percentile 72.

| Symbol | 2023 n | 2023 $ | 2024 n | 2024 $ |
|---|---|---|---|---|
| AUDUSD | 56 | -8.75 | 31 | -5.34 |
| EURUSD | 53 | -16.39 | 24 | -11.93 |
| GBPUSD | 108 | -17.44 | 68 | -6.29 |
| NZDUSD | 57 | -14.70 | 26 | -12.66 |

2024 quarters (BASE $): Q1 -27.85 (n=43), Q2 0.00 (n=33), Q3 -3.90 (n=35), Q4 -4.47 (n=38)

Variants (sensitivity only):

- V1 `{"step": 0.005, "stop_pips": 10, "tgt_pips": 15, "hold_bars": 8, "lookback": 8}`: BASE n=834, 2023 $-113.93, 2024 $-64.83, STRESS $-376.44
- V2 `{"step": 0.01, "stop_pips": 14, "tgt_pips": 20, "hold_bars": 16, "lookback": 8}`: BASE n=420, 2023 $-72.55, 2024 $-33.73, STRESS $-194.74

**Decision: REJECT_DEV**. 2023 BASE net <= 0 or n < 30

## Uncertainty and multiple testing

- 27 BASE-cost configurations have been run so far, and every one is in TRIAL_LEDGER.csv. With that many trials, a single |t| above 3.11 is the minimum for a Bonferroni 5% claim. No configuration has come close on the positive side.
- Daily-horizon strategies (S001, S008) have few independent observations. Their t-stats are optimistic because overlapping-information trades are correlated.
- The broker timezone is inferred. If it is wrong, the session and fix strategies were tested at the wrong clock times.
- Costs are assumed. Several strategies (S003 especially) flip sign between the zero-cost diagnostic and BASE, so their verdict depends on the cost assumption. A cheaper real cost would not by itself justify them: S003's gross edge fell from 1.44 to 0.23 pips per trade between 2023 and 2024.
