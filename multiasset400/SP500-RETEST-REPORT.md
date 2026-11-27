# S&P 500 afternoon continuation and two follow-up tests

**The unchanged strategy failed both fixed-start holdouts.** Each account reached the 30-day cutoff on 3 February, with full bid/ask coverage in its decisive inactivity interval. Two new setups improved frequency to different degrees. Neither earned selection for a fresh $400 validation.

## Frozen setup and untouched windows

The existing setup needs an efficient directional US morning, a narrow consolidation staying on the trend side of the morning midpoint, and a confirmed break from 13:30 through 14:45 New York. I imported its existing entry and stop logic, news screen, 2.2R target, 15:45 exit and stressed one-second execution. Each $5,000 account uses $50 planned risk, 1:25 challenge leverage, a modeled 0.01 minimum lot and step, $200 firm daily loss limit, $4,600 firm equity floor, and 30 calendar days since the last real modeled entry. The same strict results held at a 0.10 minimum lot. FundedNext's exact symbol volume spec remains unverified. [Frozen retest protocol](SP500-RETEST-PROTOCOL.md) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

| S&P holdout | HistData fully covered | Net at expiry | Fills before expiry | First observed executable setup | Worst intraday loss |
|---|---:|---:|---:|---|---:|
| 4 Jan–20 Sep 2021 | 158/180 | $0.00 | 0 | 1 Mar, after expiry | $0.00 |
| 3 Jan–20 Sep 2022 | 178/180 | −$44.98 | 1 | 4 Jan | $45.17 |

The untouched dates were outside the previous S&P studies. They precede the 2023–2026 S&P tapes previously examined. Cash dates exclude holidays and half-days. The 2021 start had 20 fully covered sessions before expiry with zero setups. The 2022 account stopped out on 4 January and got no second setup before expiry across 20 fully covered sessions. It bottomed at $4,954.83. Its next executable setup came on 7 March, 62 days after the first. Ignoring expiry for diagnosis still produced only 10 fills in 2021 and nine in 2022, with net P&L of −$122.72 and +$40.06 on HistData. Even the sum of just the observed winners at full initial risk was $60.36 and $180.03 respectively. [HistData bid/ask format](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Cash holidays and early closes](https://ir.theice.com/press/news-details/2020/NYSE-Group-Announces-2021-2022-and-2023-Holiday-and-Early-Closings-Calendar/default.aspx)

## Quote coverage recovery

I recovered only entire days from alternate feeds, with source choice based on quote coverage. That gave 180/180 in 2022 and 179/180 in 2021. The only 2021 exception was 10 June. HistData had every bar needed through the last entry decision at 14:45. It showed no setup, and its two incomplete bars began at 14:45 and 15:00, after that decision. The account had already expired in February. Both fixed results stayed the same after recovery. The 2020 extension recovered 176/180 sessions and expired at −$224.73. Its four incomplete dates coincide with the documented March 2020 market-wide circuit breakers. [Source-priority protocol](SP500-COVERAGE-RECOVERY.md) · [Recovered ledgers](SP500-RETEST-RECOVERED.json) · [Dukascopy tick mirror](https://huggingface.co/datasets/CarlosSilva1/us500-ticks) · [NYSE circuit-breaker report](https://www.nyse.com/publicdocs/nyse/markets/nyse/Report_of_the_Market-Wide_Circuit_Breaker_Working_Group.pdf)

## Recent tapes

| Recent diagnostic | HistData fully covered | Fixed strict result | Full observation without expiry |
|---|---:|---:|---:|
| 2 Jan–23 Sep 2025 | 177/180 | $0.00, expired 1 Feb | +$34.88 across 6 fills |
| 2 Jan–21 Sep 2026 | 172/180 | $0.00, expired 1 Feb | +$118.23 across 4 fills |
| 2–25 Nov 2026 MetaQuotes-Demo | 18/18 | −$0.94 across 1 fill | 18 sessions, sample ended |

The recent HistData feed was new. The 2025 and 2026 calendar dates had appeared in earlier S&P research on another feed. The whole-session fallback recovered all missing days for **180/180 coverage in both years**. Neither fixed account found an entry before its February expiry. The November dates were new for this S&P test. The latest usable full cash session was 25 November because the exchange closed for Thanksgiving on 26 November and scheduled a 13:00 Eastern close on the 27th. [Nasdaq U.S. holiday hours](https://www.nasdaq.com/holiday-trading-hours)

## What to change

The first failed gate was morning impulse size or efficiency in **248 of 349 fully covered recent sessions**. The midday retracement-depth rule was the first failed gate in 14. That makes a small midday adjustment a weak fix for the actual frequency problem. I froze and ran it anyway as a controlled comparison, alongside an afternoon impulse pullback that uses a fresh post-lunch trend.

| Setup | 2025 observed fills | 2025 strict net | 2026 observed fills | 2026 strict net |
|---|---:|---:|---:|---:|
| Original | 6 | $0.00, expired 1 Feb | 4 | $0.00, expired 1 Feb |
| Wider midday pullback | 10 | $0.00, expired 1 Feb | 5 | $0.00, expired 1 Feb |
| Afternoon impulse pullback | 19 | +$45.09, expired 15 Jun | 12 | +$1.66, expired 12 Mar |

The wider pullback diagnostic finished −$21.40 in 2025 and +$128.79 in 2026 across all modeled fills. The afternoon impulse pullback diagnostic finished −$67.17 and +$42.60. It generated the most real entries, but still had gaps of 38 and 45 calendar days in the full-window diagnostics. Neither alternative cleared the requirement for a lead, which was positive full-window stressed P&L and no expiry in both development replays. These follow-up dates are development evidence. [Exact follow-up rules](SP500-FOLLOWUP-PROTOCOL.md)

The next tightly scoped hypothesis is a post-lunch failed-breakout fade. A confirmed return into the range tests whether the breakout is rejected. Keep the same size and loss model. Count trades triggered by the price pattern and leave the candidate out if it still lacks positive stressed returns and adequate frequency.

## Reproduction

Run `python -B multiasset400/sp500_retest.py 2021` and repeat with the other years and `november`. Add `--feed metaquotes` for the separate terminal feed. Each coverage JSON is written before trade P&L. Run `python -B multiasset400/sp500_followup.py 2025` and repeat for 2026 to reproduce the first-failed-gate census and the two development replays. Run `sp500_recover.py --dukascopy-parquet PATH` with DuckDB available to reproduce the final coverage recovery.

[2021 holdout](SP500-RETEST-2021-RESULTS.json) · [2022 holdout](SP500-RETEST-2022-RESULTS.json) · [November replay](SP500-RETEST-NOVEMBER-RESULTS.json) · [2025 follow-up](SP500-FOLLOWUP-2025.json) · [2026 follow-up](SP500-FOLLOWUP-2026.json)
