# Edge #2 locked descriptive replay: RESULT (2026-11-27). OWNER_OVERRIDE_DESCRIPTIVE_REPLAY, NOT validated

- **Rules:** sealed before any return was computed (`EDGE2_REPLAY_PREREGISTRATION.md`, `aaccdf12`), and run once.
- **Strategy:** 12-month trend on gold, Nasdaq and Nikkei; monthly rebalance; a 2σ stop; $66.67 risk per position (one v5 slot at $25k shared by three markets).
- **Data:** cut at 2024-12; the 2025–26 gold rows were ignored.

## Edge #2 on its own
| Period | Net | Per year | Sharpe | Positive years | Worst 12 months | Stress costs (2× costs, 5% markup) |
|---|---|---|---|---|---|---|
| 1972–2009 | **+$4,842** | +$131 | 0.53 | 30 of 38 | −$585 | +$2,763 |
| 2010–2024 | **+$387** | +$26 | **0.13** | 9 of 15 | −$552 | **−$453** |

- **By market** (1972–2009 / 2010–2024):

  | Market | 1972–2009 | 2010–2024 |
  |---|---|---|
  | gold | +$2,617 | +$102 |
  | Nasdaq | +$1,118 | +$296 |
  | Nikkei | +$1,107 | −$11 |

- **Random-direction twin (1972–2024):** z = 4.89, p_RC = **0.0063 < 0.01** with M = 127. It beats random direction.
- **Correlation with the CVM bot's monthly P&L: 0.10.** It mostly moves independently, which is what diversification needs.
- **Reported:** POSITIVE-BOTH-PERIODS = yes; BEATS-TWIN = yes.
  - **Still not validated.** The gate failed, this was an owner override, and the post-2010 edge is thin: Sharpe 0.13, and negative under stress.
  - **Data caveat:** gold uses monthly averages, which smooth the series.

## Combined with CVM at a $25k account (descriptive)
- **Basis:** CVM under the v5 replay ×5, plus edge #2. Monthly granularity; FundedNext's 4% daily limit is not checked.
- **Limits:** about 2.4% total planned risk, but up to 5 positions, more than v5's cap of 3.

| | Per year | Worst drawdown | Pass both phases | Fail | Median time to pass |
|---|---|---|---|---|---|
| CVM alone, 1976–2009 | $419 | 8.3% | 65% | 12% | 70 months |
| **CVM + edge #2, 1976–2009** | **$530** | **6.7%** | **78%** | 5% | **61 months** |
| CVM alone, 2010–2024 | $80 | 7.1% | 0% | 3% | — |
| **CVM + edge #2, 2010–2024** | $106 | 9.4% | **0%** | 12% | — |

## What this means
- **The two edges together are steadier than CVM alone** on the long history: more passes, fewer fails, smaller drawdowns. This is the diversification effect working.
- **But both edges were much weaker after 2010.** On 2010–2024 data, no start passed FundedNext's +8%/+4% within the period, even combined. The money is about $106 a year at $25k.
- **Bottom line:** these two slow, published edges are real over decades, but too small recently to reach the owner's payout goal at sensible risk. Getting there needs either much stronger edges or more risk per trade, and more risk also raises the chance of failing.
