# Bot 1 + bot 2 on ONE account, under v6, 1976–2024 (2026-11-27)

- **Status:** DESCRIPTIVE. Both legs were already seen, so **this is not independent evidence**.
- **Code:** `outputs/code/portfolio_cvm_gold_v6.py`. **Data:** `portfolio_cvm_gold_v6.json`.
- **Setup:** a $100k account.
  - **CVM:** under ACCOUNT_C v6, at 0.8% per trade. Its lots scale exactly ×20 from the $5k replay.
  - **Gold 12-month trend:** at **0.4%** risk, so that CVM's 3 × 0.8% plus gold fits inside v6's 2.8% danger total.
- **Correlation of monthly results:** **0.04**, so they move almost independently.
- **Caveats:**
  - gold uses monthly averages;
  - the two legs' floating losses are not cross-checked month by month;
  - v6 was chosen after seeing a diagnostic.

**Owner target (2026-11-27):** 1–2% a year, steadily, and at least +100% over about 50 years.

| | Period | % per year | Total | Worst drawdown (peak to trough) | Positive years | 10-year windows positive | Worst 10 years |
|---|---|---|---|---|---|---|---|
| Bot 1 CVM (v6) alone | 1976–2024 | **1.85%** | +90.7% | 11.0% | 36/49 | **40/40** | +3.3% |
| Bot 2 gold alone (0.4%) | 1976–2024 | 0.31% | +15.4% | 5.5% | 29/49 | 34/40 | −2.2% |
| **Both on one account** | **1976–2024** | **2.17%** | **+106%** | 10.4% | 36/49 | **40/40** | **+4.1%** |
| Both | 1976–2009 | 2.58% | +87.7% | 10.4% | 26/34 | 25/25 | +5.9% |
| Both | **2010–2024** | **1.23%** | +18.5% | 5.0% | 10/15 | **6/6** | +4.1% |

## What it means
- **Meets the target, as a backtest:** over 49 years the combination grows about **2.2% a year (+106%)**, and **every 10-year stretch made money**. In recent years (2010–2024) it is about **1.2% a year**.
- **CVM does most of the work:**
  - **Under v6** it alone makes **1.85% a year**. Under v5 (what the live bot runs) it made about **0.3% a year** in 2010–2024; under v6, **1.15%**.
  - **Gold** adds a little and smooths things, because the two are unrelated.
- **The 10.4% worst drop is peak to trough.**
  - **For one's own account:** it is fine.
  - **For FundedNext:** a drop that size right after the start would break the 8% max loss. This is disclosed.
- **Size:** gold needs a big account, about $100k at 0.4%, because the minimum is 1 oz. **On FundedNext $5k–$25k only the CVM part fits** (about 1.85% a year).
- **Next engineering (OPUS 1 lane, no overlap with True Opus):** build one "portfolio" EA, CVM v6 + gold at 0.4%. It would run on the separate $100k demo terminal already set up (`C:\TRILLZZ_MT5_BOT2`), with tests against Python, before the owner decides to switch it on.
