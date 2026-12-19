# U.S. macro-release continuation study

This study tests whether a broad dollar move immediately after a U.S. CPI or Employment Situation release continues after the first 15 minutes. Use the BLS release calendar for April–September 2026. All included releases were scheduled for 08:30 New York time. [CPI release schedule](https://www.bls.gov/schedule/news_release/cpi.htm) · [Employment Situation release schedule](https://www.bls.gov/schedule/news_release/empsit.htm)

For AUD/USD, NZD/USD, USD/JPY and USD/CHF, take the midpoint of the final usable quote in the 30 seconds before 08:30 and 08:45. A usable quote has a positive spread no wider than 2.5 pips. Express each pair's change in the USD direction. Require at least three pairs to agree in direction and the absolute median move to be at least 0.10%. Choose the agreeing pair with the lowest proportional spread at 08:45 and trade in the direction of the USD move. The protective stop is 35 pips from the decision-side quote. Exit by stop or market close at 10:45 New York time. The entry is simulated after 08:45, with no use of the published value or its later revisions.

Use the same account and execution assumptions as the [weekend-gap study](WEEKEND_GAP.md). Keep 08:28–11:00 New York quotes on each release date, in source order. The selected dates fall within daylight saving time, so this is 07:28–10:00 in the source's fixed UTC−05:00 stamp. If any pair has decreasing timestamps on a release date, exclude that date from all four feeds before replay. Report April–June and July–September separately at baseline and doubled costs. A peak below $400 fails the first-phase target screen for this sample.

```text
python macro_release.py --settings portfolio.json --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv > macro-release.json
```

## Quote quality

All six July–September release dates had one-second timestamp reversals in at least one source file. The source-order check excluded them. The independent ordering sensitivity run keeps all dates and sorts each date by the supplied timestamp, preserving file order on ties. This tests the assumption that the recorded timestamps can recover market order. It leaves actual sub-second ordering unresolved. The strategy rules and costs stay fixed across both versions.

## Historical results

The source-order run retained six releases and generated zero trades. The timestamp-sorted sensitivity run restored all 12 dates and still generated zero trades under either cost profile. This supplies no evidence of an after-cost edge or progress toward either phase target. The strategy remains research only.

| Timestamp-sorted input | Quotes | SHA-256 |
|---|---:|---|
| AUD/USD | 182,996 | `241552b00560f88791a8bf6e48c7e7f0ea131187dd6694d85c20984cd9bc324e` |
| NZD/USD | 172,878 | `eebd9b065f6af1fba577ba02f74e4e5a0625e4e87a29947fbe36633c0a10da5e` |
| USD/JPY | 275,618 | `03c4c14572e7e9270da378b64630a0b80672917076b768c96bc0ebe550b07532` |
| USD/CHF | 188,791 | `4f62fce7d892d7d1209fbce9355bad8ee5e90fb467ef185ae1d3a32213529b68` |
