# Five-year, ten-pair strategy study

Test October 2021 through September 2026 on AUD/USD, NZD/USD, USD/JPY, USD/CHF, USD/CAD, USD/SGD, USD/NOK, USD/MXN, USD/ZAR and EUR/USD. The rules stay fixed when comparing October 2021–September 2023 with October 2023–September 2026.

| Strategy | Signal |
|---|---|
| Quote-update imbalance | On Mondays, Wednesdays and Fridays, count midpoint changes from 15:00 to 15:10 UTC. Require 20 changes, a directional imbalance of at least 35% of changes, net movement of at least 42% of total movement, and an absolute move of at least four basis points. Require the signed count and price move to agree. Follow the direction in the pair with the strongest count imbalance. These are quote updates. The feed supplies no traded-volume information. |
| Policy-rate divergence | On the first Wednesday of each month, compare the non-USD area's policy rate with the U.S. rate. Use values available from a cutoff ten calendar days earlier and compare with the cutoff 100 days earlier. Require a current differential of at least one percentage point, an increase in its absolute size of at least 0.25 points and no sign reversal. Favor the higher-rate currency, selecting the largest eligible differential. USD/SGD is outside this rate comparison. The intended intraday trades test an association with price and do not earn overnight carry. [BIS central bank policy rates](https://data.bis.org/topics/CBPOL/data) |
| Corporate credit spread | On Tuesdays and Thursdays, compare the latest eligible Baa corporate spread with the observation ten releases earlier. Widening of at least 20 basis points selects long JPY or CHF against USD. Narrowing of at least 20 basis points selects long AUD, NZD, MXN or ZAR against USD. Choose the eligible pair with the lowest proportional spread. Apply a three-calendar-day publication buffer and reject observations older than eight days. [FRED Baa corporate spread](https://fred.stlouisfed.org/series/BAA10Y) |

Decision quotes must have positive spreads of at most three basis points. The trade requires an eligible mark in the minute before 15:10 UTC. Enter with 100 ms latency and a 30 s entry timeout. The stop is the wider of 15 pips and 25 basis points of midpoint. Queue an exit at 15:30 UTC and retain that instruction until the next recorded executable quote, with the stop active throughout.

Run fixed 0.01-lot positions with a $1,000 gross-notional cap and a separate research scenario sized to the existing stop risk with gross notional limited to $4,000. The larger scenario retains the $12.50 and 0.25% per-trade stop-risk limits. It assumes up to $300 free margin. Baseline uses $4 commission per lot per side and one tick of slippage per fill. Stress doubles both. If a position carries over the modeled rollover, charge $8 per lot at baseline or $16 under stress with triple Wednesday. These are research assumptions. The combined account takes one position at a time and prioritizes pending signals in the listed strategy order.

Screen realized profit against the $400 Phase 1 target. If a run qualifies, restart a $5,000 model account on subsequent trading dates to test the separate $200 Phase 2 target. Require two distinct trading dates for each phase. A broker-specific result still needs native MT5 and intratrade equity verification. [FundedNext trading objectives](https://fundednext.com/static/general-rules/cfds/trading-objectives)

## Reproduce

Use [HistData Generic ASCII bid/ask quotes](https://www.histdata.com/f-a-q/data-files-detailed-specification/) with their fixed UTC−05:00 clock. Retain the 14:59–15:35 UTC windows on strategy dates and the first positive-spread quote later in the source day if no eligible exit quote appears before 15:35. Stable-sort by the recorded timestamp and preserve order on ties. Drop a source date from all pairs if a retained quote moves backward by more than one second. The original archives remain separate. The BIS and FRED inputs are retrieved data vintages with the stated publication buffers.

The runner audits the feature windows and separate execution windows for scheduled entry and exit dates. It fingerprints the original normalized sources to verify that the decision and execution subsets come from the same input. Use the [portfolio settings format](PORTFOLIO_REPLAY.md). Convert daily BIS observations to `date,currency,rate` and use the FRED `observation_date,BAA10Y` CSV.

```text
python five_year_study.py --settings portfolio.json --rates rates.csv --credit credit.csv --quotes AUDUSD=audusd.csv --quotes NZDUSD=nzdusd.csv --quotes USDJPY=usdjpy.csv --quotes USDCHF=usdchf.csv --quotes USDCAD=usdcad.csv --quotes USDSGD=usdsgd.csv --quotes USDNOK=usdnok.csv --quotes USDMXN=usdmxn.csv --quotes USDZAR=usdzar.csv --quotes EURUSD=eurusd.csv > five-year.json
```

## Audit and evidence commands

The five-year run uses the frozen study commit `c58275829ceb3016e2bbf8de2d3af47cfaba4197`. In PowerShell 7 with Python 3.11 or later and IANA time-zone data, use the following from the repository root. Point `$data` to the normalized pair CSVs and the exact `base.json`, `rates.csv` and `credit.csv` supplied by the data manifest. Preserve source order on timestamp ties.

```powershell
$pairs = 'AUDUSD','NZDUSD','USDJPY','USDCHF','USDCAD','USDSGD','USDNOK','USDMXN','USDZAR','EURUSD'
$priceArgs = foreach ($pair in $pairs) { '--quotes'; "$pair=$data/$pair.csv" }
python five_year_study.py --settings "$data/base.json" --rates "$data/rates.csv" --credit "$data/credit.csv" @priceArgs |
    Set-Content -Encoding utf8NoBOM "$data/results.json"
python five_year_causality.py "$data" | Set-Content -Encoding utf8NoBOM "$data/causality.json"
python five_year_evidence.py "$data" five-year-evidence.zip
python -m unittest discover -s tests
```

The evidence script checks that all ledger entries belong to the reproduced decision schedule and independently recalculates quote-side prices, modeled financing, USD P&L and closed-trade equity. It also measures sensitivity to removal of the three best UTC exit sessions. The archive includes the full ledgers, decision schedule, frozen settings, macro snapshots, preparation helpers and hashes for the normalized inputs. See the [MT5 validation gate](MT5_VALIDATION_GATE.md) for the remaining account and execution checks.

## Frozen batch results

**NO-GO.** The October 2021 through September 2026 run screened ten pairs on 813 scheduled dates. The feature pass processed 13,736,255 quote rows and the execution pass processed 414,952 rows across seven selected markets. The frozen model produced sixteen full ledgers. No profile touched Phase 1, so none started Phase 2. All recorded positions closed intraday under modeled costs.

| Strategy at the approved $1,000 cap | Trades under stress | Baseline net | Stress peak equity | Stress final equity | Stress closed-trade drawdown | Stress net excluding three best exit sessions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Quote-update imbalance | 1 | +$0.48 | $5,000.40 | $5,000.40 | $0.00 | $0.00 |
| Policy-rate divergence | 51 | -$10.03 | $5,002.56 | $4,985.34 | $17.78 | -$22.53 |
| Corporate credit spread | 30 | -$15.34 | $5,000.00 | $4,981.74 | $18.26 | -$20.65 |
| Combined with fixed priority | 82 | -$24.88 | $5,002.96 | $4,967.48 | $36.04 | -$40.39 |

The standalone quote rule produced just one fill, a short USD/ZAR on 2021-11-12. Removing that session leaves zero net profit. An independent read of the original monthly archives, filtering the ten pairs strictly before 15:10 UTC, reproduced that selection and confirmed the original entry and exit quotes. Adding the two macro rules on the same source data and shared account made realized performance and drawdown worse. The combined account lost money in both chronological slices. The separate $4,000 research portfolio lost $106.12 at modeled baseline costs and $140.70 under stress. None of these results establish an edge at the approved size.

These peaks and drawdowns use closed trades. The published test history has been used in research, and none of these slices qualifies as an untouched holdout. The macro study used retrieved vintages with assumed publication lags. The open local MT5 session was MetaQuotes-Demo, leaving FundedNext-specific contract and execution parity unverified.

The quote-prefix audit reproduced the entry and close decisions, selected pairs and stops across all 813 scheduled dates, including dates with no orders. It reproduced 1 quote-imbalance decision, 51 policy-divergence decisions and 30 credit-spread decisions using the frozen external vintages. The audit independently recalculated 656 trade records across all 16 ledgers and matched each filled entry to that decision schedule. This verifies the quote cutoff, selected orders and arithmetic. Independent event-by-event execution parity and historical macro publication-time eligibility remain open.

The full ledger JSON has SHA-256 `53dcaad5e9312ed5884dbb172b7798bc5ddfed9841082d59239a5d3d673130bd`. The packaged evidence has SHA-256 `7ac458b97fe95906ae7c8b805b946ee0ba5cbb7aef2c52169be9b9c819fc6f5c`.
