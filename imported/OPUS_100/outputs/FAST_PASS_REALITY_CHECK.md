# Can any strategy pass FundedNext in 1–2 months? Reality check (analysis only), 2026-11-27

- **Rules modelled:** FundedNext Stellar Lite: +8% then +4%, −4% daily, −8% total. They are percentages, so $5k and $25k give the same result.
- **Code and numbers:** `outputs/code/fast_pass_requirements.py`, `fast_pass_requirements.json` and `fast_pass_best_short_horizon.json`.

## 1. What a 2-month pass needs (Monte Carlo: ≥50% chance of passing BOTH phases within 42 trading days, daily-limit breach < 10%)
| Trades per month | Win rate needed at 1:1 | Win rate needed at 1:2 | Edge needed after costs (R per trade) | Risk per trade used |
|---|---|---|---|---|
| 5 | 80% | 50% | 0.50–0.60 R | 2% |
| 10 | 63% | 42% | 0.26 R | 2% |
| 20 | 56% | 40% | 0.12–0.20 R | 1.5–2% |
| 40 | 54% | 38% | 0.08–0.14 R | 1–1.5% |
| 80 | 54% | 37% | 0.08–0.11 R | 0.75% |

- **What R means:** R = the amount risked per trade. 0.10 R means earning on average 10% of what you risk, on every trade, **after costs**.
- **The risk levels needed (0.75–2% per trade) are above ACCOUNT_C v5's 0.8% cap** in most rows.

## 2. The best short-horizon results ever recorded across the four projects (net per trade at C14)
| Test | Trades | Net pips per trade | Status | Gap to what's needed |
|---|---|---|---|---|
| ARN-D2-04 VIX backwardation | **1** | 27.6 | inconclusive | 1 trade: no evidence |
| ARN-D2-19 COT hot-market reversal | **3** | 17.4 | inconclusive | 3 trades: no evidence |
| ARN-D2-02 Treasury curve shock | 57 | 5.2 | point-in-time defect | about 2 trades a month at most; flawed data |
| OPUS S030 month-end | 52 | 5.1 (about 0.07 R) | in-sample; **REJECTED out-of-time** (−$97, 2015–22) | about 2 trades a month, and failed on new years |
| TOP-S008 weekly currency momentum | 122 | 4.3 | REJECTED | |
| ARN-D2-10 credit distress | 13 | 4.1 | inconclusive | |
| ARN-D2-03 equity sell-off | 42 | 3.0 | inconclusive | |
| ARN-D1-B GBP→AUD catch-up | 9 | 2.3 | too few events | |
| OPUS S025 | 669 | 0.36 | in-sample; lost in 2024 and under stress | far below 0.08 R |
| SON-S010 Monday gap fade | 176 | 0.37 | REJECTED | far below |
| OPUS S034 (out-of-time) | 2,074 | 0.23 | REJECTED (decayed) | far below |

- **No idea in any project has both** enough trades (20+ a month) **and** an edge near 0.08–0.12 R after costs on out-of-sample data. The few with big per-trade numbers have only 1–57 trades.
- **Adjustment note:** C07-based results were moved to C14 by subtracting $0.07 per trade; Sonnet's spread-only results by subtracting $0.14 per trade.

## 3. FundedNext's costs for short-term forex (0.01 lot, per round trip)
| Cost | Pips |
|---|---|
| Commission ($7 per lot per side) | **1.4** |
| Spread, conservative (EURUSD 1.0 … NZDUSD 1.6) | **1.0–1.6** |
| Slippage (0.3 per side) | **0.6** |
| **Break-even before any profit** | **about 3.0–3.6** |

**As a share of the stop:**

| Stop size | Cost / R | Gross edge needed for a 2-month pass |
|---|---|---|
| 20 pips | 0.15–0.18 R | **0.23–0.30 R** per trade before costs (winning about 62–65% at 1:1) |
| 10 pips | 0.30–0.36 R | **0.40–0.48 R** per trade before costs |

Neither has ever been seen in this project after costs.

## 4. Verdict, plainly
- **A 1–2-month pass is not realistic for an honest automated strategy on this account, on the evidence we have.**
  - **The bar:** it needs a fast strategy that wins about 55–65% of the time at 1:1, after about 3 pips of costs per trade, on 20–80 trades a month, and keeps doing it on new data.
  - **The record:** over 200 tests across four projects, nothing has come close out-of-sample.
  - **The pattern:** people who pass in weeks usually take large risks and are lucky. The fail rate is very high, which is how challenge fees are earned.
- **What IS realistic with what we have (sealed results, v5 risk):**
  - **Pass time:** years, not months. About 5–9 years to pass on 1976–2009-like markets; not within 15 years on 2010–2024-like markets.
  - **Money:** about **$15–106 a year at $5k–$25k** on recent behaviour, or about $85–530 a year on older behaviour.
  - **The honest near-term goal:** a clean, verified **demo track record** with the CVM bot over 6+ months, which is in progress. Plus a decision on whether more research has a realistic chance of finding a much stronger edge.
