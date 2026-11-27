# Recent Nasdaq fade replay

27 November 2026 · $5,000 Stellar Lite Phase 1 model

**Neither the original fade nor the added setup earned $400 in the two recent fixed trials.** Lowering planned risk kept both new-feed accounts active through their 180-session trials. Both still lost money, and the 2025 account later expired in an extended replay.

## Inactivity repair tested

The unchanged setup waits for a qualifying first-hour breakout followed by a five-minute close back inside the opening range. The added setup takes a failed push that happens within a single five-minute bar from 10:00 to 11:30 New York. From a prior close inside the range, price must sweep one edge by at least 0.30 times the recent median M15 range, then close decisively back inside. The first qualifying signal of either type consumes the day. Both entries have price-based stops and use the same intraday risk controls. The age of the last trade is absent from the entry logic. [Frozen rules and test dates](RECENT-FADE-PROTOCOL.md)

I used two quote feeds. HistData NSXUSD bid/ask ticks for January–October 2025 and January–October 2026 were new to the study. The dates themselves had been used to research other strategies on MetaQuotes-Demo USTEC. The $5,000 fixed accounts start at the first complete cash session of each year and run for up to 180 scheduled full cash sessions. [HistData tick format](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

## Recent fixed-account results

Main results use stressed costs, 1:25 leverage and the assumed 0.01 lot minimum and step. The two previously unused HistData archives supplied 54.0 million observations across 417 scheduled sessions. Five sessions were incomplete, including one without exit-window quotes.

| HistData fixed trial | Frozen fade at $50 risk | Fade with added entry at $50 risk | Frozen fade at $25 risk | Fade with added entry at $25 risk |
|---|---:|---:|---:|---:|
| 2 Jan–23 Sep 2025 | −$297.06, expired | −$297.06, expired | −$218.37, active | −$167.20, active |
| 2 Jan–21 Sep 2026 | −$297.64, expired | −$297.64, expired | −$87.64, active | −$87.64, active |

At $50, the lowest marked equity was $4,702.94 in 2025 and $4,702.36 in 2026. The worst intraday losses were $43.92 and $44.19. These cleared the firm limits in both fixed trials. At $25, the longest observed trade gaps during the fixed trials were 20 and 22 days. The 2025 account subsequently expired when the replay extended through October. Under stress, the best booked gain from any start on the new feed was +$301.32 for the combined setup in 2026 at $50 risk. Neither feed produced a $400 rolling pass at any tested sizing or modeled cost.

## Why each account stopped trading

- **The risk floor prevented valid entries on HistData.** At $50 planned risk, the fixed trial in each year lost nearly $300. The $4,700 sizing floor left only $2.93 of available risk after the last 2025 fill and $2.35 in 2026. Four actual setups in each case arrived before the inactivity cutoff and all needed more risk at the assumed broker minimum. Cutting risk to $25 was a follow-up diagnosis on the same saved signals. The $50 reference results reproduced exactly with the replay's default setting.
- **The demo feed also showed gaps in qualifying signals.** The 2025 ledger had 32 days between the 6 February and 10 March fills across 20 covered cash sessions. In 2026 there were 35 days from 9 January to 13 February across 20 covered and three incomplete sessions. The fixed accounts expired at −$114.63 and −$44.34. Both also expired at $25 risk. The 2025 demo archive has a separate summer outage, including the missing August file. The independent feed separates that outage from setup availability.
- **The added entry was too rare to solve expiry.** On the new feed it increased eligible fills from 32 to 35 in 2025 and from 41 to 43 in 2026 across January–October at $50 full planned risk. An earlier added signal displaced an original signal once in 2025. On the 2026 demo feed the three added fills broke the March–May gap and lost a combined $130.41. They arrived after the gap that had already expired the fixed account in February.

## Most recent complete sessions

On MetaQuotes-Demo from 2–25 November 2026, the frozen fade took three trades and booked +$99.50 after stressed costs. It had a 10-day maximum gap from start or prior trade, a $4,995.31 marked equity low and a −$16.47 worst intraday P&L. The new entry found zero qualifying setups in this period. This short sample ended at 18 cash sessions. November 26 was a holiday and November 27 closed at 13:00 Eastern, ahead of the 14:30 cutoff. [Nasdaq holiday hours](https://www.nasdaq.com/holiday-trading-hours)

## Model and reproduction

- Check for $400 in closed profit, a $200 daily loss limit, a $4,600 hard equity floor, and expiry after 30 calendar days without a trade. The $75 internal daily stop and $4,700 sizing floor are stricter. The $50 planned risk and $1,250 margin caps are the same as the older replay. The dedicated inactivity FAQ gives 30 days and the general objectives page gives 60. This run uses 30 and the current two-day minimum, with Quick Strike below 30%. [Inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Minimum trading days](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges)
- Base and stress replays use observed bid and ask, 250 milliseconds or one second of latency, and residual slippage with floors. The intraday CFD model assumes zero index commission and no overnight swap. Use 1:25 as published challenge leverage, plus 1:10 and 0.10-lot minimum sensitivities. The assumed 0.01 lot minimum and step are unverified for an actual FundedNext account. [Published index leverage](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Account symbol specification](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)
- Run `python -B multiasset400/opening-range/recent_fade.py histdata 2025` and repeat for 2026. Use `metaquotes` for the terminal cache and `november` for its short latest sample. Both feeds use the original saved high-impact calendar screen. Run `python -B multiasset400/opening-range/fade_risk.py` for the $25 replay from the saved tick fill ledgers.

[2025 new-feed ledger](RECENT-FADE-HISTDATA-2025.json) · [2026 new-feed ledger](RECENT-FADE-HISTDATA-2026.json) · [November demo check](RECENT-FADE-METAQUOTES-NOVEMBER.json) · [$25 sizing replay](RECENT-FADE-RISK25.json)
