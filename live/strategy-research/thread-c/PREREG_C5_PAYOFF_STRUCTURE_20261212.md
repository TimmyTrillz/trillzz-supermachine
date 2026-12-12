# PREREG C5 — Payoff-structure engineering on low-cost index brackets (thread C, 2026-12-12)
## Idea
A challenge + funded account is a call option: losses are capped at the fee (and the $400 floor per account), while 80% of funded profits are paid out and the balance is reset to $5,000 after each payout. The iid model (code/c5_payoff.py, results/C5_payoff_iid.txt) shows that EV per 24 months with re-buys is positive even at zero market edge when skew is high (W=2, r=$37.50: +$235; at -0.05 R edge: -$10), and negative at -0.10 R. So the question is empirical: can a low-cost bracket on real index data, with realistic costs, gaps and autocorrelation, keep the net edge near zero and turn the structure into positive EV?
## Data
thread-c/data/mt5_idx US500, US30, DE40 M15 (BID + spread_points, server UTC+2/+3, converted with search/core.to_utc). Only true-M15 years: D = 2018-01-01..2020-12-31, V = 2021-01-01..2024-12-31. 2025+ sealed.
## Rules (all variants)
- One entry per instrument per trading day at a fixed cash-hours time: US500/US30 15:00 UTC, DE40 09:00 UTC (first M15 bar at/after that time; enter at its open). Skip if a position on that instrument is open.
- Stop = k x ATR20 of UTC-day daily bars known at the prior close; target = W x stop; time cap 5 trading days (exit at open of the first bar >= cap time). Same-bar stop and target: assume stop first.
- Sizing: units = floor(r / stopd / 0.1) x 0.1 (0.01 lot = 0.1 units = $0.1/pt); skip if 0. Max 3 open (one per instrument).
- Costs (core.py table): spread max(bar spread, 0.6/2.5/1.5 pts) once per round trip, slippage 0.15/0.6/0.4 pts per side, extra stop slippage 0.6/2.5/1.5 pts; financing 6%/yr of notional per night, both sides. Stress = 2x spread, slippage and financing.
## Variants (36)
Direction D in {RAND (deterministic hash of date+symbol, fixed seed), LONG, TREND (sign of prior close vs SMA50)} x k in {0.5, 1.0} x W in {1, 2, 3} x r in {25, 37.5}.
## Scoring
Per variant: daily $ P&L series (realized at exits) + count of open positions. Payoff simulator code/c5_struct.py: challenge P1 +$400, P2 +$200, min 5 trading days per phase, static floor $4,600, daily loss $200 counting each open trade at its stop; funded option 1 (first payout after 15 trading days, then every 10; withdraw 80% of profit above $5,000 and reset; fee $32.99 per attempt, refunded at 3rd payout); re-buy after any breach; horizon 504 trading days. Paths = block bootstrap of whole calendar months from the period's daily series (5,000 paths, seed 7).
Metrics: EV$ per 24 months, P(profit), mean attempts, mean R/trade.
## Selection and gates
- Selection: the single variant with the highest D EV$ under STRESS costs, r restricted to 25 (live cap) and separately r=37.5 (research cap): two selected variants.
- G1: selected variant V EV$ > 0 under base AND stress costs.
- G2: V P(profit over 24 m) >= 50% (base costs).
- G3: V mean R/trade under stress >= -0.06 (structure only works near zero edge).
- G4: the RAND twin with the same k, W, r also has V EV$ > 0 under base costs (shows the result is structural, not a lucky direction rule); if the selected variant is RAND itself, G4 = G1.
- Pass all -> candidate for the one-time 2025+ holdout and the shadow forward test. Otherwise NO-GO.
## Known limits
Funded-stage behaviour by the firm (KYC, payout denial, gambling rule) is not modelled; risk per trade is ordinary (0.5-0.75%), not all-in. Live cap remains $25/trade unless the owner approves otherwise.
