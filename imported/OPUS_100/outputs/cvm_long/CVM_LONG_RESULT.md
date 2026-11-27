# CVM long-history test: RESULT (2026-11-26)

**Verdict by the sealed rule: PASS.** This is the first strategy in any TRILLZZ project to pass a sealed test. It earned a real but **small** edge on 49 years of data, positive both before and after publication, and it beat random direction after correcting for all 102 configurations tried.

**But it is NOT a FundedNext challenge strategy at 0.01 lot.** It makes about $60–100 a year, while the challenge needs $600.

- **Sealed rules:** `CVM_LONG_PREREGISTRATION.md` (seal `99d60a5a`), sealed before any data was downloaded.
- **Data:** 23 FRED files (`DATA_EXT/fred_20261126`), hash-checked, all ending on or before 2024-12-31.
- **Policy:** ACCOUNT_C v4 (`152698d5`). No orders were placed.
- **Risk-engine MT5 self-test (same session):** **590/590 pass** (`outputs/riskv4_mt5/`).

## Decisive results (0.01 lot per position, up to 3 positions, today's broker costs)
| Period | Net | Per year | Sharpe (annual) | Positive years | Worst month | Worst 12 months | Bootstrap 95% CI |
|---|---|---|---|---|---|---|---|
| **1976–2009 (replication)** | **+$3,483** | +$102 | 0.57 | 24 of 34 | −$145 | −$378 | [+$1,740, +$5,577] |
| **2010–2024 (post-publication)** | **+$917** | +$61 | 0.43 | 10 of 15 | −$154 | −$189 | [−$150, +$1,787]; P(≤0) = 4.6% |
| 1976–2024 | +$4,400 | +$90 | 0.53 | 34 of 49 | | | |

- **Random-direction twin test** (1976–2024, 20,000 twins): actual +$4,400 against a twin average of −$867 (z = 4.16). Not one twin did as well. **p_RC = 0.0051 < 0.01** with M = 102. That is the smallest p_RC 20,000 twins can show; the analytic p is smaller still.
- **Stress costs** (spread ×1.5, 1 pip slippage, swap markup ×2): +$2,893 in 1976–2009 and +$606 in 2010–2024. Both still positive.
- **Before costs:** +$4,020 and +$1,165. Costs take about 13–21%.
- **Crashes:** 2008-08 to 2009-02 **+$50**; 2020-02 to 04 −$98; Sep–Oct 1992 (ERM crisis) −$45.

### Checks I ran because a PASS is surprising
1. **Bug found and fixed (amendment RA1, disclosed).**
   - **The bug:** the first run treated a *missing* interest rate (JPY before 2002, CHF before 1999, and one US month) as 0%, which gave those trades a fake interest gap of up to about 8%.
   - **The fix:** accrual is set to 0 when a rate is missing.
   - **Effect:** the result moved by −$94; the verdict is unchanged. The first run is kept: `cvm_long_results_ASRUN_v1_bug_missing_rate_as_zero.json`, `cvm_long_run_ASRUN_v1.py`.
2. **Entry delay (diagnostic, added after the first run):** entering one trading day after the signal close instead of at it gives +$3,421 (1976–2009) and +$812 (2010–2024). Still positive.
3. **Look-ahead check:** the signal at month-end t uses only the t month-end price, that month's average rate, and CPI lagged 2 months (4+ months for quarterly). No later data is used.

### Where the money came from (diagnostic only; nothing here changes the verdict)
- **By currency (1976–2024):**
  - GBP +$2,780, of which **+$1,618 came in the 1980s**: a large share from one currency and one decade. That is a concentration risk.
  - JPY +$735, NZD +$464, EUR +$380, AUD +$93, CHF +$24, CAD −$76.
  - Without GBP, the total is still +$1,620.
- **By signal, each run on its own:**

  | Signal alone | 1976–2009 | 2010–2024 |
  |---|---|---|
  | carry | +$3,014 | −$50 |
  | momentum | +$1,713 | −$724 |
  | value | +$2,998 | +$657 |

  **After 2010 the edge came mostly from value.** Carry was flat and momentum lost money. Combining the three helped, but the post-publication edge is thinner and less certain: its CI includes zero.

## FundedNext Stellar Lite $5,000 scorecard (reported beside the verdict; never a decision input)
- **Method:** a day-by-day account replay under ACCOUNT_C v4, starting a new attempt at every month-end.
- **Targets:** phase 1 +$400, then phase 2 +$200.
- **Lines:** FundedNext −$200 a day and −$400 in total; our own −$100 a day and −$300 in total.

| Reading of the realised-loss rule | 1976–2009 | 2010–2024 |
|---|---|---|
| **strict** (pre-registered): closed losses count toward the $120 danger total; profits don't offset them | 2% pass; 92% stuck in phase 1 | **0% pass**; 100% stuck |
| **net** (pre-registered): only the net closed loss counts | 33% pass; median **97 months** | **0% pass**; 100% stuck |
| **challenge** (added diagnostic): FundedNext's 3% rule applies only to *funded* accounts, so realised losses aren't counted | **64% pass; median 106 months** (about 9 years); 0.5% hit our −$300 halt | **0% pass** within 15 years; 6.7% hit our −$300 halt |

### Why it's so slow, and what is wrong
1. **The edge is about 1–2% of $5,000 a year at 0.01 lot.** The challenge needs 8% + 4%. With no time limit it can pass, but it takes many years.
2. **v4 freezes this strategy.** Every slow trade needs the full $40, and the danger total is $120 including closed losses. After about $81 of closed losses the bot can never open a trade again in that phase, so it can never earn the money back. That is why the strict and net readings stall. **This is a flaw in our own rule** for slow strategies. It is an owner decision whether the realised-loss part should apply only on a funded account.
3. **Bigger size would pass faster, but it means more risk per trade.** Slow stops need about 400 pips. At 0.02–0.03 lot that is $80–120 per trade, which breaks v4's $40 cap and, with 3 positions, FundedNext's funded $150 rule. That is the owner's decision, and it would need a new sealed policy.

## What PASS allows (per the pre-registration)
- **Allowed:** only an **untouched demo forward test**. That needs the CVM rules built into the demo EA and a sealed forward-test plan. It is not real money, and it is not a challenge purchase.
- **What the demo can show:** six months is about 6 rebalances and about 10–15 positions. That proves the **mechanics** (orders, swaps, costs, risk engine), **not** the profit. The profit evidence is this 49-year test.

## Caveats (all disclosed in the pre-registration)
- **Swaps:** carry uses the interbank rate gap minus *today's* broker markup; historical swaps are unknown.
- **Prices:** daily-close noon rates are used, so intraday stops are missed. Exits at a close beyond the stop are worse than the stop, which is conservative.
- **Sample:** no DEM before 1999; no carry for JPY/CHF before 2002/1999; JPY value ends in 2021.
- **Replication is not new evidence.** 1976–2009 is the published papers' own era. Only 2010–2024 is post-publication, and its CI includes zero.
