# Bot #2 (GOLDTREND) backtest: 20 years, at the bot's own sizing (2026-11-27)

- **Status:** DESCRIPTIVE ONLY. **Not a new trial:** the gold leg was already seen in the owner-override edge #2 replay.
- **Code:** `outputs/code/bot2_gold_backtest.py`. **Data:** `bot2_backtest.json`.
- **Setup:** a $100,000 account and $800 risk per trade (0.8%), in whole ounces. The rule is the 12-month trend with a 2σ stop, checked monthly.
- **Costs:** spread, slippage and commission, plus financing at the interest rate + 2.5%. The stress run doubles costs and uses a 5% markup.
- **Data caveats:**
  - World Bank **monthly average** gold prices, not MT5 month-end closes;
  - stops are checked at month ends only, so intramonth stop-outs are missed;
  - the data ends 2024-12.

| Period | Net profit | Per year | % per year on $100k | Worst drawdown | Trades (winners) | Positive years | Stress costs |
|---|---|---|---|---|---|---|---|
| **2005–2024 (20 yrs)** | **+$6,792** | **+$340** | **0.34%** | **−$5,887 (5.9%)** | 36 (13) | 10 of 20 | +$614 |
| 2005–2009 | +$4,712 | +$942 | 0.94% | −$4,537 | 11 (6) | 4 of 5 | +$3,127 |
| **2010–2024 (15 yrs)** | **+$1,688** | **+$113** | **0.11%** | −$5,887 | 26 (8) | 6 of 15 | **−$2,811** |

**Year by year (2005–2024, $):**

| Year | P&L |
|---|---|
| 2005 | +1,232 |
| 2006 | +2,185 |
| 2007 | +2,303 |
| 2008 | −1,718 |
| 2009 | +710 |
| 2010 | +1,780 |
| 2011 | +1,655 |
| 2012 | −1,037 |
| 2013 | +1,878 |
| 2014 | −103 |
| 2015 | +622 |
| 2016 | −2,693 |
| 2017 | −645 |
| 2018 | −1,396 |
| 2019 | −225 |
| 2020 | +3,237 |
| 2021 | −779 |
| 2022 | −1,804 |
| 2023 | −1,077 |
| 2024 | +2,667 |

## Verdict: do NOT switch bot #2 on as a money-maker
- **Too little profit:** about **$340 a year on $100k** (0.34%). Over the last 15 years it made about **$113 a year**, and it **loses** if costs are higher.
- **The drawdown nearly hits the safety stop:** the worst drawdown is **5.9%**, against the 6% total stop. It came close to switching itself off for good, and a FundedNext 8% challenge with an 8% target would not have passed in any useful time.
- **Long losing runs:** 2016–2019 lost money four years in a row, and 2021–2023 lost three years in a row.
- **Decision:** the EA stays built and installed (`C:\TRILLZZ_MT5_BOT2`), but it should **not** be attached unless the owner chooses to run it purely as a mechanics test.
