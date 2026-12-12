# PREREG C6 — M80 rebuild: risk-currency reversal after US equity moves, fewer legs, big moves only (thread C, 2026-12-12)
## Origin and honest disclosure
- M80 (TRUE OPUS 100, sealed ed9539d8, 2018-2024): sell risk FX / buy havens against the prior US500 day, 4 legs at 0.01 lot, 01:00-22:45 server. Gross +$822, twin z 2.31 (MC p 0.01), but costs -$1,524 -> net -$702. Real gross edge, killed by 4 legs of cost (~$0.46 gross vs ~$0.85 cost per 4-leg trade).
- The idea itself came from M79 (2012-2017, follow = z -3.24). So the DIRECTION is known in both periods. What is new and untested: (a) one cross leg (AUDJPY) that carries the risk-on and haven effect in a single spread, (b) trading only big equity moves, where gross per trade should scale with the move while cost per trade stays fixed, (c) an ATR-sized catastrophic stop so risk can be set in R, (d) entries/exits outside the 20:00-01:00 UTC rollover window.
- Because the direction was seen, a pass here is a CANDIDATE only; the real exam is the sealed 2025+ holdout and the shadow forward test.
## Data
thread-c/data/mt5_fx (AUDUSD, NZDUSD, USDJPY, USDCHF 2012-2024, US500 2012-2015 daily bars, from laptop MT5 hist, SHA256.txt) + thread-c/data/mt5_idx US500 2016-2024 + strategy-research/data/mt5_newsymbols AUDJPY, CADJPY 2012-2024. BID bars + spread_points, server UTC+2/+3.
## Signal
r_d = US500 close of server day d / close of previous server day - 1 (server-day daily bars). z_d = r_d / stdev(r over the previous 60 server days). Trade on the next FX server day after d.
## Entry / exit
- Entry at the open of the first M15 bar at/after 04:00 server time (01:00-02:00 UTC). Exit at the open of the first bar at/after 22:00 server time (19:00-20:00 UTC) on the entry day (T1) or the next FX day (T2).
- Direction against the equity move: r>0 -> SELL AUDJPY, CADJPY, AUDUSD, NZDUSD, USDJPY, USDCHF; r<0 -> BUY.
- Catastrophic stop per leg: 2 x ATR20 of the leg's daily (server-day) bars known at entry; R = P&L / (sum of leg stop risks). Legs equal-risk. Feasibility at $37.50: each leg's 0.01-lot stop risk <= $37.50 / n_legs, else the trade is skipped.
## Costs (FundedNext view, as lane A search_b8/core)
Per leg: spread max(bar spread, table) with table AUDJPY/CADJPY 2.0, AUDUSD 1.2, NZDUSD 1.6, USDJPY 1.0, USDCHF 1.6 pips; slippage 0.3 pip/side; commission $0.14 per 0.01 lot round trip; extra 1 pip if stopped; T2 swap -0.5 pip per night (x3 when the night includes Wed->Thu). Stress: spread x1.5, slippage x5/3, extra stop 2 pips, swap x1.5.
## Variants (18)
Leg set L in {AJ = AUDJPY only, XJ2 = AUDJPY + CADJPY, M4 = original 4 majors} x q in {0, 1.0, 1.5} (trade only if |z| >= q) x T in {T1, T2}.
## Periods
D = 2012-09-01..2017-12-31 (M79 era, direction seen). V = 2018-01-01..2024-12-31 (M80 era; 4-leg q=0 T1-like version seen, others not). 2025+ sealed.
## Gates (all on V unless stated; Holm over 18 variants for G1)
- G1: mean net R > 0 under base and stress; month-clustered t >= 2 (Holm-adjusted p <= 0.05).
- G2: random-direction twin test (1,000 flips of the trade signs, seed 20261212, net of costs): p <= 0.05.
- G3: >= 5 of 7 V calendar years net positive (base).
- G4: D mean net R > 0 (base).
- G5: shared challenge_sim bootstrap at $37.50 (365 days): pass both phases >= 2x the zero-edge reference at the same trade rate and breach <= 25%.
- Report for every variant: net $ at $37.50/trade, max drawdown $, trades/month, pass and breach odds, median days to pass.
- Pass all -> candidate for 2025+ holdout + forward shadow. Otherwise NO-GO. No changes after hashing.
