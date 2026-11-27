# Exit-path repair and Nasdaq retests

27 November 2026 · $5,000 Stellar Lite research model

**The repair recovered a real trade on the old tape. The two fresh screens still produced no qualifying strategy.** The conditional $400 windows stayed sealed.

## What changed in the replay

The old engine required a timely cutoff quote and a continuous quote path from entry to the cutoff before considering any bracket exit. The repaired engine resolves the delayed stop or target first and checks continuity only until that execution. A trade reaching the time exit still needs a timely quote at the cutoff. A gap while the position was open, or a stop trigger without a quote to fill it after latency, leaves the trade unresolved. The Nasdaq and S&P runners pass partial quote tails through to this decision. The signal rules and modeled trading costs stay the same.

Regression tests covered long and short stops and targets under base and stressed latency, a gap after exit, missing cutoff quotes, a gap while open, and an unresolved stop. [Replay code](../collect.py) · [Regression tests](test_execute.py)

## What changed on real ticks

On **20 May 2016**, the Nasdaq fade entered at **10:30:01.183** and stopped out at **10:35:55.357** New York. The archive later had a **250-second gap** from 11:05:40.590 to 11:09:50.590. The old code dropped this stopped trade. The repair booked **−$44.03**, moving the 2016 full-window sized diagnostic from **+$318.25 to +$274.22**. The fixed 2016 challenge had already passed on April 6 at +$465.61, so the later trade had no effect on that result.

The before-fix replay matched all 225 archived stressed fills across six setup/window combinations. The repaired ledger contained 226. All six original fixed outcomes reproduced at their original sizing and stayed the same after the fix. Post-expiry and post-target fills can change full-window diagnostics while leaving the old fixed outcome intact.

## Fresh bid/ask screens

I selected the frozen failed-breakout fade and first-hour opening-range drive because they had the strongest earlier fixed results. The two independent blocks used previously unused October–December 2019 and 2020 dates. The additional November–December 2025 run used new HistData quotes over dates previously researched on MetaQuotes-Demo. These are historical CFD proxies. The screen checks positive stressed booked net, no risk stop and a maximum genuine entry gap below 30 calendar days in both fresh-date blocks. The table displays full-window diagnostic net with expiry and target suspension so later real setups remain visible. [Frozen comparators and eligibility rules](PROTOCOL.md) · [HistData bid/ask format](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

| Window | Frozen leg | Actual fills | Stressed net | Longest gap | Lowest equity | Worst daily P&L |
|---|---|---:|---:|---:|---:|---:|
| Oct–Dec 2019 | Drive | 16 | −$242.02 | 13 days | $4,720.07 | −$49.78 |
| Oct–Dec 2019 | Fade | 11 | +$31.19 | 27 days | $4,908.18 | −$43.86 |
| Oct–Dec 2020 | Drive | 12 | +$149.08 | 13 days | $4,930.58 | −$43.60 |
| Oct–Dec 2020 | Fade | 7 | −$74.73 | 40 days | $4,879.90 | −$43.62 |
| Nov–Dec 2025 | Drive | 9 | +$22.90 | 15 days | $4,974.06 | −$46.06 |
| Nov–Dec 2025 | Fade | 8 | +$12.37 | 18 days | $4,936.83 | −$43.09 |

The repaired and legacy ledgers had identical fills in these three windows. At 0.10 minimum lots the two fresh-date windows still rejected both legs. The fade's 2020 entry gap increased to 48 days. The diagnostic net shown for the fade includes trades after the point at which a strict account would have expired.

2019 had incomplete signal bars on 22 October. The only session with no quotes in the 2020 block was 30 November, after the fade's first fill on 10 November. The first 30 days of that fade account had signal coverage. Its sole confirmed October fade on 16 October was blocked by the frozen news rule. All 39 sessions in the 2025 feed check had signal coverage.

The fresh rows use published 1:25 challenge leverage, the $50 planned-risk and $1,250 margin caps, one-second latency, and observed bid/ask. The final 2019 fade result is +$31.19. The preliminary +$22.99 came from applying the margin conversion twice in the temporary comparison report and was replaced after checking the archived account balances. The account-specific NDX100 lot minimum and step remain unverified. [FundedNext symbol terms](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [30-day inactivity rule](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd) · [Loss limits](https://fundednext.com/general-rules/cfds/trading-objectives)

## Reproduction

Run `python -B multiasset400/exit-path-audit/test_execute.py`. Run `python -B multiasset400/exit-path-audit/compare.py 2019Q4` and repeat for `2020Q4`, `2025ND` or the five archived years. The per-window records include quote-source hashes, exact fills, day coverage and both old and repaired account projections.

[2016 restored trade](2016-RESULTS.json) · [2019 fresh ledger](2019Q4-RESULTS.json) · [2020 fresh ledger](2020Q4-RESULTS.json) · [2025 second-feed ledger](2025ND-RESULTS.json)
