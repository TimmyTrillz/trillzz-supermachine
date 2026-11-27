# Nasdaq N2 fresh-data and strict inactivity audit

**27 November 2026 — there is no repeat $400 pass under 30-day inactivity.** November's prospective replay recorded zero passes, an earlier sample outside the original N2 study recorded zero, and the original 2023–October 2026 test produced only one date-separated pass when rerun with a 30-day cutoff.

## Fresh test

I used the existing frozen 10:30 New York signal, $50 planned risk, one position per day, 14:30 time exit, $75 internal daily stop and the $4,700 internal equity floor. The result retains bid/ask spread and the original latency and slippage profiles, with zero explicit index commission as modeled in the original study. October 30 supplied only the carry-in cash close. The newly retrieved TradingView calendar used the same country and impact query as the original. None of the four November signals fell in the news exclusion window.

| Sample | Stress trades taken by the first account | Net | Lowest marked equity | Worst intraday loss | $400 passes across all historical starts |
|---|---:|---:|---:|---:|---:|
| 2–25 Nov 2026 prospective, 18 weekdays | 4 | −$1.47 | $4,950.01 | $36.76 | 0 of 18 |
| 6 Jul–30 Dec 2022, outside the original N2 sample | 18 | +$66.51 before expiry | $4,929.96 | $45.52 | 0 of 125 |

The November baseline net was −$2.91. With the 0.01 lot assumption, the stressed account's highest booked gain was +$32.84. Summing only all profitable November fills makes an optimistic upper bound of +$68.87 under stress. The account was still open when the short sample ended. It had not completed a full validation period. The November trades sized to 0.01–0.04 lots, so the 0.10-minimum scenario executed none. The extra 2022 replay had 24 news-filtered eligible stressed trades over the whole sample under 0.01, of which 18 occurred before the primary account expired. The 2022 comparison uses a historical cache and the same news model. It predates this strategy's original test period.

## Original historical result under 30 days

The 2023–October 2026 stressed ledger was replayed from all 1,000 weekday starts with no 180-weekday deadline. There were 74 overlapping passes, all belonging to one date-separated sequence. The retained path started on 12 January 2023 and booked +$435.14 on 18 May 2023. The previously reported 2024 repeat expired under 30 days because one gap between trades was 53 days.

## Product terms

- FundedNext's dedicated CFD inactivity FAQ explicitly specifies **30 consecutive calendar days**, including weekends and holidays. Its general trading objectives page separately lists **60 days**. The strict run uses 30. The account-specific applicable term remains to be confirmed when those pages conflict. [Dedicated inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives)
- FundedNext confirms NDX100 as a supported symbol and publishes an index contract size of **10**. The official symbol page exposes bid, ask, spread and contract size. I also queried its NDX100 public quote feed. The symbol-page fields and feed response did not expose **minimum volume** or **volume step**. The available MT5 cache is MetaQuotes-Demo. Verifying those two values requires NDX100's Specification panel on the actual FundedNext server. The 0.01 result is conditional on that specification. [Tradable symbols](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts) · [Contract size and MT5 Specification](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) · [Official symbol page](https://fundednext.com/symbols)

## Reproduction

Run `python -B multiasset400/fresh/replay.py` for November and add `--earlier` for 2022. It reads local MetaQuotes-Demo USTEC cache files and the two archived TradingView calendar snapshots. Source hashes and full modeled fills are in the JSON artifacts. Real FundedNext fills, exact commission and launch terms were not available from this quote proxy. No orders were placed.

[November results](RESULTS.json) · [November day log](DAY-LOG.csv) · [Earlier sample](EARLIER-RESULTS.json) · [Strict uncapped historical replay](HISTORICAL-30-UNCAPPED.json) · [Frozen protocol](PROTOCOL.md) · [2022 cash closure calendar](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx)
