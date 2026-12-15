# DEVELOPMENT REPORT (internal development backtest, NOT a profitability claim)

Model: Sonnet 5.5. Data: 4 USD pairs, M15 BID, 2023-01-01..2024-12-31 for P&L (2022 warm-up only). Costs modelled (hypotheses): spread EUR 0.8/GBP 1.1/AUD 1.1/NZD 1.6 pips (x2 at broker hours 23-00), slippage 0.1 pip per side; stress 1.5x (+0.3p slip, $0.07 commission) and 2x (+0.5p, $0.14). 0.01 lot = $0.10/pip, paper balance $5,000, one position per strategy-symbol, no compounding, no swap/financing. Not tick-based.

## Headline

- Candidates implemented and tested: 20. Survived all development gates: **0**. Every one of the 20 tested candidates was rejected under the pre-declared rule (see decision column). No strategy is claimed profitable.

- Selected configs positive in BOTH years at base cost: ['S010']. Each of these still fails at least one gate (see rejection reasons); with 89 variants tried, a few positive-looking results are expected by chance.

## Per-strategy results (selected variant, base cost, closed + daily-floating equity)

| ID | Name | Params | n2023 | n2024 | Net$ 2023 | Net$ 2024 | Exp pips 2023 | Exp pips 2024 | PF 23/24 | Win% 23/24 | MaxDD$ 23/24 | Sharpe(d) 23/24 | Net$ @1.5x (23+24) | Net$ @2x (23+24) | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S001 | Daily TSMOM | {"N": 10} | 1036 | 1040 | -239.2 | -163.1 | -2.31 | -1.57 | 0.89/0.90 | 48/48 | 391.6/211.0 | -1.03/-0.84 | -845.2 | -1,302.0 | REJECT |
| S002 | Low-activity-hours z-score fade | {"L": 16, "k": 3.0} | 256 | 222 | 24.3 | -47.8 | 0.95 | -2.15 | 1.17/0.63 | 56/46 | 25.1/47.8 | 1.16/-3.24 | -98.6 | -175.3 | REJECT |
| S003 | Post-London-fix reversal of cross-pair USD move | {"W": 8, "k": 0.5} | 537 | 599 | -119.1 | -124.3 | -2.22 | -2.07 | 0.69/0.62 | 47/42 | 136.1/143.1 | -2.75/-3.58 | -417.9 | -594.6 | REJECT |
| S004 | Compression percentile breakout | {"W": 12, "pct": 0.2} | 1578 | 1607 | -403.0 | -390.7 | -2.55 | -2.43 | 0.63/0.58 | 33/30 | 410.5/390.7 | -7.15/-8.40 | -1,319.0 | -1,862.1 | REJECT |
| S005 | Asian-range breakout at London open | {"b": 0.25, "tm": 1.5} | 523 | 501 | -82.0 | -107.3 | -1.57 | -2.14 | 0.87/0.77 | 37/34 | 104.2/127.3 | -1.19/-2.20 | -338.2 | -502.2 | REJECT |
| S006 | AUD/NZD lead-lag catch-up | {"L": 2, "k": 1.0} | 449 | 425 | -40.3 | -55.5 | -0.90 | -1.31 | 0.82/0.71 | 47/44 | 48.1/60.5 | -2.65/-4.97 | -260.7 | -415.0 | REJECT |
| S007 | Wide-range shock-bar continuation / fade | {"m": 5.0, "mode": "fade"} | 189 | 207 | -14.6 | 18.1 | -0.77 | 0.87 | 0.93/1.11 | 50/50 | 33.0/48.9 | -0.42/0.63 | -57.0 | -112.1 | REJECT |
| S008 | Same-slot persistence | {"D": 20, "thr": 3.0} | 1316 | 1407 | -91.9 | -140.5 | -0.70 | -1.00 | 0.64/0.50 | 38/32 | 97.4/141.4 | -4.92/-7.23 | -740.5 | -1,243.7 | REJECT |
| S009 | Average-daily-range exhaustion fade | {"m": 0.8, "sm": 0.5} | 310 | 291 | -10.5 | -18.7 | -0.34 | -0.64 | 0.97/0.92 | 49/48 | 57.1/47.0 | -0.20/-0.52 | -128.1 | -238.6 | REJECT |
| S010 | Monday weekend-gap fade | {"g": 5, "tf": 0.5} | 95 | 81 | 28.5 | 2.7 | 3.00 | 0.33 | 2.42/1.10 | 81/68 | 2.8/9.7 | 7.79/0.64 | -9.7 | -56.6 | REJECT |
| S011 | Donchian N-day channel breakout | {"N": 3} | 472 | 488 | -171.3 | -133.7 | -3.63 | -2.74 | 0.82/0.82 | 47/46 | 207.0/180.8 | -1.17/-1.07 | -478.4 | -644.2 | REJECT |
| S012 | Efficiency-ratio gated continuation | {"L": 96, "thr": 0.3} | 360 | 317 | -18.0 | -119.1 | -0.50 | -3.76 | 0.93/0.51 | 48/37 | 36.8/119.1 | -0.79/-5.94 | -260.4 | -382.4 | REJECT |
| S013 | USD-factor momentum | {"N": 10, "thr": 0.5} | 410 | 424 | -132.2 | -26.3 | -3.22 | -0.62 | 0.83/0.96 | 49/48 | 233.5/121.1 | -1.32/-0.29 | -336.1 | -523.5 | REJECT |
| S014 | Rank winner/loser among 4 pairs | {"N": 20} | 518 | 520 | -120.5 | -195.9 | -2.33 | -3.77 | 0.88/0.78 | 46/46 | 128.6/203.0 | -1.70/-3.37 | -549.4 | -773.2 | REJECT |
| S015 | H4 EMA slope | {"span": 20, "thr": 0.2} | 569 | 601 | -93.3 | -125.9 | -1.64 | -2.09 | 0.81/0.70 | 46/46 | 107.1/126.0 | -1.55/-3.26 | -422.1 | -627.1 | REJECT |
| S016 | Follow the first H hours of the week | {"H": 8, "thr": 0.2} | 89 | 80 | -55.5 | -7.8 | -6.23 | -0.98 | 0.59/0.92 | 42/46 | 84.6/25.5 | -3.41/-0.60 | -92.2 | -127.1 | REJECT |
| S017 | Consecutive hourly runs | {"R": 4} | 1609 | 1620 | -195.8 | -306.9 | -1.22 | -1.89 | 0.78/0.60 | 46/41 | 198.1/309.3 | -3.32/-6.95 | -1,057.4 | -1,605.6 | REJECT |
| S018 | H4 trend pullback to EMA | {"span": 10, "deep": 0.0} | 1132 | 1158 | 15.2 | -12.8 | 0.13 | -0.11 | 1.01/0.99 | 52/50 | 92.9/85.6 | 0.13/-0.13 | -371.9 | -766.2 | REJECT |
| S019 | Prior-day extreme breakout, vol-ratio gated | {"g": 1.0, "b": 0.1} | 701 | 667 | -66.7 | -159.2 | -0.95 | -2.39 | 0.93/0.78 | 45/42 | 97.5/175.0 | -0.54/-1.83 | -441.2 | -686.1 | REJECT |
| S020 | Prior-week high/low breakout | {"sf": 0.3, "hold": 96} | 199 | 214 | -133.2 | -9.7 | -6.69 | -0.46 | 0.65/0.97 | 43/44 | 147.5/79.5 | -2.26/-0.18 | -228.4 | -292.8 | REJECT |

Rejection reasons:

- **S001**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-2.03, p_adj=1.000, trials=52)
- **S002**: REJECT: 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-0.87, p_adj=1.000, trials=52)
- **S003**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-5.86, p_adj=0.000, trials=52)
- **S004**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-12.66, p_adj=0.000, trials=52)
- **S005**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-2.65, p_adj=0.421, trials=52)
- **S006**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-3.38, p_adj=0.037, trials=52)
- **S007**: REJECT: 2023 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=0.07, p_adj=1.000, trials=52)
- **S008**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-10.42, p_adj=0.000, trials=52)
- **S009**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-0.53, p_adj=1.000, trials=52)
- **S010**: REJECT: sample<100/yr (n2023=95, n2024=81); negative at 1.5x cost stress; not significant after multiple-test adj (t=2.74, p_adj=0.316, trials=52)
- **S011**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-2.38, p_adj=1.000, trials=89)
- **S012**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-3.45, p_adj=0.050, trials=89)
- **S013**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-1.35, p_adj=1.000, trials=89)
- **S014**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-2.27, p_adj=1.000, trials=89)
- **S015**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-3.41, p_adj=0.057, trials=89)
- **S016**: REJECT: sample<100/yr (n2023=89, n2024=80); 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-1.65, p_adj=1.000, trials=89)
- **S017**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-8.29, p_adj=0.000, trials=89)
- **S018**: REJECT: 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=0.02, p_adj=1.000, trials=89)
- **S019**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-2.24, p_adj=1.000, trials=89)
- **S020**: REJECT: 2023 base expectancy<=0; 2024 base expectancy<=0; negative at 1.5x cost stress; not significant after multiple-test adj (t=-1.99, p_adj=1.000, trials=89)

## Per-currency net USD (base cost) 2023 / 2024

| ID | AUDUSD | NZDUSD | EURUSD | GBPUSD |
|---|---|---|---|---|
| S001 | -124.2 / -51.8 (n=259/260) | -111.9 / -40.7 (n=259/260) | 73.0 / -21.6 (n=259/260) | -76.0 / -49.0 (n=259/260) |
| S002 | 10.1 / -21.4 (n=95/78) | -9.8 / -14.3 (n=71/60) | -1.2 / -8.9 (n=39/47) | 25.3 / -3.1 (n=51/37) |
| S003 | -25.8 / -39.6 (n=134/150) | -40.4 / -39.8 (n=135/153) | -21.9 / -2.9 (n=133/149) | -30.9 / -42.0 (n=135/147) |
| S004 | -63.1 / -95.1 (n=417/424) | -116.6 / -136.6 (n=438/463) | -76.8 / -75.4 (n=371/364) | -146.5 / -83.5 (n=352/356) |
| S005 | -5.5 / -42.7 (n=101/85) | 1.9 / -18.2 (n=79/69) | -28.1 / -38.5 (n=168/173) | -50.3 / -7.9 (n=175/174) |
| S006 | -50.1 / -23.8 (n=228/217) | 9.7 / -31.7 (n=221/208) | 0.0 / 0.0 (n=0/0) | 0.0 / 0.0 (n=0/0) |
| S007 | 0.8 / 0.9 (n=46/45) | 19.9 / 3.1 (n=40/52) | -9.0 / 1.5 (n=58/56) | -26.3 / 12.7 (n=45/54) |
| S008 | -19.0 / -36.4 (n=364/326) | -39.3 / -60.0 (n=340/393) | -17.2 / -24.8 (n=263/307) | -16.4 / -19.3 (n=349/381) |
| S009 | -9.3 / -9.1 (n=77/68) | 3.1 / -22.8 (n=72/69) | -10.5 / -3.9 (n=81/79) | 6.1 / 17.1 (n=80/75) |
| S010 | 3.2 / 2.8 (n=22/15) | 6.5 / -3.9 (n=29/23) | 3.6 / -2.4 (n=17/19) | 15.2 / 6.1 (n=27/24) |
| S011 | -51.7 / -22.5 (n=122/120) | -62.5 / -41.5 (n=116/131) | -27.1 / -28.9 (n=119/115) | -29.9 / -40.9 (n=115/122) |
| S012 | -9.6 / -29.6 (n=94/73) | 1.9 / -37.4 (n=93/76) | 7.1 / -12.3 (n=97/83) | -17.3 / -39.8 (n=76/85) |
| S013 | -20.9 / -25.5 (n=104/107) | -11.5 / -12.7 (n=101/103) | -18.3 / 4.6 (n=101/107) | -81.5 / 7.4 (n=104/107) |
| S014 | -24.3 / -46.6 (n=128/159) | -68.6 / -8.8 (n=144/133) | -7.6 / 12.1 (n=128/108) | -20.1 / -152.7 (n=118/120) |
| S015 | -37.9 / -11.6 (n=141/135) | -2.8 / -28.3 (n=116/153) | -4.0 / -34.2 (n=162/161) | -48.5 / -51.8 (n=150/152) |
| S016 | -11.4 / 1.6 (n=28/26) | -12.8 / -1.7 (n=29/22) | -14.4 / -7.9 (n=16/15) | -16.9 / 0.2 (n=16/17) |
| S017 | -51.7 / -60.9 (n=403/412) | -78.3 / -134.8 (n=396/450) | -19.5 / -29.6 (n=395/367) | -46.2 / -81.6 (n=415/391) |
| S018 | 16.2 / 17.6 (n=286/304) | 0.8 / 0.2 (n=300/288) | 30.9 / -14.3 (n=267/282) | -32.7 / -16.3 (n=279/284) |
| S019 | -40.0 / -17.3 (n=172/157) | -63.5 / -29.2 (n=175/165) | 14.6 / -90.6 (n=176/177) | 22.2 / -22.1 (n=178/168) |
| S020 | -40.2 / 31.6 (n=48/55) | -37.4 / -27.4 (n=50/56) | -23.7 / -4.5 (n=52/51) | -31.9 / -9.4 (n=49/52) |

## 2024 chronological validation by quarter (config frozen from 2023-only selection), net USD base cost (n)

| ID | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| S001 | -81.4 (256) | -105.4 (260) | 77.6 (264) | -53.9 (260) |
| S002 | -12.0 (56) | 4.7 (56) | -15.9 (56) | -24.7 (54) |
| S003 | -40.6 (137) | -53.7 (172) | 4.2 (134) | -34.2 (156) |
| S004 | -143.9 (411) | -73.0 (392) | -80.4 (386) | -93.4 (418) |
| S005 | -35.9 (121) | -13.7 (110) | -32.8 (136) | -25.0 (134) |
| S006 | -8.9 (89) | -16.1 (100) | -19.1 (163) | -11.4 (73) |
| S007 | 56.4 (51) | -8.2 (60) | -16.0 (55) | -14.1 (41) |
| S008 | -41.7 (397) | -40.6 (342) | -41.3 (374) | -16.8 (294) |
| S009 | -7.4 (62) | 5.0 (68) | -8.7 (89) | -7.6 (72) |
| S010 | 3.4 (13) | 1.1 (23) | 4.0 (18) | -5.8 (27) |
| S011 | -93.5 (117) | -60.7 (116) | 54.9 (137) | -34.4 (118) |
| S012 | -24.6 (67) | -53.4 (119) | -23.5 (83) | -17.6 (48) |
| S013 | -62.5 (56) | -50.4 (92) | 61.4 (136) | 25.2 (140) |
| S014 | -80.2 (128) | -37.3 (130) | -20.6 (132) | -57.8 (130) |
| S015 | -56.7 (122) | -21.4 (142) | -20.9 (199) | -26.8 (138) |
| S016 | 3.6 (20) | -17.8 (19) | 20.7 (22) | -14.4 (19) |
| S017 | -97.8 (401) | -60.7 (409) | -73.2 (434) | -75.3 (376) |
| S018 | -43.1 (313) | -0.4 (285) | 23.7 (258) | 6.9 (302) |
| S019 | -87.5 (156) | -23.1 (170) | -11.0 (171) | -37.5 (170) |
| S020 | 12.4 (45) | -44.5 (58) | 16.1 (56) | 6.2 (55) |

## Benchmarks

- Do-nothing: $0.00 in every period (no risk, no cost).
- Passive buy-and-hold 0.01 lot, price change only (no swap, no spread; $): AUDUSD: 2023 -0.06, 2024 -62.32; NZDUSD: 2023 -0.98, 2024 -73.01; EURUSD: 2023 +33.44, 2024 -69.44; GBPUSD: 2023 +65.19, 2024 -21.12
- Do-nothing is the reference: a strategy must beat $0 in both years after costs. S010 (95/81 trades, $+28.5/$+2.7) - these are the only ones positive in both years; see rejection reasons. All others lost money in at least one year at base cost.

## Multiple testing and uncertainty

- Idea count tested: 20. Parameter-variant trials logged: **89** (TRIAL_LEDGER.csv, all kept, including rejected). The p-value adjustment is a simple Bonferroni across all variants tried so far (normal approx. of the trade-level t-stat, ignoring overlap and fat tails, so only indicative). Variants positive in both years at base cost: 6 of 89; at 1.5x costs: 1. A few such results are expected from chance alone.
- Per-trade t-stats treat trades as independent; M15 trades on four correlated USD pairs are not. True uncertainty is larger than shown.
- 2024 is not a pristine test: it is shown in the ledger for every variant and informed our judgement of which ideas to continue.
- Risk of ruin: with 0.01 lot and $5,000 paper balance the maximum drawdowns above (all well under $500) are small relative to balance, but this is because exposure is tiny, not because the rules are good; negative expectancy guarantees eventual loss.

## Beginner notes: what the rules mean and why they failed

- **S001 Daily TSMOM** - Idea: A currency that rose over the last N days keeps drifting the same way over the next day. Entry: At 00:15 broker (first bar of the day) BUY if close[d-1] > close[d-1-N] else SELL. Could fail because: Range-bound / reversing markets; costs small vs ~70p stops but drift is weak.
- **S002 Low-activity-hours z-score fade** - Idea: In thin Asian-hours trading, price stretches that are due to temporary liquidity imbalance revert. Entry: Broker 00:00-07:45 only: SELL if z>=k, BUY if z<=-k. Could fail because: Trending breakouts out of the Asian session; news in thin markets.
- **S003 Post-London-fix reversal of cross-pair USD move** - Idea: Dealers who absorbed USD demand into the 4pm London fix reverse after it, so pre-fix USD moves fade. Entry: At 18:00 broker, fade the USD move on pairs that moved with the factor. Could fail because: Broker clock/DST mismatch (UK vs US DST weeks); reversal faster than M15; retail costs.
- **S004 Compression percentile breakout** - Idea: After unusually narrow ranges, price breaks out and trends (volatility clustering). Entry: First close beyond narrow box -> trade the break. Could fail because: False breakouts in chop; costs vs small box widths.
- **S005 Asian-range breakout at London open** - Idea: London liquidity arrival releases the Asian-session compression directionally. Entry: First 09:00-11:45 close beyond range (+buffer). Could fail because: Wrong London-open hour (broker clock unverified); fake-outs.
- **S006 AUD/NZD lead-lag catch-up** - Idea: Highly correlated pairs adjust at slightly different speeds; the lagger catches up. Entry: Buy/sell the lagging pair in the direction of the leader when gap>=k. Could fail because: Spread cost > catch-up size; correlation breakdown.
- **S007 Wide-range shock-bar continuation / fade** - Idea: Bars far wider than usual closing at an extreme either continue (information) or overshoot (liquidity). Entry: Trade (or fade) in the bar direction. Could fail because: News whipsaw; wide spreads at the shock.
- **S008 Same-slot persistence** - Idea: The return sign of a given 15-min slot persists over days (Heston et al. equities). Entry: Trade the next bar in the direction of the mean if |t|>=thr. Could fail because: FX has no clear schedule-driven flows; each trade pays full spread for a fraction of a pip edge.
- **S009 Average-daily-range exhaustion fade** - Idea: When the day has already moved ~1 ADR from open, further extension is less likely. Entry: Broker 15:00-21:00: fade if |move|>=m x ADR. Could fail because: Trend days.
- **S010 Monday weekend-gap fade** - Idea: Weekend-open gaps partially fill. Entry: After first Monday bar fade gap >= g pips. Could fail because: Gaps that are real news repricings; wide Monday-open spreads.
- **S011 Donchian N-day channel breakout** - Idea: Close beyond the prior N completed days high/low starts a multi-day move. Entry: First close beyond channel (once per day per side). Could fail because: False breakouts in range markets.
- **S012 Efficiency-ratio gated continuation** - Idea: Smooth directional moves (high efficiency ratio) persist a short while; noisy ones do not. Entry: Trade direction of net move when ER>=thr. Could fail because: Reversals right after smooth moves.
- **S013 USD-factor momentum** - Idea: A USD move common to all four pairs reflects USD-wide flow that persists. Entry: Trade pairs that moved with the USD factor at day start. Could fail because: Pair-specific shocks (EUR/GBP vs AUD/NZD) dominate.
- **S014 Rank winner/loser among 4 pairs** - Idea: Buy the strongest, sell the weakest USD pair of the last N days. Entry: Daily: BUY top-ranked, SELL bottom-ranked. Could fail because: Only 4 highly correlated majors.
- **S015 H4 EMA slope** - Idea: A rising/falling H4 EMA marks a persistent 4-hour trend. Entry: At H4 block end, trade EMA slope if |slope|>=thr. Could fail because: MA-rule decay (R05); chop.
- **S016 Follow the first H hours of the week** - Idea: The direction set in the first hours after the weekly open persists through Monday. Entry: Follow the move if >= thr x daily range. Could fail because: Gap fades; few trades.
- **S017 Consecutive hourly runs** - Idea: R successive same-direction hourly closes signal order-splitting that continues. Entry: Trade run direction after R consecutive hours. Could fail because: Bid-ask/liquidity reversal (R11).
- **S018 H4 trend pullback to EMA** - Idea: Buy dips to the H4 EMA in an uptrend (sell rallies in a downtrend). Entry: Once per H4 block when price touches EMA (or 0.5 range beyond). Could fail because: Trend reversals.
- **S019 Prior-day extreme breakout, vol-ratio gated** - Idea: Breaks of yesterday high/low continue when short-term volatility is above normal. Entry: First close beyond prior-day extreme (+buffer). Could fail because: Fake-outs.
- **S020 Prior-week high/low breakout** - Idea: Breaks of last week range extreme start multi-day trends. Entry: First close beyond prior-week extreme per week. Could fail because: Few trades; false breaks.
