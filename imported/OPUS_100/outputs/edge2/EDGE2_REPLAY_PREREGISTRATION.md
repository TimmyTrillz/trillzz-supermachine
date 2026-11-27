# Edge #2 LOCKED DESCRIPTIVE REPLAY: pre-registration (sealed before any return is computed), 2026-11-27

- **Status:** **OWNER_OVERRIDE_DESCRIPTIVE_REPLAY.** The Edge #2 gate FAILED on power (`premia_gate/EDGE2_GATE_RESULT.md`). The owner asked for **one** locked replay, accepted as-is. **It can never be called validated and cannot go to the demo on its own.** No variant is tried afterwards.
- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Data:** `DATA_EXT/edge2_20261127` (owner approved "Approve E1–E3"; hashes in `SHA256.txt`):
  - E1: World Bank Pink Sheet monthly gold ($/oz), **monthly averages**;
  - E2: FRED NIKKEI225, daily close;
  - E3: FRED NASDAQCOM, daily close;
  - financing rates from `DATA_EXT/fred_20261126`: IR3TIB01US, and IR3TIB01JP from 2002.
- **Hard cut:** nothing after 2024-12 is read. Gold rows after 2024M12 in E1 are ignored, which is asserted.

## Rule (one configuration)
- **Instruments:**
  - Gold: price = monthly average.
  - Nasdaq and Nikkei: price = last daily close of the month.
- **Signal at the end of month t:** r12 = ln(P_t / P_{t−12}). Long if r12 > 0, short if r12 < 0, no position if r12 = 0.
- **Holding:** month t → t+1, monthly rebalance. A position whose direction is unchanged is carried with no new cost.
- **Volatility:** σ = standard deviation of the last 36 monthly log returns, needing at least 24 available at t.
- **Stop:** 2σ from the entry price.
  - **Nasdaq and Nikkei:** checked on daily closes inside the month; exit at the first close beyond the stop.
  - **Gold:** has only monthly averages, so it is stopped only if the month's average return is beyond 2σ; exit at that average. This is a **disclosed weakness**: averaging smooths gold.
- **Sizing:** risk per position = **(0.8% × $25,000) / 3 = $66.67**, i.e. edge #2 uses at most one v5 slot (0.8%) in total. Notional = 66.67 / (2σ); continuous sizing, ignoring lot granularity (disclosed).
- **Sample:** signals from 1972-12 (gold floats after 1971; 12-month lookback and 24-month volatility history needed), through 2024-11. Reported separately:
  - **1972–2009**: the requested 1971–2009, from the first month with full data;
  - **2010–2024**.

## Costs (disclosed assumptions)
| Cost | Gold | Nasdaq / Nikkei |
|---|---|---|
| Commission | FundedNext metals 0.0018% per side | none stated by FundedNext; 0 assumed |
| Spread (round trip, assumed) | 0.02% of notional | 0.02% |
| Stress | doubles all costs (reported) | doubles all costs (reported) |

- **Financing per month on notional:**
  - long pays (rate + 2.5%) / 12;
  - short receives (rate − 2.5%) / 12, which can be negative.
  - Rate: the USD 3-month rate for gold and Nasdaq. For Nikkei, the JPY rate from 2002-04, and the **USD rate before that** (disclosed; no JPY rate on disk).
- **Dividends:** indices are price indices, and dividends are ignored. This is conservative for longs.

## Statistics
- **Random-twin null:** each position-month gets a random direction, with the same notional, timing and costs (financing follows the twin's direction). 20,000 twins, seed 20261119. The larger of the empirical and normal p is used. **p_RC = min(1, 127 × p).**
- **Also reported:** annual Sharpe, worst month, worst 12 months, positive years, and results by instrument.
- **Correlation:** with the sealed CVM monthly P&L (`cvm_long_run`, unconstrained), on common months.

## Combined CVM + edge #2 at $25k (DESCRIPTIVE)
- **CVM part:** the v5 continuous account replay (`cvm_account_sizes.py`, challenge reading) scaled ×5 to $25k (0.05 lots).
- **Edge #2 part:** this replay.
- **Combined:** monthly P&L = CVM + edge #2. Total planned risk stays inside v5's 2.4% (CVM about 1.6% + edge #2 0.8%), but **up to 5 positions would be open**, more than v5's 3-position cap. That is disclosed as a needed owner change; nothing is changed.
- **Rolling monthly starts on the combined monthly series:** phase 1 +8%, then phase 2 +4%; fail at −8% total (FundedNext) or −6% (own). The daily 4% limit cannot be checked on monthly data (disclosed). Reported: pass-both share, fail share, median months to pass, $/year and worst drawdown, per period.

## Reported verdict (information only; it cannot validate)
"POSITIVE-BOTH-PERIODS" and "BEATS-TWIN (p_RC < 0.01)" are each reported as yes/no. **Thresholds are not changed after the numbers are seen.**
