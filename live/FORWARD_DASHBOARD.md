# Forward shadow dashboard (NO ORDERS, research only)

Generated 2026-12-15 04:14 UTC. Forward window starts 2026-12-14; data to n/a (no export yet).
ALL 7 ARE WATCH-ONLY (2026-12-15, TB-EXEC-005/006 audits): no challenge or capital use. B22/B23/B24 rest on 3-5 news dates (Search B + Search A audits); C22 fails 2013-17; C12/C20/CVM date-level t < 1.2. Shadow observations, NOT validated strategies. Cost model fx_costs v3 base tier; spreads = MetaQuotes-Demo broker proxy, not FundedNext.
Cost source: fallback (estimated: public raw-spread survey + M15 bar-minimum hour widening).

## 1. Long-run profitability (after-cost expectancy)

| Candidate | Engine | Closed | Open | Blocked | Mean net R | 95% CI | Cum R | Mean gross R | Mean exp. cost (pips) | Baseline 2018-24 mean R (n) | Divergence z | Gate (>=30, mean>0, t>=1.5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FWD-AFX1 | forward.py (daily) | 0 | 0 | 0 |  |  |  |  |  | +0.069 (78) |  | 0/30 trades |
| FWD-B23 | forward_b.py | 0 | 0 | 0 |  |  |  |  |  | +0.185 (98) |  | 0/30 trades |
| FWD-B24 | forward_b.py | 0 | 0 | 0 |  |  |  |  |  | +0.088 (337) |  | 0/30 trades |
| FWD-B22 | forward_b.py | 0 | 0 | 0 |  |  |  |  |  | +0.090 (475) |  | 0/30 trades |
| FWD-C12 | forward_m15.py | 0 | 0 | 0 |  |  |  |  |  | +0.170 (134) |  | 0/30 trades |
| FWD-C20 | forward_m15.py | 0 | 0 | 0 |  |  |  |  |  | +0.108 (189) |  | 0/30 trades |
| FWD-C22 | forward_m15.py | 0 | 0 | 0 |  |  |  |  |  | +0.091 (1093) |  | 0/30 trades |

Baseline = same rule on seen 2018-24 data (lane costs; B at fx_costs v2 base). Divergence z = (forward mean - baseline mean) / (baseline sd / sqrt(forward n)).
FWD-C22 counts each of its 6 legs as a trade (one correlated bet per week), so its t-stat overstates independence.

## 2. Challenge completion (Stellar Lite $5K, P1 +$400, P2 +$200)

Not scored until a candidate has >= 30 closed forward trades AND meets the gate; then shared/challenge_sim.py V4 (strict, exempt, maintenance inactivity) runs on the forward ledger. Historical V4 scores: shared/NEARMISS_CHALLENGE_SCORES_V4.csv.

## 3. Funded survival

Not scored (no candidate has passed the gate). Will use challenge_sim funded phase: breach odds of $200 daily / $4,600 static floor over 90 days.

## 4. Payout within 14 days

Historical: 0% for every candidate on every reward option (first reward needs funded trading days the streams cannot supply in 14 days). Forward: not applicable until a funded phase exists.

## Blocked signals

None in the forward window.

## Trades (latest 50)

No forward trades yet (forward bars start 2026-12-14; first runner pass after the Tuesday 15 Dec export).
