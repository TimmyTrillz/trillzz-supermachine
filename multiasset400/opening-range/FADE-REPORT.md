# Nasdaq failed-opening-break fade

27 November 2026 · $5,000 Stellar Lite Phase 1 model

**The fade hit $400 after stressed costs on two separate fixed-start historical runs.** It passed in 2018 and in an additional untouched 2016 window. The 2017 fixed run expired. Each starting date was fixed before its own tape was scored. The 2016 window was added after the initial two outcomes were known.

## Setup

Mark the 09:30–09:45 New York opening range and identify the first qualified 15-minute breakout at 10:00, 10:15 or 10:30. After the break, wait up to an hour for a five-minute candle to close back inside the range in the reversal direction. Short a failed upside break or buy a failed downside break. A close through the opposite edge cancels the setup. Take at most one trade per day. Set the risk distance from the failed excursion with a volatility buffer and an eight-point floor. Target 2.2 times the stop distance and close any remaining position at 14:30. [Frozen rule](FADE-PROTOCOL.md)

## Original fixed trials

The two original trials were selected before seeing their results. Each began with $5,000 and ran for up to 180 scheduled cash sessions. Both used new-to-this-study HistData CFD bid/ask tape, 1:25 challenge leverage, an assumed 0.01 lot minimum and step, and stressed fills. [HistData tick format](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Exchange calendar](https://ir.theice.com/press/news-details/2016/NYSE-Group-announces-2018-and-2019-holiday-and-early-closings-calendar/default.aspx)

| Window | Net after stressed costs | Trades | Lowest equity | Worst intraday P&L | Outcome |
|---|---:|---:|---:|---:|---|
| 3 Jan–20 Sep 2017 | +$70.49 | 10 | $4,841.77 | −$46.28 | Expired with no fill for 30 days |
| 2 Jan–19 Sep 2018 | **+$464.70** | 22 | $4,867.20 | −$49.86 | Passed 18 Jun with a 24-day maximum gap |

The 2017 trial last traded on 10 April. The next eligible fill in the quotes was 16 May, a 36-day gap. One reversal during that gap was excluded by the news screen. Nine sessions had incomplete original signal bars and one had incomplete reversal bars. Four February sessions had no exit-window quotes. The full 2017 fixed-sizing ledger took 31 eligible trades and lost $220.75, so the expiry balance reflects only the earlier segment. The 2018 full ledger took 35 eligible trades and gained $728.81 under the same sizing assumptions, or $254.95 after removing its five largest winners.

## Additional fixed trial

The next-earlier unused January–September tape was selected after the original pair was scored. I froze its dates before replaying it and used the same setup, costs and account rules. The account that started on 4 January 2016 booked **+$465.61 on 6 April** in 13 trades. The longest gap from the start or prior fill was 15 days, the lowest marked equity was $4,946.48 and the worst intraday P&L was −$45.22. The full fixed-sizing ledger earned $318.25. Removing its five largest winners brought that figure to −$147.12. Eight sessions had incomplete signal bars and three reversals had incomplete five-minute bars. [Extension protocol](FADE-EXTENSION.md) · [2016 replay](FADE-2016-RESULTS.json)

## Two date-disjoint 2018 passes

Scanning historical starts identified these two accounts. Both started from $5,000. Their trade dates do not overlap. The starts were selected after reviewing replay outcomes.

| Account dates | Net after stressed costs | Trades | Longest gap | Lowest equity | Worst intraday P&L |
|---|---:|---:|---:|---:|---:|
| 26 Mar–24 May 2018 | +$415.95 | 9 | 21 days | $4,987.78 | −$43.93 |
| 25 May–15 Aug 2018 | +$467.84 | 11 | 24 days | $4,962.09 | −$45.42 |

Starting again on 19 June, the next cash session after the fixed 2018 pass, yielded +$264.11 through 28 September. The two selected intervals depended on starting earlier. At 1:10 under stress, 2018 still clears the fixed trial at +$434.50 and produces only one date-disjoint pass in the scan.

## Sensitivity and later tape

The fixed 2016 trial finished below target at +$173.88 in the 1:10 sensitivity. Changing the assumed minimum from 0.01 to 0.10 lots produced the same results on the three older archives at the tested risk and margin caps. On the already studied January–September 2021 tape, the fade's fixed 1:25 stressed replay expired at −$3.25 after eight trades. Its 22 eligible fills at the full planned risk budget had two gaps of at least 30 days. No 2021 rolling start passed. [2021 diagnostic replay](FADE-2021-RESULTS.json)

## Account and cost assumptions

- Model Phase 1 with a $400 closed-profit target, $200 daily loss limit, $4,600 hard equity floor, two nonzero-P&L days and Quick Strike below 30%. FundedNext's dedicated FAQ says 30 calendar days of inactivity and the broader objectives page says 60. The replay uses 30. [Dedicated inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Minimum trading days](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges)
- Cap planned risk at $50 per trade, estimated margin at $1,250, and use the $75 internal daily stop and $4,700 sizing floor. FundedNext publishes 1:25 leverage for Stellar Lite challenge indices. The model uses actual bid/ask spread and applies one-second latency and residual slippage in the stress case. It assumes zero index commission and no overnight swap. The public NDX100 specs leave the lot minimum and step unverified. [Symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Contract specification](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)

## Reproduction

Run `python -B multiasset400/opening-range/fade.py 2017` and change the year for each cohort. The replay consumes the saved monthly tick archives and economic calendar. To retrieve quotes for a year, pass its January and October month boundaries to `download_histdata.py --window`. Results include file hashes, setup dates, trade fills and marked account paths. [2017 replay](FADE-2017-RESULTS.json) · [2018 replay](FADE-2018-RESULTS.json)
