# TRILLZZ V18: final evidence package (X3 closed)

**Decision: X3 = REJECTED (no gross predictability). Closed; not optimised, not re-timed, not extended into 2018–2022.**
- X3 is a **replication of S009** (mechanism M10, family F06), not a new mechanism (`registry/mechanism_registry_v18.csv`).
- **Registry counts now:**
  - 41 executed implementations;
  - 29 distinct narrow mechanisms and 17 families;
  - **0 independently validated candidates**.
- **Untouched:** no reserved 2018–2022 or protected 2025+ data was opened, and no risk policy or purchase changed.

## 1. Trade-level results: UNCONSTRAINED
Every signal is taken at 0.01 lot on both pairs, with no account rules (`x3/X3_results.json`, `x3/X3_trades_*.csv`).

| Scenario | Trades | Win % | Profit factor | Total | Expectancy | Max closed DD | Daily NW t | 95% CI of daily mean |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Gross (zero cost) | 4,090 | 46.8 | 0.90 | **−$486.83** | **−1.19 pips** | $675 | −2.04 | −$0.47 to −$0.00 |
| BASE C07 ($0.07 RT) | 4,090 | 43.3 | 0.75 | **−$1,388.58** | −2.70 pips | $1,439 | −5.83 | −$0.91 to −$0.44 |
| BASE C14 ($0.14 RT) | 4,090 | 42.3 | 0.70 | **−$1,674.88** | −2.70 pips | $1,706 | −7.03 | −$1.05 to −$0.58 |
| STRESS C14 | 4,090 | 40.8 | 0.64 | **−$2,143.49** | −3.84 pips | $2,156 | −9.05 | −$1.27 to −$0.81 |

**BASE C14 by year:**

| 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| −72 | −80 | −262 | −150 | −234 | −303 | −351 | −222 |

**0 of 8 years** are positive.

**Synthetic-spread sensitivity (gross):**
- 2010–14 (synthetic or mixed spreads): −$65 (t −0.3).
- 2015–17 (floating spreads): −$422 (t −3.5).
- With measured 2015–17 spreads at C14: −$755.

## 2. Account results: APPROVED P0 POLICY
- **Policy:** $1,000 gross notional including the open book, $12.50 nominal stop risk, $50 daily pause, $150 shutdown.
- **Method:** one chronological equity series from 2010-02 to 2017-12, with no year reset. Floating equity is marked every M15 bar at the adverse extreme; gap-through stops fill at the open; slippage and per-side commission are applied (`closure/account_replay.json`).

| Book | Costs | Admitted | Refused (notional) | Refused (risk) | Refused after shutdown | Net | **Shutdown** | Worst intraday floating drawdown in a day | Days ≤ −$50 |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| AUD only (pre-declared) | C14 | 526 | 500 | 92 | 929 | −$150.25 | **2014-05-27** | −$15.89 | 0 |
| AUD only | STRESS C14 | 371 | 493 | 103 | 1,080 | −$150.16 | **2013-10-23** | −$16.08 | 0 |
| AUD only | C07 | 586 | 500 | 92 | 869 | −$150.26 | **2014-08-20** | −$15.75 | 0 |
| Both legs, shared cap | C14 | 345 | 324 | 21 | 3,400 | −$150.36 | **2011-06-01** | −$16.44 | 0 |
| Both legs, shared cap | STRESS C14 | 308 | 284 | 23 | 3,475 | −$150.75 | **2011-04-08** | −$15.54 | 0 |
| Both legs, shared cap | C07 | 638 | 558 | 104 | 2,790 | −$150.30 | **2012-08-03** | −$16.30 | 0 |

- **Shutdown is permanent:** every run has 0 admissions after it.
- **The $50 daily pause never triggers**, including floating loss, gaps and slippage. The worst single trade lost $12.24; gap-through stops occurred 0–4 times, the worst costing −$9.01.
- **Notional refusals:** about 500 of the AUD-leg entries were refused because AUD 0.01 exceeded $1,000 while AUDUSD was near or above parity in 2010–13.
- **Correction of an earlier figure:** the `p0_account` net values in `X3_results.json` are unguarded totals that ignore the shutdown and the notional cap. This table supersedes them. The earlier rough shutdown date (2013-01-02) also ignored the notional cap.
- **Unguarded diagnostic (NOT APPROVED, AUD only):** −$694 (C14) and −$903 (STRESS) by 2017; minimum worst-case equity $4,097.

## 3. Ledger verification (`closure/ledger_verification.json`, `closure/ledger_verification_per_trade.csv`)
- **Independent code** (not the Opus engine) re-derives the previous-day ATR, stop = target = round(0.75 × ATR), the 01:00 SELL entry at the open, the stop-first and gap-aware path, and the 09:00 clock deadline.
- **All 4,090 trades pass every invariant.** Entry and exit prices match on all 4,090; the maximum P&L difference is 3×10⁻¹⁴ pips. All four reported totals and the −1.19-pip gross expectancy are confirmed to the cent.
- **Dropped signals:** 4,095 eligible signal bars produced 4,090 trades. The 5 missing are stale signal bars (O = H = L = C, 1–2 ticks), refused by engine v4 rule C5 using decision-time information only (`closure/dropped_signal_bars.csv`).
- **Parity with the original S009** (`x3/X3_parity.json`): on 2023–24 data, the X3 path reproduces all 1,036 original signals; entry prices and exit reasons match on all 1,036.

## 4. Data and timezone
- **Data:** 192/192 HistData files, hashed in `raw/HISTDATA_V18_MANIFEST.jsonl` (`outputs/inventory.csv`, `outputs/data_quality_by_year.csv`). Spreads are synthetic in 2011–13, mixed in 2010 and 2014, floating in 2015–17; synthetic spreads are never used as cost.
- **Clock:** all 16 pair-years are **New York local** (`outputs/clock_pooled_verdict.json`). This differs from Opus v12's EU-DST finding for HistData 2019–24; see `closure/TIMEZONE_CONVENTIONS.md`, including the limits of the 2023–24 parity test.

## 5. Next directions: free or already-owned data first
| Direction | Data | Opportunities | Power vs plausible gross | Gross vs cost | Assessment |
|---|---|---|---|---|---|
| Multi-currency CFTC positioning, weekly (EUR/GBP/AUD/NZD/JPY), with FX from owned H.10 ≤ 2017 | CFTC COT: **free**, needs download approval | 52/yr per currency; about 620 development weeks (2006–17) | MDE about **17–22 pips/week** (estimated from H.10 weekly RMS of about 140 pips, t = 3) vs plausible about 0–15 | Costs about 3 pips vs weekly moves of 100+ pips: costs are not the issue | Sibling of D2-12/D2-19 (tested only on 2 years of AUD). **Power marginal.** Worth only an unsigned-magnitude preflight first |
| Delayed dollar reaction to FOMC 2-year-yield news (K2) | FOMC calendar + FRED DGS2: **free**, needs approval | 8/yr; about 152 meetings 1999–2017 | **MDE 39–56 pips vs plausible 5–19** | Fine | **Not recommended:** underpowered by 2–3× |
| FX volatility-risk / skew premium; signed customer order flow; rate-futures policy surprises | Implied vols / CLS flow / futures: **paid** | Daily to weekly | Strongest literature | Multi-day: costs small | **Blocked:** needs a data budget, which is not authorised |

**Recommendation: no economically justified free-data candidate clears power today, so no new experimental campaign is started.**
- The only free option worth a cheap preflight is multi-currency CFTC positioning. It needs download approval, and it would test power before any returns are computed.
- Under P0, any edge remains capacity-limited to about one 0.01 position.

## Reproduce
```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_v18; & $py -I x3\parity_x3.py; & $py -I x3\run_x3.py; & $py -I closure\verify_ledger.py; & $py -I closure\account_replay.py
```
Rebuilding the bars needs the raw HistData zips, which are excluded from the package; re-download them with `tools/histdata_audnzd.py --all` and verify against the manifest.
