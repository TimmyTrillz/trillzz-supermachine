# WTI after scheduled EIA inventory releases

**The screen failed.** The covered 2022 release response barely differed from matched non-release moves. The executable rule lost money after costs and went 70 calendar days between fills. The 2023 quote window failed the coverage gate. Both fixed $400 tests remain sealed.

## Release and quote verification

I reconstructed issue dates from the official Weekly Petroleum Status Report archive and linked each release to the published regular 10:30 New York schedule. The times are scheduled release timestamps. The archived issues verify the publication dates, with no claim about the exact second each file reached the market. Off-Wednesday issues and the two combined reports on 29 June 2022 and 15 November 2023 were excluded from regular releases. All publication dates were excluded from control eligibility. [EIA archive](https://www.eia.gov/petroleum/supply/weekly/archive/) · [EIA release schedule](https://www.eia.gov/petroleum/supply/weekly/schedule.php) · [June 2022 delay](https://www.eia.gov/pressroom/releases/press506.php) · [November 2023 delay](https://www.eia.gov/pressroom/releases/press545.php)

The initial 2024–2025 selection returned no ZIP for either January pilot at HistData. The public Dukascopy WTI endpoint returned HTTP 429 on both pilot dates. I froze 2022–2023 as a coverage fallback before any market-response scoring. HistData WTIUSD supplies timestamped bid and ask and uses fixed UTC−05. The replay applies New York daylight saving time to the event and order clocks. These prices proxy USOUSD. [Fallback record](DATA-FALLBACK.md) · [HistData tick format](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Dukascopy historical export](https://www.dukascopy.com/api/data/get/historical-data-export)

| Development year | Regular releases covered | Candidate control days covered | Status |
|---|---:|---:|---|
| 2022 | 43/43 | 97/97 | Scored |
| 2023 | 20/41 | 46/95 | Below the 90% release coverage gate |

In 2023, 18 regular releases missed at least one required 15-second anchor and three December releases had no quotes in the required window. Scoring stopped at preflight for that year. Evidence on the usable days does not represent the missing dates.

## Did the release response beat the control?

The rule required the initial 10:30–10:45 move to be at least one typical pre-release M15 range, denoted O, then measured continuation in that direction from 10:50 to 11:35. Tuesday and Thursday controls used the identical clock, matching in the same direction with comparable initial move and pre-event range within seven days. Controls were assigned without reusing a day and without using the subsequent response. [Frozen protocol](PROTOCOL.md)

Only **seven of 13 qualifying 2022 releases** had a valid matched control. Releases averaged +0.333 O and controls averaged +0.326 O. The difference of **+0.007 O** had a 90% month-cluster bootstrap interval of **−0.318 to +0.256 O**. This covers a meaningful move in either direction and misses the frozen requirement of 15 matches per year and a positive lower bound. The comparison concerns continuation after the observed release impulse. It cannot identify the effect of crude inventory surprises, separate crude from the rest of the report, or remove all weekday and overlapping-news effects.

## Costs, frequency and account fit

Using bid/ask ticks, one-second latency, adverse residual slippage and FundedNext's published cost assumptions, the 13 sized 2022 trades lost **$107.17**. The $7 round-trip commission sensitivity lost **$56.63**. The 0.10 minimum lot sensitivity produced identical outcomes. The stressed account's lowest marked equity was **$4,788.38**, and its worst day was **−$54.52**. The $50 cap was planned risk, with execution able to exceed it. [FundedNext symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Contract size](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments)

The longest actual entry gap was **70 calendar days**, from 12 January to 23 March 2022. Seven regular releases inside the gap had complete quotes and each fell below the impulse threshold. No order was rejected by the spread filter. The fee model assumes $7 per side under the published per-side convention, 100 barrels per lot and 1:25 challenge leverage. Broker-specific execution, margin calculation and lot step still need confirmation. [30-day inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives)

The covered year failed the control, cost and frequency screens independently of the 2023 data problem. A second quote source could address the 2023 coverage shortfall. The measured 2022 loss and gaps remain.

## Reproduction

Run `python -B wti-eia-study/replay.py 2022`, then repeat for 2023. Each dated coverage audit is written before scoring. Run `python -B wti-eia-study/summarize.py` for the fixed decision gates and matched-control interval. The replay consumes the saved EIA archive and monthly WTI data. No 2020 or 2021 validation quotes were opened.

[2022 coverage census](2022-COVERAGE.json) · [2023 coverage census](2023-COVERAGE.json) · [2022 matches and sized fills](2022-SCREEN.json) · [Decision record](DECISION.json)
