# TRILLZZ $5,000 — independent profit-target capacity test (2026-11-20)

**Status: completed conditional economic model, NOT an empirical strategy backtest, trading recommendation or FundedNext pass forecast.** This audit branch starts at published Codex `ae652136abfb26797827faa33c4d90b6db18ffd5`. Risk policy and all frozen strategy code remain untouched.

## Source and assumptions
Owner-private EV AUDUSD H1 2017–2020 source SHA256 `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e` was read directly and authenticated by digest. **1,041** eligible weekday 00:00 UTC opening quotes, and first 1,000 quotes split 260 / 260 / 260 / 220 across 2017–20. Only historical *entry ask and spread* inform sizing and modeled cost. Price movements after entry did **not** supply returns. Median observed opening spread on first 1,000 quotes ~1.0 pip.

40,000 deterministic Monte Carlo paths per scenario model one **hypothetical independently-resolving trade/day** with **assumed**, not measured, probability `p` of gross +40pips versus -40pips. Positions are assumed to settle daily, so this is an **optimistic capacity benchmark**: real FX bars, session rules, financing, stop gaps and serial dependence would materially affect trade count/outcomes.

Assumed provisional USD account, $5,000 opening, $5,400 target, fixed $4,850 equity floor, $50 daily loss guard, min(0.25% current equity,$12.50) per-trade planned risk; one hypothetical 0.01 lot=1000 AUD with $0.10/pip. Notional opening must fit current cap. Admission refuses any new trade unable to reserve against floor. **No broker contract, fee history or funded permissions were verified.**

Ordinary: observed bid/ask opening spread + 1pip adverse each side + $0.10 roundtrip commission per 0.01 lot, around **4pips** total median. Reserve $(40+20+1)×0.10+0.10=$6.20/lot. Stress: 2pips adverse per side and $0.20 commission, around **7pips** total median; reserve $(40+20+2)×0.10+0.20=$6.40/lot.

## Which safety limit binds?
- Approved $1000 total gross cap permits only one 0.01 lot for historic AUDUSD observations.
- **Counterfactual** $1500/$2000 notional caps may allow a 0.02 lot in ordinary execution, but two reserves = **$12.40** and thus require equity ≥**$4,960** to stay below 0.25% equity risk. The per-trade risk cap eventually binds as equity falls.
- In **stress**, two reserves = **$12.80**, violating the unchanged $12.50 hard limit even with $2000 notional. **Raising gross cap alone has zero effect under these stress assumptions.** The daily cap does not bind when there is only one min-lot trade/day; multiple correlated positions, floating losses, provider reset and fees could change this.
- All exposure cap alternatives are **research-only**; no permission was sought or granted to alter approved policy.

## Objective arithmetic: one min-lot position, hypothetical 40:40 gross pip payoff
With cost `c` pips, expected after-cost P&L per trade is $0.10×(80p-40-c). To earn $400 **in expectation**:

| Number of trades | Required net/trade | Required p, ordinary c≈4pip | Required p, stress c≈7pip |
|---:|---:|---:|---:|
| 250 (~1 year if 1/day) | $1.60 | **75.00%** | **78.75%** |
| 500 (~2 years) | $0.80 | **65.00%** | **68.75%** |
| 1000 (~4 years) | $0.40 | **60.00%** | **63.75%** |

Break-even p: ordinary 55%, stress 58.75%. These are required **unobserved win probabilities** with fixed hypothetical ±40pip gross outcomes, not fitted from data.

## Conditional target-before-floor Monte Carlo — 40,000 paths per cell
One trade per observed weekday 00UTC quote, no real strategy signal. Probabilities below refer to a **hypothetical** p, not estimates of actual edge. Each triple is target achieved by **250 / 500 / 1000** trade opportunities. Approximate Monte Carlo sampling error near 50% is ±0.25 percentage points (one standard error); model uncertainty dominates.

| Assumed p | Approved $1000, ordinary | Hypothetical $2000, ordinary | Approved $1000, stress |
|---:|---:|---:|---:|
| 60% | 0.00 / 1.49 / 55.06% | 7.16 / 56.98 / 95.11% | 0.00 / 0.005 / 1.21% |
| 65% | 0.03 / 55.39 / 99.97% | 55.32 / 99.33 / ≈100% | 0.003 / 5.17 / 82.84% |
| 70% | 4.75 / 99.39 / ≈100% | 96.52 / ≈100 / ≈100% | 0.13 / 76.55 / ≈100% |
| 75% | 52.50 / ≈100 / ≈100% | 99.99 / ≈100 / ≈100% | 9.66 / 99.95 / ≈100% |
| 80% | 97.64 / ≈100 / ≈100% | 100 / ≈100 / ≈100% | 72.54 / ≈100 / ≈100% |

Under stress the $2000 cap results exactly match the $1000 cap because trade risk blocks 0.02 lot. Ordinary p=55% (roughly cost break-even) under approved $1000 cap reached target within 1000 trades on only **0.10%** of simulated paths; most paths had neither hit the floor nor reached the target within the time window.

The probability calculations **must not be interpreted as a probability of passing FundedNext**. To estimate real passage probability one needs an independently validated strategy distribution, legitimate broker lot/costs, rules, time horizon and actual executable opportunities. These unknowns remain decisive.

## Reproducible owner-side code and verification
The owner conversation contains `TRILLZZ_5K_PROFITABILITY_CAPACITY_HANDOFF_20261120.zip`, SHA256 `18a341f4e4c6fcd1442eddcbc8b21fc616f16619d1c9e74092a7bd9a4fcd533d`, with:
- `trillzz_account_feasibility_20261120.py` and complete baseline JSON
- `trillzz_account_stress_20261120.py` and complete stress JSON
- `trillzz_account_high_p_20261120.py` and high-win-rate JSON
- Four **actually executed** source/edge tests in `test_trillzz_feasibility_20261120.py`, all passed.
- Full `TRILLZZ_5K_PROFITABILITY_CAPACITY_AUDIT_20261120.md` with limitations and assumptions.

Raw EV historical quotes are excluded from the archive and Git history.

**Engineering conclusion:** Changing notional cap may accelerate a hypothetical profitable path in ordinary execution, but cannot create predictive edge, and stressed stop-risk limits could neutralize larger notional entirely. Existing rejected strategy performance does not establish win rate or payoff adequate for these scenarios. Preserve all rejected hypotheses, all holdouts, and all internal risk limits. No trading, deployment, purchase or merge.
