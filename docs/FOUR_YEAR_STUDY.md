# Four-year, nine-pair strategy study

The study covers October 2022 through September 2026. It uses AUD/USD, NZD/USD, USD/JPY, USD/CHF, USD/CAD, USD/SGD, USD/NOK, USD/MXN and USD/ZAR. Run all rules unchanged in both two-year halves. No fitting or parameter selection uses either half.

| Strategy | Rule |
|---|---|
| Futures crowding | On Mondays, normalize noncommercial long minus short currency futures positions by open interest. Compare the latest eligible report to the preceding 26 reports. Fade the largest standardized extreme of at least 1.75 standard deviations. Use reports aged 60–70 calendar days as a publication buffer. USD/SGD and USD/NOK are outside this signal's futures universe. [CFTC Legacy Futures Only](https://publicreporting.cftc.gov/Commitments-of-Traders/Legacy-Futures-Only/6dca-aqww) |
| Treasury curve pulse | Buy USD if the two-year Treasury yield rose at least 12 basis points over five observations and rose at least 6 basis points more than the ten-year yield. Sell USD on the symmetric decline. Enter the lowest proportional-spread eligible pair. [Two-year yield](https://fred.stlouisfed.org/series/DGS2) · [Ten-year yield](https://fred.stlouisfed.org/series/DGS10) |
| Equity reversal | Buy AUD, NZD, MXN or ZAR against USD when the S&P 500 falls at least 3% over five observations and then rebounds at least 0.5% on the next observation. Sell the currency on the symmetric reversal. Use the lowest proportional-spread eligible pair. [S&P 500 daily close](https://fred.stlouisfed.org/series/SP500) |

The Treasury and equity rules use observations aged 3–8 calendar days. These are retrieved data vintages with modeling buffers. The buffers do not reconstruct the exact vintage known to traders on every date.

Each strategy enters at 15:30 UTC on a valid signal date and closes by stop or at 16:00 UTC. The decision uses the last positive-spread quote in the minute before entry and allows up to four basis points of spread. The stop is at least 15 pips and at least 25 basis points for crowding and equity reversal, or 20 basis points for the Treasury rule. Use the existing one-position portfolio. For simultaneous pending entries, combined-account priority is crowding, Treasury curve, then equity reversal.

Compare the existing fixed 0.01-lot, $1,000 notional account to a research-only risk-sized scenario capped at $4,000 notional. The latter can choose whole broker lot increments up to the existing $12.50 stop-risk cap, with the existing 0.25% equity constraint and simulated $300 free-margin allowance. The normal portfolio settings retain their $1,000 default. Both scenarios use $4 commission per lot per side, spread from the historical quotes and one tick of slippage per fill. Stress doubles commissions and slippage. The intended holding window is intraday, with no modeled financing charges. The fill timeout is 30 seconds and simulated latency is 100 ms.

Screen the observed realized path at $400. If it qualifies, start a fresh modeled account on the next available trade date and replay the remaining signals for $200. Require at least two trading dates per phase. A simulated pass still needs broker-specific native MT5 verification, including intratrade equity and execution. [FundedNext targets](https://fundednext.com/static/general-rules/cfds/trading-objectives)

## Reproduce

Keep 15:28–16:05 UTC on scheduled signal dates from the [HistData Generic ASCII bid/ask files](https://www.histdata.com/f-a-q/data-files-detailed-specification/). Convert the fixed UTC−05:00 timestamps to ISO format. Preserve the original files and stable-sort by their supplied timestamp, retaining order on ties. Exclude a date across all markets if a source quote moves backward more than one second. The seven previously normalized markets reuse their existing October 2023–September 2026 windows.

Provide Treasury and equity CSVs with `observation_date,DGS2,DGS10` and `observation_date,SP500` headers. The CFTC CSV needs the report date, contract code, open interest and noncommercial long and short counts. Allow a 26-report warmup before October 2022 for the CFTC data. Use the existing [portfolio settings](PORTFOLIO_REPLAY.md).

```text
python four_year_study.py --settings portfolio.json --rates treasury.csv --equity sp500.csv --cot cot.csv --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv --quotes USDCAD=usdcad.csv --quotes USDSGD=usdsgd.csv --quotes USDNOK=usdnok.csv --quotes USDMXN=usdmxn.csv --quotes USDZAR=usdzar.csv > four-year.json
```

## Original replay results

| Strategy | Fixed baseline | Fixed stress | Risk-sized baseline | Risk-sized stress |
|---|---:|---:|---:|---:|
| Futures crowding | −$78.85 | −$92.03 | −$183.80 | −$167.70 |
| Treasury curve pulse | +$37.56 | +$25.26 | +$130.84 | +$81.44 |
| Equity reversal | −$2.19 | −$4.17 | −$13.75 | −$25.08 |
| Combined account | −$7.32 | −$32.43 | −$65.22 | −$147.91 |

The original replay used 7,743,537 quotes on 302 scheduled dates. None of the 16 runs reached the $400 Phase 1 screen. The largest cumulative realized gain was $280.86 for Treasury under risk sizing at baseline costs. The same run lost $42.67 in the later half and included 12 overnight trades following expired exits, so its total is an incomplete measure of the intended intraday strategy. The fixed combined account closed 266 trades across eight pairs. The risk-sized crowding runs stopped admitting positions after losses exhausted the account's risk budget.

The new feeds contained 409 one-second timestamp reversals. The normalized files retained source order on ties and no dates were excluded for larger reversals. Original archives are preserved. 

| Input | SHA-256 |
|---|---|
| AUD/USD | `d0e9f73d789bd3152e1c4e372ee7e26cfc285719fc5d990ce90236068c9e92d7` |
| NZD/USD | `7a010f4e305c2bcaa56ce09d5c16b8904f39dc6127fcdbc966faeb2405aa2cad` |
| USD/JPY | `d651c7af59add07bef5838b32719225c28e6dedc7396687f032a53d5a0ad444b` |
| USD/CHF | `70c5ea1c7c674ada70352b17252042764c0dca4730f9702c0869cacc7acfe8b3` |
| USD/CAD | `b52a94adfd7ea95b4e431db7e1e3c014bab326dba4fe02f4117276b029e47b38` |
| USD/SGD | `1b009166a696ad1dfdf236e79bd466afa4baf51c3a3fa81a3a7af9af45b2c8a8` |
| USD/NOK | `b1343b5e4c6a21702d8c83fb282f2c9c4dc618c61e2b11277aa025897d13a32b` |
| USD/MXN | `e14c26ccaa6f857f8e7ba076c0cac6a90ad6ea9bdaecf3a4f1a65b2b50e12f5b` |
| USD/ZAR | `5fea1708c6bee4c731ed93e9c834e2d1aa9be448d535925389b4b48983567c6e` |
| Treasury yields | `af8535a9996d2d7b91bd93b607b852708cab90b710612231fdafdf07a5d761ce` |
| S&P 500 | `c9fc13fd8755e0284a2fb1f86e7bf47f266d84947b360f6354e0311fd4e80fb3` |
| CFTC positions | `1b997d6b4f132c7f773767c3effddb6b1c65aff170ac30045815f7abeaad4bfa` |

## Exit coverage sensitivity

Keep the Treasury signals and their input files fixed. Re-run with `--only treasury-curve --persistent-exit`. Leave an active position's scheduled market close queued until the first subsequent executable quote and keep its stop active. Where a source window lacks an eligible quote after the scheduled close, add the first later positive-spread source quote to the execution file. Pass each augmented file with `--execution-quotes SYMBOL=PATH`. The runner derives decisions from the original files. Debit an illustrative $8 per lot per New York rollover at baseline and $16 at stress, with triple Wednesday. The sensitivity tests the data gap and exit policy using recorded prices. Actual broker swap and quote availability need separate verification.

The focused Treasury sensitivity closed 152 trades under each profile, with zero expiries or overnight holds. The risk-sized baseline result changed from +$130.84 to −$81.00, and its realized peak changed from $280.86 to $42.38. Stress changed from +$81.44 to −$138.44. Some original exit gaps lasted one to two hours. These outcomes make the earlier positive figures unsuitable as evidence for the intended strategy.

The same exit policy was then applied to all three rules and the combined account without `--only`. The decision inputs were trimmed to the already-audited minute before entry. The resulting nine files contain 198,535 decision records. Eight executed markets use 6,906,061 execution quotes, with 138 additional source ticks for exit coverage. All execution inputs passed structural checks. USD/NOK was available for selection but generated no orders.

| Strategy | Fixed baseline | Fixed stress | Risk-sized baseline | Risk-sized stress |
|---|---:|---:|---:|---:|
| Futures crowding | −$42.92 | −$56.77 | −$148.81 | −$149.14 |
| Treasury curve pulse | −$21.09 | −$35.41 | −$81.00 | −$138.44 |
| Equity reversal | −$2.19 | −$4.17 | −$13.75 | −$25.08 |
| Combined account | −$59.30 | −$86.96 | −$148.52 | −$149.18 |

The fixed-size combined run closed 293 trades. The baseline risk-sized combined run closed 217 and the stress run closed 156. None had overnight holds or positions remaining at the end. Every corrected run finished negative and the best realized peak was $42.38. No account reached the $400 threshold that starts phase two.

| Execution input used by the corrected study | SHA-256 |
|---|---|
| AUD/USD | `0d520f5a4879da0f5ced7680f2c4ca7f76be99a62bd679b68f7bc2d9037eea02` |
| NZD/USD | `a5ab0df60945cb0fd6ae0b0a6186704085d87470273a00b7bc19653573c6de9f` |
| USD/JPY | `aece3f6bcf0b7f205c1774993a3072a6a4cc5a3d7718abab8ede40eebd9f5fd8` |
| USD/CHF | `a1c1d4f535680b92c37cf5563c9234e101f8c08dc1398704124f558996898969` |
| USD/CAD | `f6dafa913cf20767a488ea8390035afe727c20c72f6a06f24bbab26066914612` |
| USD/SGD | `5c836e09cbb7ed9b0cbc2b288b48a89fe2240e08fa7179e42e5054e5913b4cc0` |
| USD/MXN | `3a94c3b0db78076ce69dc139bdce7d59a3871c5e442a120d7526139268265d17` |
| USD/ZAR | `9af81292c7e260704cce1caa0025ae3691245724b4f2f61ff407d5fa2acb29fb` |
