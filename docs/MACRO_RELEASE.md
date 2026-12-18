# U.S. macro-release continuation study

This study tests whether a broad dollar move immediately after a U.S. CPI or Employment Situation release continues after the first 15 minutes. Use the BLS release calendar for April–September 2026. All included releases were scheduled for 08:30 New York time. [CPI release schedule](https://www.bls.gov/schedule/news_release/cpi.htm) · [Employment Situation release schedule](https://www.bls.gov/schedule/news_release/empsit.htm)

For AUD/USD, NZD/USD, USD/JPY and USD/CHF, take the midpoint of the final usable quote in the 30 seconds before 08:30 and 08:45. A usable quote has a positive spread no wider than 2.5 pips. Express each pair's change in the USD direction. Require at least three pairs to agree in direction and the absolute median move to be at least 0.10%. Choose the agreeing pair with the lowest proportional spread at 08:45 and trade in the direction of the USD move. The protective stop is 35 pips from the decision-side quote. Exit by stop or market close at 10:45 New York time. The entry is simulated after 08:45, with no use of the published value or its later revisions.

Use the same account and execution assumptions as the [weekend-gap study](WEEKEND_GAP.md). Keep 08:28–11:00 New York quotes on each release date, in source order. The selected dates fall within daylight saving time, so this is 07:28–10:00 in the source's fixed UTC−05:00 stamp. If any pair has decreasing timestamps on a release date, exclude that date from all four feeds before replay. Report April–June and July–September separately at baseline and doubled costs. A peak below $400 fails the first-phase target screen for this sample.

```text
python macro_release.py --settings portfolio.json --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv > macro-release.json
```
