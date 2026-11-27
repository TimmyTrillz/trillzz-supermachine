# Gate CVM result: carry + value + momentum portfolio under ACCOUNT_C, 2026-11-26

**Verdict: FAIL on power (P1, P2). PASS on account fit (P3).** This is the closest any idea has come in the project. The idea now fails only on "not enough history", not on costs or on your limits.

## Where it ran
- **Rules sealed first:** `CVM_GATE_PREREGISTRATION.md`, seal `dd3059f4`, before any number was computed. The script, `outputs/code/cvm_gate.py`, checks that seal and the ACCOUNT_C seal `fc979d9f`.
- **No returns or signals:** nothing was computed from signals, and no 2025–26 bars were opened.
- **No orders:** none were placed.

## New data: real swaps from your MT5 demo (read-only export, 2026-11-26)
- **Script:** `mql5/TRILLZZ_OPUS100_SpecAll.mq5`. It compiled with 0 errors and 0 warnings, contains no trade functions and refuses non-demo accounts. It exports no prices.
- **Output:** `DATA_EXT/mt5_spec_20261126/` (sha256 in `SHA256.txt`).
- **Coverage:** 166 symbols: **126 FX pairs (34 currencies)**, 26 index CFDs and 14 metals. All triple swaps fall on Wednesday.
- **Swaps per night in pips** (today's rates; history unknown):

| Pair | Long | Short | One-month swap cost, conservative | Broker markup per month |
|---|---|---|---|---|
| AUDUSD | **+0.63** | −1.48 | 22.5 | 12.9 |
| NZDUSD | **+0.28** | −0.67 | 10.2 | 5.9 |
| EURUSD | −0.07 | −0.10 | 2.6 | 2.6 |
| GBPUSD | −0.02 | −0.22 | 3.6 | 3.6 |
| USDJPY | −0.01 | −0.06 | 1.1 | 1.1 |
| USDCHF | +0.01 | −0.10 | 1.5 | 1.4 |
| USDCAD | −0.08 | −0.04 | 1.8 | 1.8 |
| EURGBP | −0.12 | −0.04 | 2.4 | 2.4 |

Only AUD and NZD pay you to hold them today, and their broker markup is the largest. With today's small G10 rate gaps, the carry part of the portfolio would mostly be long AUD/NZD.

## Gate numbers (168 months, 2011–2024, 8 pairs)
| Check | Needed | Got | Result |
|---|---|---|---|
| Cost / monthly move (median) | small | **0.021** (about 2%; AUD 10%, NZD 6%) | fine |
| Breadth (truly independent bets) | | m_eff **2.84** of 8 pairs (average correlation 0.45) | |
| P1: required per-trade Sharpe + cost ≤ 0.15 | ≤ 0.15 | 0.189 + 0.021 = **0.210** | **FAIL** |
| P2: assumed literature Sharpe ≥ required | ≥ 0.210 | 0.173 (annual 0.6, generous) | **FAIL** |
| P3: ≥ 3 pairs fit and median monthly stop-touch ≤ 25% | | all 8 fit; median **6%** (3–13%) | **PASS** |

Under P0 (reference only), the $12.50 stop is touched in **53–72%** of months, and only AUD and NZD fit the notional cap.

### Years of history needed to prove it (K = 4.13 for 99 configurations)
- **About 22 years** at a per-pair Sharpe of 0.6, and **about 57 years** at 0.4.
- We have 14 years of broker data.
- With your stricter rule (K = 4.56), required Sharpe = 0.209 + cost.

### What 5–6 positions would change (information only; limits unchanged)
**Nothing for proof**, because breadth stays at about 2.8: the 8 pairs only behave like about 3 independent bets. More positions only help if they add **new currencies**:
- The demo offers 34 currencies, including NOK, SEK, MXN, ZAR, PLN and SGD.
- Their spreads and swap markups are much larger.
- Exporting their history needs your approval.

### Money at the assumed Sharpe (0.01 lot, after costs)
| Book | Sharpe 0.4 | Sharpe 0.6 | Typical yearly swing |
|---|---|---|---|
| 3 positions (ACCOUNT_C) | **+$74/yr** | **+$128/yr** | ±$214 |
| 6 positions (variant) | +$148/yr | +$256/yr | ±$396 |

Even if the edge is real, any single year has roughly a 1-in-3 chance of losing money.

## Meaning
- **Account and costs are no longer the problem.** ACCOUNT_C works for slow strategies, and costs are tiny at a monthly horizon.
- **The problem is history length.** The M15 broker history starts in 2010. A monthly strategy, however, needs only **monthly prices and interest rates**, and those are free from official sources back to the 1970s.
- **There is data no TRILLZZ project has seen, but the published research has.** No project examined 1976–1999: True Opus carry used 2000–2022, and Arena value used 1999–2022. Those 24 years would be enough at a Sharpe of 0.6, and the full 1976–2024 period at 0.4.
- **Honest caveat:** the published carry results were *discovered* on roughly 1976–2009. A 1976–1999 test would therefore show whether **our implementation reproduces the published premium under today's broker costs**. It is a replication, not a fresh out-of-sample proof. The only data that is new to both us and the papers is after publication: 2010 onwards, which is our 14 years plus the unopened 2025–26 holdout.

## Owner decisions (not taken)
1. **Recommended: the long-history route.** Approve downloading free official monthly data, listed file by file before download:
   - Federal Reserve H.10 exchange rates
   - OECD or central-bank short-term interest rates
   - OECD CPI

   Then pre-register the CVM portfolio and run it **once** over 1976–2024 with today's broker markups as costs (disclosed). Report two parts:
   - **1976–2009, replication:** does our version reproduce the published premium after our costs?
   - **2010–2024, post-publication:** is it still there?

   Neither part alone is proof. A failure on either part closes the idea cheaply, before any demo time is spent.
2. **Demo-first route.**
   - Accept the published research as the main proof.
   - Check costs and mechanics on our 2011–2024 history (descriptive only, like True Opus's M01 replay).
   - Then run an untouched demo forward test under ACCOUNT_C.
   - Six months is about 18 monthly positions, which proves only the mechanics, not the profit.
3. **Both routes:** run route 1 for evidence while route 2 tests the plumbing on the demo. They don't conflict.
