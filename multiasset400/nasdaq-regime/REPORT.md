# Nasdaq drive and fade under a frozen volatility filter

**The fresh rule earned a profit in both screens and failed the 30-day rule in one.** The two $400 validation windows stayed sealed.

## Where the 2019–2020 flip came from

The opening drive moved from −$242.02 in Q4 2019 to +$149.08 in Q4 2020. Shorts moved from −$253.75 on 12 trades to +$91.07 on seven. That $344.82 swing explains 88% of the overall change. Target fills rose from two of 16 trades to five of 12. Longs contributed a smaller change from +$11.73 to +$58.01.

The fade moved from +$31.19 to −$74.73. Its three 2019 shorts made +$144.95, while eight longs lost $113.76. Its three 2020 shorts lost $65.95. Zero 2020 fade trades hit target, down from three in 2019. The best 2019 fade earned $92.54, more than that quarter's total. These are close-out attributions for small samples. They identify where the P&L flipped.

Among sessions with complete prior histories, median trailing daily volatility was 0.67% in 2019 and 1.82% in 2020. That is consistent with a regime change. The old data also shows the limits of that explanation. The frozen route chose the drive on 20 days in predominantly quiet 2019 and still lost $123.69 overall. Its +$276.19 retrospective 2020 result excluded the final 21 sessions after the 30 November archive outage broke the close history. That removes three actual December drive losses from this diagnostic. The old-quarter comparison identifies plausible mechanisms and cannot establish volatility as the cause.

## One rule, frozen before the fresh dates were scored

Use the sample standard deviation of the last 20 close-to-close log returns from full New York cash sessions. Volatility of **1% per day or above routes to the drive**. Below 1% routes to the fade. Use the previous 21 closes only. A missing close pauses routing until the history is complete again. The two entry rules, slippage, stops and time exits stay unchanged and share the repaired replay. The route is fixed ahead of each open. No substitute trade and no inactivity-driven order. [Frozen protocol](PROTOCOL.md)

## Results on two unused Nasdaq Q4 quote windows

| Fresh bid/ask window | Median prior daily volatility | Drive / fade days | Stressed net | Fills | Longest actual gap |
|---|---:|---:|---:|---:|---:|
| Oct–Dec 2016 | 0.79% | 0 / 62 | +$144.41 | 6 | **31 days** |
| Oct–Dec 2018 | 1.85% | 53 / 8 | +$117.04 | 16 | 16 days |

The 2016 gap ran from 11 November to 12 December, so the strict 30-day account would have expired on 11 December. Every session inside that gap had enough signal bars. The two confirmed fades inside it, on 7 and 9 December, were blocked by the unchanged news rule. The tabulated full-window net is a diagnostic that includes subsequent fills. The unfiltered fade showed the same 2016 result and gap. The unfiltered drive lost $104.89 in 2016, with an 18-day maximum gap. In 2018, the unfiltered drive earned $170.79, above the router's $117.04. The unfiltered fade earned $21.05.

Lowest marked equity was $4,990.56 in 2016 and $4,966.16 in 2018. Worst intraday P&L was −$43.52 and −$46.19. Both cleared the $200 daily loss and $4,600 static floor. The 0.10 minimum-lot sensitivity left the routed results and gate unchanged. The $50 cap is planned risk. Exact FundedNext NDX100 volume terms and fills remain unverified. [30-day inactivity FAQ](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Trading objectives](https://fundednext.com/general-rules/cfds/trading-objectives) · [Published symbol conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

The results support testing volatility as a routing input. A clean regime label still leaves too few qualifying fades to stay active in quiet periods.

## Reproduction

Run `python -B multiasset400/nasdaq-regime/replay_regime.py 2016` and repeat for 2018, 2019 and 2020. The two latter runs match the previously recorded unfiltered decision times, prices, exits and P&L. Each artifact includes actual case dates, prior volatility, quote provenance and the side-by-side accounts.

[2016 fresh screen](Q4-2016.json) · [2018 fresh screen](Q4-2018.json) · [2019 attribution](Q4-2019.json) · [2020 attribution](Q4-2020.json)
