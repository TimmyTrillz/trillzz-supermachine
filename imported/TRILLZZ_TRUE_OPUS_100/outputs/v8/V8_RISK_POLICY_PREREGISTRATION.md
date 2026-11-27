# V8 risk-policy preregistration (sealed before any v8 strategy P&L was computed)

Written 2026-11-20 ~15:14Z by claude-opus-5-5. Before this file was sealed, **no strategy P&L had been computed
under engine v8**:
- the adversarial tests use synthetic data only;
- `s008_pair_integrity.py` writes signal lists only;
- `risk_policy_scenarios.py` uses prices and signal-file notionals only.

## 1. Scenarios (research-only comparison, not trading permissions)
| ID | Aggregate gross notional ceiling |
|---|---|
| P0 | $1,000 (existing internal ceiling) |
| P1 | $5,000 (1x equity) |
| P2 | $10,000 (2x equity) |

Identical in every scenario:
- **Per-trade cash stop-risk:** $12.50, causal, including modelled spread, entry and stop slippage, commission and a
  5-pip gap allowance.
- **Aggregate simultaneous stop-risk:** $25, with no diversification credit. Also capped by the remaining daily and
  overall stop headroom.
- **Internal loss stops:**
  - daily $50, from the broker-day start equity;
  - overall $150 below $5,000 (static);
  - both on floating equity marked at closes and at bar adverse extremes; liquidation at the adverse extreme less stop
    slippage.
- **Lot rules:** 0.01-lot minimum and 0.01 step. Both are provisional: FundedNext's readable pages do not state them.
- **Margin:** notional/100. 1:100 is provisional; the Lite leverage table is an unreadable image. Total margin must be
  at most 20% of equity.
- **Allocation:** REJECT_ALL_ON_CONFLICT. Units that cannot fit alone are rejected individually first.
- **Mandatory baskets:** S003, S007, S008(R), S011 are all-or-none.

**Aggregate $25 stop-risk cap, justification (risk-based, not performance-based):**
1. It equals two full per-trade budgets.
2. If every open position stopped out with a 100% overshoot of its modelled risk, the loss would be $50, which is the
   internal daily stop.
3. It is 0.5% of equity: one eighth of FundedNext's 4% daily limit and one sixth of the funded-stage 3% risk rule.

## 2. Policy criteria and recommendation (fixed before any replay)
Criteria C1-C4 and the recommendation rule are stated in `src/risk_policy_scenarios.py`. The file was written before
its first run. They use no strategy returns:
- **C1 Execution:** every pair at 0.01 lot fits, and the largest mandatory basket at 0.01 lot fits.
- **C2:** the worst observed adverse 15-minute move on the full ceiling is within the $50 daily stop.
- **C3:** a 5% shock on the full ceiling is within the firm's $400 maximum loss.
- **C4:** margin at 1:30 is at most 20% of equity.
- **Rule:** choose the largest ceiling passing C1-C4. If none does, choose the largest passing C2-C4.

**Result (from prices only):**

| Scenario | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| P0 | FAIL (EURUSD, GBPUSD and all baskets blocked) | PASS ($13.50) | PASS | PASS |
| P1 | PASS | FAIL ($67.50 > $50) | PASS ($250) | PASS |
| P2 | PASS | FAIL ($135) | FAIL ($500 > $400) | PASS |

**The rule selects P0.** No scenario passes all four criteria.

**Owner decision required:** P1 is the only ceiling that passes execution and still survives the 5% tail test. Its
failure is that a worst-observed 15-minute move against a fully used book, if no stop acted, would cost $67.50. That
exceeds the $50 internal daily stop but stays within the $150 internal overall stop and the firm's $200 daily limit.

P2 is not acceptable under any reading: a 5% shock would breach the firm's maximum loss.

An informational statistic was added after the first scenario run; it does not change the criteria. The worst pure
open-gap was 0.78%, which would cost $39 on a full P1 book.

## 3. Replay design (`src/replay_v8.py`)
- **Grid:** P0/P1/P2 × sizing {FIXED_MIN (primary), RISK_BUDGET (sizing scenario)} × cost {BASE (primary), STRESS
  (sensitivity), ZERO (gross diagnostic)}.
- **Strategy rules:** unchanged. The frozen signal files are those hashed below.
- **Primary line:** each scenario at FIXED_MIN and BASE. RISK_BUDGET is reported as a sizing effect, not as strategy
  evidence.
- **S008:**
  - frozen file = INVALID_FOR_REGISTERED_STRATEGY;
  - S008R = primary post-defect correction (atomic weekly basket; causal non-overlap: held only if the earlier leg
    exits after the decision bar);
  - S008R_V1CMP = sensitivity (v1's same-bar comparison).

  Neither S008R file is a new discovery, and neither may be optimised or promoted.
- **No promotion of any kind follows from this replay.** It reuses the 2023-2024 development data on which every
  strategy has already been judged. Its purpose is to describe execution feasibility and risk under each policy.
- **Statistics:** realised P&L on unit level (a basket is one unit), t-statistic, 95% normal confidence interval on the
  total, and expectancy per year.
- **Target projections:** years to $400 and P(+$400 before −$150) under a Brownian approximation. These are
  conditional illustrations, never forecasts.

## 4. Source and input hashes (SHA-256)
```
a4c2b4ea8ed3efffbd93cdf5bef3fbae2a3357be7b0c88a404b5d4745600fbc9  src/fxlab/engine_v8.py
36c93c85434850c678c71dfee4a4fb5c7364fba62d6797c0a9b271bdc1759397  src/replay_v8.py
1d9b5c84a0c14c71b1d1e1481703e8e0877c4fbc45467a9e2bca7fc250c2a134  src/s008_pair_integrity.py
0a27aa77cc3e2ee94634b7851cb6857ba7810f217cb53ec443a840c2c65edc93  src/risk_policy_scenarios.py
1a8c370ee600531c6d738abc199bac17ea541f3441e2931841ad30b62f541f6d  tests/test_v7_adversarial_v8.py
14a95f3ab2dbce74e2a2ee805163874b74dcfe4c7f9cb006ee78910a69e3a369  src/fxlab/engine_v7.py (unchanged, as in CHECKPOINT_V7)
43798b3210bcb86e93753b880b38c4617bb0c5629d2328ed3377cc7e436d3b49  src/fxlab/engine_v6.py (unchanged)
0a4e828582259d5316272e29031cff4fbe3bc220c3f8cb5017292af49d39c03b  outputs/v8/signals/S008R.csv
e5e5797d8ff8b3cd8c1550c649b55cfd0bf3a143f2ea1c6bc016171fe330a516  outputs/v8/signals/S008R_V1CMP.csv
9c206281ccf9ef240a5b07480fa0dec55190cd68b768b469077272d5752157a2  outputs/RISK_POLICY_SCENARIOS.csv
58b5d6f62100ef002ddc2deafd103be6232f441435a385028224d7fbba859f7a  outputs/v8/scenario_numbers.json
8bb0a035f2900a7c1ec5d8981d713b73b5fa59225a2161c6aee675d365610232  outputs/signals/S001.csv
e84a1b6d5c0c4201d7cd537159e358c251176f1a5056079d02142deb0b12a28c  outputs/signals/S002.csv
ccc9622daf444f819214c216537e8d66b0b75dafbe65c0c72b143dedff62ae5f  outputs/signals/S003.csv
256f9debeef3879b56da155ee5a04e36d8edcccdbe3fadf6e410744b813e3dc7  outputs/signals/S005.csv
cc2d96eddf3264d8f425f7034647b70a92270f6469dc7ea3a7178f81f7d6bf14  outputs/signals/S006.csv
18b0d42b243f23d388e0870d85fcc0ac2427fb8704bb0abc08c3d2b3122e1ef5  outputs/signals/S007.csv
2559abcff7bc10f4a4d65d7dae0121445bbf2fcedd882f7084557eedf39ba5c5  outputs/signals/S008.csv
65ae8fd8cf21cf5f263302143a6bf82727dc298ac9943583da306ea04a090009  outputs/signals/S009.csv
cce9ad58d43e33371ec1d0b42f1af0b814a3a9527a82b645903d929c4413a0dc  outputs/signals/S010.csv
205fcdf363263da7bd6e8c40f445af5b7c3103086d4a16e71155534aaadb9d4e  outputs/signals/S011.csv
d5210ac202e807ed9b032338d4c91ee59d678fc7c9cf0402fb259a61315423e1  outputs/signals/S012.csv
86226fb3477a3ba927acb627eb1e4f1731a26f169713648bb42c256d7f82c710  outputs/signals/S013.csv
```
