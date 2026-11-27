# EUR/USD London closing fix reversal

**Verdict: reject for EA design.** Fading the move into the 16:00 London WMR closing fix lost before commission and after costs across development. The study cleared both preflight gates. November 2026 onward stayed sealed.

The frozen rule faded a midpoint move of at least three pips from 15:47:30 to 16:02:30 London. The comparison used the same rule from 14:07:30 to 14:22:30 London. Both used the first spread-qualified bid/ask to enter and a 30-minute exit from the actual entry. The study used the existing MetaQuotes-Demo tick history on 961 NYSE-session dates. [Frozen protocol](PROTOCOL.md) · [Benchmark methodology](https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/wmr-fx-methodology.pdf)

## Frequency and matching

| Measure | Baseline | Stress |
|---|---:|---:|
| Preflight events | 587 | 537 |
| Preflight controls | 448 | 409 |
| Preflight matches | 389 (66.3%) | 351 (65.4%) |
| Events with a 30-minute outcome | 568 | 519 |
| Intact pairs | 370 (65.1%) | 332 (64.0%) |
| Outcome pace per year | 148.3 | 135.5 |
| Time for 100 observations at that pace | 8.1 months | 8.9 months |

Stressed preflight counts were 151 in 2023, 141 in 2024, 119 in 2025 and 126 through October 2026. The software verified the preflight hashes and the frequency and matching gates before requesting holding-window ticks. After that read, missing exits removed 19 baseline and 18 stress events. Frozen matches were never reassigned. Modeled quote opportunities estimate research frequency. Actual demo fills would depend on broker execution and history availability.

## 30-minute outcomes

Figures are pips in the forecast direction. Gross executable includes the recorded bid/ask spread. Net subtracts the modeled $14-per-lot round-trip charge and any stress surcharge. Favorable and adverse excursions are medians on the executable liquidation quote.

| Sample | N | Signed midpoint | Gross executable | Net | Favorable / adverse |
|---|---:|---:|---:|---:|---:|
| Baseline, all events | 568 | −0.23 | −0.54 | **−1.94** | 5.10 / 5.90 |
| Baseline, matched events | 370 | −0.07 | −0.42 | −1.82 | 5.25 / 6.30 |
| Baseline, matched controls | 370 | +0.44 | +0.10 | −1.30 | 6.10 / 6.50 |
| Stress, all events | 519 | −0.16 | −0.38 | **−2.88** | 5.20 / 5.60 |
| Stress, matched events | 332 | −0.09 | −0.32 | −2.83 | 5.30 / 5.95 |
| Stress, matched controls | 332 | +0.91 | +0.70 | −1.81 | 6.25 / 6.20 |

The paired net increment was **−0.52 pips baseline** and **−1.02 pips stress**. The 95% calendar-quarter bootstrap intervals were [−1.82, +0.67] and [−2.55, +0.34] respectively. All-event net intervals were [−2.81, −1.14] baseline and [−3.75, −2.11] stress. All four intervals used 16 quarters. The paired comparison leaves uncertainty around the incremental effect. The entire stressed event interval was below zero.

| Year | Baseline events | Baseline net | Stressed events | Stressed net | Stressed paired increment |
|---|---:|---:|---:|---:|---:|
| 2023 | 142 | −1.79 | 142 | −2.82 | −0.74 |
| 2024 | 136 | −1.45 | 136 | −2.59 | −0.77 |
| 2025 | 165 | −3.27 | 116 | −4.29 | −3.23 |
| 2026 through October | 125 | −0.88 | 125 | −1.96 | +0.25 |

Under stress, 260 longs averaged −2.98 pips and 259 shorts averaged −2.78. Removing the five largest stressed event returns lowered mean net to −3.21 pips. The 2026 baseline gross mean was +0.52 pip, below the 1.4-pip round-trip commission.

## Interpretation

There were no overlapping holding windows within either cost scenario. The baseline and stress cohorts shared 518 event dates. There were eight same-day intact baseline pairs and seven stress pairs, all within quarter clusters. Matched stressed formation magnitudes differed by 0.74 pip on average. The control slot differs in clock-time liquidity and in news exposure. The calendar proxy excluded 215 potential control dates and zero potential event dates. The paired comparison cannot isolate the benchmark from those clock-time differences.

Frequency, intact matching and quarter count passed. Positive expectancy, incremental return, stressed confidence and consistency by year failed. The research sent no orders. The advance gate kept EA design and Phase 1, Phase 2 and funded replays closed. Any later EA remains subject to the original $12.50 planned risk and Stellar Lite gates.

## Reproduce

From the project root, use the existing MetaTrader Python bindings, broker-history cache and installed terminal.

```powershell
$env:PYTHONPATH = (Resolve-Path .mt5/python-bindings).Path
python london-fix-study/run.py preflight
python london-fix-study/run.py outcomes
python london-fix-study/run.py summarize
```

[Input hashes](frozen-inputs.sha256) · [Preflight manifest](artifacts/preflight-manifest.json) · [Eligibility log](artifacts/preflight.csv) · [Outcome log](artifacts/outcomes.csv) · [Paired outcomes](artifacts/paired-outcomes.csv) · [Summary JSON](artifacts/summary.json) · [Next prompt](NEXT-PROMPT.md)
