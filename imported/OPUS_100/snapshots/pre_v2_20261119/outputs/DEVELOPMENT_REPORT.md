# DEVELOPMENT REPORT (batches 1-2: S001-S030)

All numbers below were produced by executed code (`outputs/code/run_batch1.py`, `run_batch2.py`) on 2023-2024 M15 BID data, 0.01-lot USD-quote P&L, $5,000 paper balance, **modelled** costs (see ENGINE_AUDIT.md). 2022 was warm-up only. **No strategy is claimed profitable.** Candidates positive in both years under base and stress costs: S030 (see caveats on sample size below).

Variant selection used 2023 base-cost net P&L only; 2024 is reported as chronological out-of-sample for that frozen variant (a single 2023->2024 split, not rolling re-selection). Every variant is in TRIAL_LEDGER.csv.

## Summary (selected variant per idea)

| ID | family | variant | trades 23/24 | net$ base 23 | net$ base 24 | net$ stress 23 | net$ stress 24 | t-stat 23/24 (pips) | max daily-equity DD $ |
|---|---|---|---|---|---|---|---|---|---|
| S001 | Time-series momentum (multi-day trend persistence) | V2 {"L": 960, "hold": 96} | 318/331 | -77.46 | -16.7 | -110.11 | -58.24 | -0.64/0.1 | 193.06 |
| S002 | Range-regime mean reversion (z-score fade when efficiency ratio low) | V2 {"z": 2.5, "er": 0.25} | 1325/1265 | -155.04 | -221.95 | -292.05 | -350.41 | -0.92/-2.67 | 415.07 |
| S003 | Session-open liquidity breakout of Asian range | V2 {"h0": 10, "h1": 12, "sm": 0.75, "tm": 1.5} | 740/611 | -126.78 | -94.35 | -224.96 | -164.14 | -1.08/-1.01 | 222.68 |
| S004 | Volatility compression -> expansion breakout | V1 {"pct": 0.1, "tm": 1.5} | 880/924 | -223.51 | -246.32 | -349.19 | -347.14 | -2.97/-4.02 | 469.83 |
| S005 | Cross-pair relative value (USD-basket residual convergence) | V3 {"L": 32, "z": 2.5} | 264/273 | -29.25 | -47.43 | -66.7 | -83.18 | -0.26/-0.83 | 84.88 |
| S006 | Rolling time-of-day seasonality (causal t-stat gate) | V3 {"days": 60, "t": 3.0} | 1642/1628 | -117.44 | -192.63 | -336.36 | -438.78 | -0.09/-2.98 | 313.09 |
| S007 | Volatility-shock overreaction fade | V2 {"k": 3.5, "tm": 0.5} | 392/406 | -73.74 | -54.24 | -107.82 | -117.3 | -1.2/-0.8 | 148.29 |
| S008 | Fixing-window (London 16:00 fix) pre-fix drift | V2 {"mode": "rev", "hold": 4} | 681/681 | -62.75 | -5.75 | -136.75 | -84.7 | -0.44/1.45 | 125.94 |
| S009 | Failed breakout / liquidity-sweep of prior-day extreme | V2 {"x": 4, "w": 4} | 874/775 | -132.09 | -80.49 | -225.5 | -172.22 | -1.29/-0.64 | 236.53 |
| S010 | Trend-pullback continuation (EMA stack) | V2 {"pb": 48, "tm": 3.0} | 1043/1040 | -260.57 | -176.3 | -407.23 | -295.56 | -3.16/-2.25 | 443.35 |
| S011 | NY-open hour range breakout | V1 {"h1": 17, "sm": 0.75, "tm": 1.0} | 843/820 | -223.46 | -195.56 | -317.74 | -270.63 | -3.27/-3.39 | 424.02 |
| S012 | Weekend-gap fade (Monday open) | V1 {"g": 3, "sm": 2.0, "fill": 0.8} | 154/129 | 16.18 | -0.63 | -18.76 | -13.66 | 2.03/0.79 | 17.6 |
| S013 | Friday late-session position-squaring drift | V2 {"mode": "rev", "k": 0.5} | 99/93 | 2.61 | -19.47 | -8.49 | -29.92 | 0.68/-1.44 | 40.46 |
| S014 | EURUSD->GBPUSD lead-lag catch-up | V3 {"L": 4, "z": 2.0} | 20/21 | 13.01 | -13.03 | 11.53 | -16.42 | 1.46/-1.68 | 16.53 |
| S015 | AUD/NZD implied-cross spread reversion (2 legs) | V1 {"a": 0.002, "z": 2.0, "hold": 48} | 42/64 | -4.5 | -1.95 | -7.83 | -7.08 | -0.12/0.17 | 8.79 |
| S016 | Efficiency-ratio regime switch (trend vs fade channel breaks) | V1 {"hi": 0.3, "lo": 0.1} | 1811/1821 | -241.89 | -264.18 | -466.49 | -451.43 | -1.52/-2.32 | 565.81 |
| S017 | NR7 inside-bar breakout | V2 {"vol": true, "tm": 1.5} | 1335/1259 | -357.27 | -298.71 | -506.29 | -448.35 | -6.59/-6.16 | 655.98 |
| S018 | RSI(2) exhaustion reversal | V3 {"th": 5, "trend": true, "tm": 1.0} | 2073/2060 | -348.03 | -347.58 | -594.03 | -593.51 | -3.55/-4.74 | 695.74 |
| S019 | Round-number level rejection | V2 {"step": 100, "w": 2, "tm": 1.0} | 577/342 | -108.96 | -64.25 | -178.31 | -105.74 | -2.51/-1.96 | 185.03 |
| S020 | First-London-hour direction predicts next hours | V3 {"mode": "mom", "k": 1.0} | 260/221 | -4.32 | -51.13 | -32.15 | -78.22 | 0.56/-1.74 | 80.68 |
| S021 | US-afternoon -> Asian-session overnight drift | V3 {"mode": "mom", "k": 1.0} | 466/412 | -18.35 | -68.71 | -63.94 | -121.42 | 0.51/-2.0 | 106.59 |
| S022 | Tick-volume surge confirmed breakout | V3 {"k": 2.0, "tm": 2.0} | 836/607 | -49.42 | -206.83 | -162.75 | -272.18 | 0.14/-3.53 | 327.59 |
| S023 | Donchian multi-day channel trend | V3 {"N": 1920, "hold": 768} | 67/58 | -107.4 | 50.57 | -114.76 | 43.91 | -1.67/1.21 | 142.35 |
| S024 | Bollinger-inside-Keltner squeeze release (overlaps S004 family) | V2 {"kc": 1.2, "tm": 1.5} | 1510/1518 | -331.77 | -364.21 | -501.19 | -539.53 | -3.2/-4.75 | 699.24 |
| S025 | Realized-skewness reversal | V1 {"N": 96, "k": 0.5} | 334/335 | 129.93 | -10.6 | 106.88 | -48.61 | 2.0/0.23 | 86.45 |
| S026 | Variance-ratio autocorrelation regime switch | V2 {"d": 0.15} | 248/241 | 2.68 | -79.14 | -30.77 | -106.37 | 0.76/-3.15 | 92.99 |
| S027 | NY-open reversal of London-session move | V2 {"k": 1.5, "hold": 16} | 32/11 | -14.73 | 1.08 | -18.81 | 0.19 | -0.76/0.37 | 34.49 |
| S028 | Asian AUD/NZD move leads EUR/GBP London morning | V2 {"mode": "rev", "k": 0.5} | 360/390 | 27.47 | -94.98 | -4.07 | -123.46 | 1.45/-2.32 | 116.97 |
| S029 | Prior-week high/low breakout continuation | V1 {"x": 2, "tm": 1.5} | 297/295 | -98.58 | 16.48 | -127.52 | -16.34 | -0.99/0.57 | 168.74 |
| S030 | Month-end rebalancing window drift | V1 {"mode": "rev", "k": 0.5} | 22/30 | 16.78 | 18.03 | 14.37 | 14.69 | 2.05/1.79 | 10.1 |

## Benchmarks

- Do-nothing: $0 both years (balance stays $5,000).
- Passive buy-and-hold 0.01 lot per pair, net of one modelled spread, **excluding swap/carry** (no rates data):

| pair | 2023 $ | 2024 $ |
|---|---|---|
| AUDUSD | -0.16 | -62.42 |
| NZDUSD | -1.12 | -73.15 |
| EURUSD | 33.37 | -69.51 |
| GBPUSD | 65.09 | -21.22 |

## Per-currency after-cost results (base cost, net $)

| ID | pair | n 2023 | net 2023 | n 2024 | net 2024 |
|---|---|---|---|---|---|
| S001 | AUDUSD | 72 | -30.91 | 79 | -27.14 |
| S001 | NZDUSD | 70 | 11.42 | 80 | -3.01 |
| S001 | EURUSD | 94 | -31.38 | 88 | 23.46 |
| S001 | GBPUSD | 82 | -26.59 | 84 | -10.01 |
| S002 | AUDUSD | 311 | -64.26 | 304 | -40.43 |
| S002 | NZDUSD | 328 | -24.53 | 299 | -59.6 |
| S002 | EURUSD | 339 | 2.62 | 334 | -33.97 |
| S002 | GBPUSD | 347 | -68.87 | 328 | -87.95 |
| S003 | AUDUSD | 170 | -5.76 | 137 | -32.41 |
| S003 | NZDUSD | 150 | -41.42 | 149 | -39.31 |
| S003 | EURUSD | 194 | -28.75 | 129 | 3.71 |
| S003 | GBPUSD | 226 | -50.85 | 196 | -26.34 |
| S004 | AUDUSD | 239 | -36.39 | 239 | -37.13 |
| S004 | NZDUSD | 221 | -85.63 | 262 | -86.72 |
| S004 | EURUSD | 209 | -52.94 | 218 | -84.27 |
| S004 | GBPUSD | 211 | -48.55 | 205 | -38.2 |
| S005 | AUDUSD | 66 | -5.58 | 63 | -16.72 |
| S005 | NZDUSD | 68 | -7.53 | 68 | -5.86 |
| S005 | EURUSD | 67 | -8.01 | 69 | -13.29 |
| S005 | GBPUSD | 63 | -8.13 | 73 | -11.56 |
| S006 | AUDUSD | 570 | -16.12 | 369 | -55.92 |
| S006 | NZDUSD | 467 | -51.33 | 424 | -49.16 |
| S006 | EURUSD | 317 | -21.34 | 363 | -61.35 |
| S006 | GBPUSD | 288 | -28.65 | 472 | -26.2 |
| S007 | AUDUSD | 104 | 14.14 | 95 | -22.99 |
| S007 | NZDUSD | 82 | -27.54 | 89 | -13.96 |
| S007 | EURUSD | 106 | -27.54 | 106 | -0.35 |
| S007 | GBPUSD | 100 | -32.8 | 116 | -16.94 |
| S008 | AUDUSD | 166 | -19.39 | 175 | -0.58 |
| S008 | NZDUSD | 166 | -16.7 | 175 | -13.32 |
| S008 | EURUSD | 178 | -12.05 | 168 | 6.39 |
| S008 | GBPUSD | 171 | -14.61 | 163 | 1.76 |
| S009 | AUDUSD | 202 | -28.03 | 198 | -35.85 |
| S009 | NZDUSD | 225 | -47.09 | 190 | -22.66 |
| S009 | EURUSD | 211 | -7.23 | 180 | -0.4 |
| S009 | GBPUSD | 236 | -49.74 | 207 | -21.58 |
| S010 | AUDUSD | 273 | -72.97 | 259 | -59.85 |
| S010 | NZDUSD | 256 | -82.92 | 266 | -44.84 |
| S010 | EURUSD | 247 | -45.16 | 260 | -35.81 |
| S010 | GBPUSD | 267 | -59.52 | 255 | -35.8 |
| S011 | AUDUSD | 219 | -59.59 | 208 | -36.15 |
| S011 | NZDUSD | 209 | -88.45 | 199 | -59.79 |
| S011 | EURUSD | 217 | -24.17 | 207 | -40.14 |
| S011 | GBPUSD | 198 | -51.25 | 206 | -59.48 |
| S012 | AUDUSD | 40 | 6.09 | 29 | 2.31 |
| S012 | NZDUSD | 40 | 12.51 | 35 | -9.54 |
| S012 | EURUSD | 33 | -4.11 | 30 | -3.33 |
| S012 | GBPUSD | 41 | 1.69 | 35 | 9.93 |
| S013 | AUDUSD | 26 | -2.49 | 24 | -3.18 |
| S013 | NZDUSD | 27 | 2.45 | 27 | -8.85 |
| S013 | EURUSD | 22 | 0.91 | 21 | -4.12 |
| S013 | GBPUSD | 24 | 1.74 | 21 | -3.32 |
| S014 | AUDUSD | 0 | 0.0 | 0 | 0.0 |
| S014 | NZDUSD | 0 | 0.0 | 0 | 0.0 |
| S014 | EURUSD | 0 | 0.0 | 0 | 0.0 |
| S014 | GBPUSD | 20 | 13.01 | 21 | -13.03 |
| S015 | AUDUSD | 21 | -6.61 | 32 | 6.61 |
| S015 | NZDUSD | 21 | 2.11 | 32 | -8.56 |
| S015 | EURUSD | 0 | 0.0 | 0 | 0.0 |
| S015 | GBPUSD | 0 | 0.0 | 0 | 0.0 |
| S016 | AUDUSD | 469 | -53.83 | 465 | -45.09 |
| S016 | NZDUSD | 474 | -28.34 | 447 | -88.3 |
| S016 | EURUSD | 438 | -90.89 | 447 | -56.58 |
| S016 | GBPUSD | 430 | -68.83 | 462 | -74.21 |
| S017 | AUDUSD | 342 | -76.25 | 312 | -71.9 |
| S017 | NZDUSD | 303 | -83.47 | 310 | -107.15 |
| S017 | EURUSD | 366 | -97.75 | 317 | -65.48 |
| S017 | GBPUSD | 324 | -99.8 | 320 | -54.18 |
| S018 | AUDUSD | 530 | -62.08 | 490 | -88.98 |
| S018 | NZDUSD | 508 | -130.01 | 498 | -121.7 |
| S018 | EURUSD | 516 | -80.91 | 535 | -55.37 |
| S018 | GBPUSD | 519 | -75.03 | 537 | -81.53 |
| S019 | AUDUSD | 111 | -11.65 | 80 | -5.63 |
| S019 | NZDUSD | 122 | -11.56 | 59 | -16.81 |
| S019 | EURUSD | 127 | -38.75 | 73 | -7.6 |
| S019 | GBPUSD | 217 | -47.0 | 130 | -34.21 |
| S020 | AUDUSD | 51 | -5.37 | 41 | -18.46 |
| S020 | NZDUSD | 53 | -19.81 | 39 | -10.91 |
| S020 | EURUSD | 80 | 9.16 | 78 | 3.38 |
| S020 | GBPUSD | 76 | 11.7 | 63 | -25.14 |
| S021 | AUDUSD | 110 | -7.43 | 100 | -2.08 |
| S021 | NZDUSD | 86 | 8.96 | 98 | -22.97 |
| S021 | EURUSD | 136 | -3.92 | 106 | -22.02 |
| S021 | GBPUSD | 134 | -15.96 | 108 | -21.64 |
| S022 | AUDUSD | 216 | -8.25 | 160 | -49.65 |
| S022 | NZDUSD | 117 | -25.15 | 178 | -73.89 |
| S022 | EURUSD | 258 | 6.91 | 140 | -62.27 |
| S022 | GBPUSD | 245 | -22.93 | 129 | -21.02 |
| S023 | AUDUSD | 16 | -22.03 | 14 | 21.85 |
| S023 | NZDUSD | 16 | -36.61 | 15 | 31.65 |
| S023 | EURUSD | 17 | -34.7 | 16 | -8.52 |
| S023 | GBPUSD | 18 | -14.06 | 13 | 5.59 |
| S024 | AUDUSD | 396 | -71.76 | 379 | -77.12 |
| S024 | NZDUSD | 367 | -126.31 | 356 | -108.05 |
| S024 | EURUSD | 368 | -50.18 | 391 | -89.29 |
| S024 | GBPUSD | 379 | -83.52 | 392 | -89.75 |
| S025 | AUDUSD | 85 | 77.06 | 84 | -16.53 |
| S025 | NZDUSD | 78 | 45.5 | 77 | -11.87 |
| S025 | EURUSD | 93 | -6.89 | 88 | 15.37 |
| S025 | GBPUSD | 78 | 14.26 | 86 | 2.43 |
| S026 | AUDUSD | 52 | -1.11 | 57 | -16.72 |
| S026 | NZDUSD | 48 | -14.76 | 47 | -25.82 |
| S026 | EURUSD | 66 | -2.86 | 93 | -9.4 |
| S026 | GBPUSD | 82 | 21.41 | 44 | -27.2 |
| S027 | AUDUSD | 7 | 0.41 | 2 | -2.46 |
| S027 | NZDUSD | 4 | -5.58 | 1 | -1.91 |
| S027 | EURUSD | 11 | -4.68 | 5 | 2.57 |
| S027 | GBPUSD | 10 | -4.88 | 3 | 2.88 |
| S028 | AUDUSD | 0 | 0.0 | 0 | 0.0 |
| S028 | NZDUSD | 0 | 0.0 | 0 | 0.0 |
| S028 | EURUSD | 184 | 0.21 | 199 | -33.07 |
| S028 | GBPUSD | 176 | 27.26 | 191 | -61.91 |
| S029 | AUDUSD | 69 | -48.04 | 68 | 25.57 |
| S029 | NZDUSD | 90 | -35.18 | 72 | -1.27 |
| S029 | EURUSD | 68 | -33.15 | 71 | -11.38 |
| S029 | GBPUSD | 70 | 17.79 | 84 | 3.56 |
| S030 | AUDUSD | 6 | 0.56 | 7 | 2.05 |
| S030 | NZDUSD | 5 | 5.67 | 8 | -0.05 |
| S030 | EURUSD | 7 | 3.77 | 8 | 6.36 |
| S030 | GBPUSD | 4 | 6.78 | 7 | 9.67 |

## Uncertainty and multiple testing

- Ledger rows: 180 (= 90 variant trials x 2 cost scenarios; 30 ideas x 3 pre-declared variants = 90 parameter trials).
- Only 2 years of data: one sample of regimes (2023 and 2024 USD paths).
- Candidates positive in both years under base and stress: S030. With 90 trials, several spuriously positive t-stats (|t|>2) are expected by chance (about 1 in 20 per test, and 2023 selection among 3 variants inflates the best-of-3 2023 figure). A 2023 'win' that fails in 2024 (e.g. S025, S012, S028, S014) is exactly what overfitting looks like.
- Positive-in-both-years candidates have tiny samples; for instance S030 has ~24 month-ends x 4 pairs, its mirror variant (momentum) loses, and the economic variable in the source paper (equity returns) is not available. S030 is at most a hypothesis to test on new data.
- Several negative t-stats beyond -2 (e.g. S004, S010, S017, S018, S024) are systematically **losing** rules after cost (mostly cost drag on small stops); their reversals were NOT traded (that would be p-hacking after the fact).
- Pip-based t-stats treat trades as independent; overlapping/clustered signals across pairs (USD factor) make true significance weaker.
- Costs are hypotheses, not broker terms. Gross (zero-cost) results are not reported as profitability.
