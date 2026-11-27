# Nasdaq opening-range drive replay

27 November 2026 · $5,000 Stellar Lite Phase 1 model

**The variant passed one of the two predeclared independent trials.** Both stayed within the 30-calendar-day inactivity cutoff and the modeled loss limits at a 0.01 lot minimum. The 2021 trial lost money. Two separate passes on the previously studied feed show that the setup can reach the target in a replay. The independent test produced only one repeat.

## Independent bid/ask replay

I froze the entry and risk settings before scoring and used two previously unused January–September HistData NSXUSD samples. Each trial started on the first cash session of its year, reset cash to $5,000, and ran for up to 180 cash-market weekdays. The archive supplied about 50.4 million bid/ask observations and exit-window quotes across all 377 scheduled sessions. Six sessions had incomplete signal bars. [Data selection](INDEPENDENT-DATA.md) · [HistData tick format](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

| Fixed stress trial at 0.01 min | Result | Trades taken | Max gap from start or prior fill | Lowest marked equity | Worst intraday P&L |
|---|---|---:|---:|---:|---:|
| 2 Jan–17 Sep 2020 | **+$418.72**, passed 2 Jun | 19 | 27 calendar days | $4,931.85 | −$43.99 |
| 4 Jan–20 Sep 2021 | **−$185.51**, below target at end | 53 | 21 calendar days | $4,763.88 | −$48.73 |

The four-day median between eligible fills was the same in each full cohort, with 44 eligible fills in 2020 and 56 in 2021. Replaying every start through the September cutoff produced one date-separated pass in 2020 and zero in 2021. The best 2021 booked gain across those starts was +$217.60. With the initial $50 budget applied continuously to the eligible fills, the 2020 ledger netted +$5.31 and the 2021 ledger netted −$264.88 after stress costs. The 2020 pass was concentrated in part of the year.

The published 1:25 challenge leverage sensitivity also yielded one pass. The fixed results at 0.01 minimum were +$408.68 in 2020 and −$253.42 in 2021. Every 2021 start still missed the target, with a +$373.59 maximum booked gain. At 0.10 minimum, neither year passed at either leverage. The 2020 fixed trial expired at both leverage settings. The 2021 fixed trial expired without a fill at 1:10 and took 43 trades at 1:25, ending at −$179.73.

## Strategy tested

Use the 09:30–09:45 New York cash opening range. At 10:00, 10:15, and 10:30, look for a first break with a directional candle, a close near its extreme, and a minimum extension from both the opening price and the range edge. The extension and stop scale with the median range of the latest eight completed 15-minute bars. This replaces the old overnight-gap filter. Take at most one setup per day. A news-blocked setup consumes the day.

The stop is 1.35 times that median, with an 18-point floor. The profit target is 2.2 times the stop distance. Any open position exits at the 14:30 New York cutoff, subject to modeled fill delay. Use actual bid and ask, and apply latency and residual slippage. The stress case uses a one-second delay and residual slippage of 0.7 times the entry spread or 0.30 Nasdaq points, whichever is greater. The model assumes zero index commission and no overnight swap. It omits fills when the quote path is incomplete. Missing sessions still count toward elapsed inactivity after a trial starts. For the full signal and cost rules, see the [frozen protocol](PROTOCOL.md).

Each trial resets to $5,000. The model caps planned trade risk at $50, uses a $75 internal daily stop and $4,700 internal equity floor, and enforces the $200 daily loss limit and $4,600 hard equity floor. It checks the 30-calendar-day inactivity cutoff before each eligible day's entry. It requires $400 booked, two nonzero-P&L trading days and under 30% of gross winning P&L from Quick Strike trades. Fixed trials have 180 cash-market weekdays. Rolling starts can be uncapped, with only the available data setting the end of the observation period. [FundedNext trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Quick Strike rule](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext)

## Previously studied feed

At the assumed 0.01 lot minimum and 0.01 lot step, two of six scheduled 180-weekday blocks passed after stressed costs. The schedule was anchored on the first covered session and each block reset its starting balance.

| Account start | Date target booked | Net | Trades | Longest gap from start or prior fill | Lowest marked equity | Worst intraday P&L |
|---|---|---:|---:|---:|---:|---:|
| 6 Jul 2022 | 13 Dec 2022 | +$401.67 | 35 | 14 calendar days | $4,931.01 | −$46.34 |
| 8 Dec 2023 | 5 Jun 2024 | +$437.23 | 41 | 17 calendar days | $4,987.92 | −$42.24 |

Three of the other four scheduled blocks expired on inactivity and one finished below target. Across July 2022 through October 2026, the $50 fixed-sizing ledger recorded 316 eligible trades and a four-day median time between fills. Two trade gaps lasted 34 and 35 calendar days. A third lasted 64 days across a 2025 archive outage. Net on that continuous fixed-sizing ledger was +$333.80, or −$141.71 after removing the five largest winners. The 232 passing starts out of 907 rolling 180-weekday starts overlap heavily. They describe sensitivity to the start date.

The previously viewed 2–25 November 2026 sample recorded six stressed fills across 18 observed sessions, +$124.64 closed net and a +$245.31 peak booked gain. The maximum time between fills was four calendar days and the first trade came eight days after the start. The old overnight-gap variant took four trades and booked −$1.47 in the same sample. November 25 is the most recent complete cash session in the run. Nasdaq closed on November 26 for Thanksgiving and scheduled a 13:00 ET close on November 27. [Prior N2 replay](../fresh/REPORT.md) · [Nasdaq holiday schedule](https://www.nasdaq.com/holiday-trading-hours)

## FundedNext terms and sizing sensitivity

- The dedicated inactivity FAQ gives 30 consecutive calendar days, while the general objectives page gives 60. All results here use 30. The dedicated minimum-days page specifies two trading days per phase for accounts purchased or reset on or after 12 October 2026 and five before then. [Inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Minimum trading days](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges)
- The instrument is NDX100 with a published contract size of 10. Minimum volume and volume step are absent from the public fields reviewed. The local MT5 cache contains MetaQuotes-Demo and the independent archive contains HistData NSXUSD. The tested lot settings remain conditional on the FundedNext server's NDX100 specification. [Symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Contract specification instructions](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)
- The frozen model uses 1:10 as a conservative sizing assumption and caps estimated margin at $1,250. FundedNext's published Stellar Lite index leverage is 1:25 in the challenge and 1:15 in the funded stage. At 1:25 with the same cap and $50 risk, three of six previously studied windows passed at a 0.01 minimum and zero passed at 0.10. The November result was unchanged at 0.01 and had zero fills at 0.10. [Published leverage](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

## Reproduction

- `python -B multiasset400/opening-range/run.py` reads the existing MetaQuotes-Demo MT5 archive. The JSON output records missing sessions, execution outcomes, source hashes and per-account results.
- `python -B multiasset400/opening-range/download_histdata.py` retrieves the predeclared HistData archives. `python -B multiasset400/opening-range/run.py --earlier` replays them using the saved calendar. HistData's fixed UTC−05 timestamps are converted to New York time with DST. [HistData file specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Exchange closures for 2020–21](https://ir.theice.com/files/doc_news/archive/15638cee-2935-4422-bcb4-a3733587eb8b.pdf)
- `LOCAL-TRADES.jsonl.gz` and `EARLIER-TRADES.jsonl.gz` contain the modeled fills under both cost settings. Each results JSON includes marked account paths and a setup-day log.
- To repeat the 1:25 margin sensitivity, multiply each trade ledger row's `margin_per_lot` by `10/25` before passing it into the account replay. The risk budget, assumed lot step and $1,250 margin cap stay the same.
