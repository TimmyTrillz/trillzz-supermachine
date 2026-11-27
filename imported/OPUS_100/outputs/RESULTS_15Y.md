# 15-YEAR TESTS: VERDICT (2026-11-26)

**All three pre-registered tests are REJECTED. No strategy is validated.**

The register was frozen and hashed before any returns were computed: `REGISTER_15Y.md`, sha256 `f74375f2…dc1`. `run15.py` refuses to run if the hash changes.
- **Data:** the 2010–2024 MetaQuotes-Demo M15 export (8 symbols, 120 files), copied read-only. The hashes match the source; see `DATA_EXT/MANIFEST_15Y.csv`.
- **Not used:** 2025–2026 data, orders, paid data.
- **Unchanged:** the risk limits.
- **Sizing:** all figures are paper results at 0.01 lot under modelled costs.

## Decisive results (base costs, C14 = $0.14 per 0.01-lot round trip)

| Test | Trades | Net (USD) | Positive years | vs random-direction twin | p after Reality Check (M=97) | P0 replay | Verdict |
|---|---|---|---|---|---|---|---|
| **A: 20-day breakout, 2×ATR stop, 8 pairs, 2010–2024** (swap −0.5 pip/night) | 1,026 | **−3,210** | 3 / 15 (need 10) | **worse** than random (z = −2.1) | 1.0 | 84 of 1,026 trades admitted; +$36, max DD $161 | **REJECT** |
| **B1: S034 EURUSD morning SELL, out-of-time 2015–2022** | 2,074 | +48.57 | 4 / 8 (need 6) | better than random (z = +3.4) | 0.034 (need < 0.01) | 48 trades, all in 2022 when EURUSD was below parity | **REJECT** |
| **B2: S040 GBPUSD post-fix BUY, out-of-time 2015–2022** | 2,075 | −367.70 | 2 / 8 | not different (z = +0.9) | 1.0 | 0 trades: GBPUSD is above the $1,000 notional cap | **REJECT** |

## What this means

### A: trend following lost money in every swap scenario
- **Losses:**
  - It lost $1,690 before commission and swap (spread included).
  - It lost −$1,834 with zero swap.
  - It lost −$3,210 with the decisive swap assumption.
- **Breadth:** 7 of 8 pairs lost at zero swap. AUDUSD made $19.
- **Trade profile:** win rate 28%, typical stop 156 pips, typical hold 19 nights.
- **Worse than random:** it did significantly worse than trading the same dates in random directions. Over 2010–2024, 20-day breakouts on these FX pairs tended to *reverse*.
- **That is not a tradable finding yet.** I saw it after looking at this data, so flipping the rule and testing it on the same 15 years would be data-snooping. It can only be tested on data nobody has looked at (see next prompt).
- **Costs are not the main problem.** At zero swap, commission was only $144 of the $1,834 loss, and spreads are about 1–2 pips against a typical 156-pip stop. Trend following lost money because of the price paths, not because of costs.

### B1: S034's edge faded, then reversed
- **By year at C14:**
  - 2015–2018 were all positive (+$140).
  - 2019–2022 were all negative (−$91).
- **Overall:** the net gain is about +0.2 pips per trade, which is within noise. The bootstrap 95% CI is [−$218, +$316], with P(total ≤ 0) = 0.37.
- **Under stress costs** it loses money (−$159).
- **Against the random twin** it beats random direction (p = 0.0003 raw), so the morning SELL direction did carry some information, mostly in 2015–2018. That information was too small to beat costs, and the test does not survive correction for the 97 configurations tried (p_RC = 0.034).
- **Conclusion:** consistent with the 2023–2024 rejection. A small effect that has decayed is not an edge.

### B2: S040 lost in 6 of 8 years
It loses money at every cost level. The 2023 result was luck.

## Checks I ran on the code
- **Trade directions:** spot-checked against known 2010 EURUSD moves. Example: a SELL on 28 Apr 2010 at 1.317 was held to 18 Jun, a gain of 789 pips.
- **Twin null:** the twin's P&L for the actual direction matches the engine fill exactly. This is asserted on every trade.
- **p values:** the empirical twin p (20,000 draws) and the analytic normal tail agree to within 0.0001 on all three tests.
- **Recorded spreads:** replacing the assumed spreads with the recorded per-bar spreads changes A by less than 2% (−$3,253 vs −$3,210).

## Files
- **Register and data:** `REGISTER_15Y.md` (+ .sha256) and `DATA_EXT/MANIFEST_15Y.csv`.
- **Code:** `outputs/code/register_15y.py`, `run15.py` and `ledger_15y.py`.
- **Results:**
  - `outputs/results_15y/results_15y.json` (full grid: costs × spread mode × swap)
  - `T15A_trades_base_fixed.csv`
  - `T15B1/2_signals.csv`
  - `RESULTS_15Y.csv`
- **Ledger:** 12 new rows in `TRIAL_LEDGER.csv`, now 204 rows. The pre-change copy is `snapshots/TRIAL_LEDGER_pre15y_20261126.csv`.

## Disclosed deviations and assumptions
- **Reality Check:** Bonferroni over 97 configurations, not a full White/Hansen test. A max-statistic RC over the 3 new tests is also in the JSON.
- **Swaps:** real swaps are unknown; three scenarios were run.
- **Spreads for USDJPY, USDCHF, USDCAD and EURGBP** are assumptions.
- **The P0 replay** uses realised P&L only.
- **Nothing written to other workspaces:** the shared registry was not updated.
