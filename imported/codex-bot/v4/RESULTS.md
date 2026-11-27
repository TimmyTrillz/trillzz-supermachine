# V4 overlap compression–expansion results

**Verdict: reject.** The candidate lost money before modeled commission, worsened under execution stress, and failed the original edge screen. The November 2026 onward validation interval remains sealed.

## Comparable development window

January 2025 through October 2026. All scenarios used the $12.50 planned risk budget. Price P&L includes the recorded bid/ask spread and precedes modeled commission and any stress surcharge.

| Run | Trades | Price P&L | Net P&L | Net/trade | Profit factor | Intraday equity drawdown |
|---|---:|---:|---:|---:|---:|---:|
| V4 baseline | 80 | -$233.81 | -$341.19 | -$4.26 | 0.36 | $351.45 |
| V4 execution stress | 72 | -$225.14 | -$382.67 | -$5.31 | 0.24 | $384.52 |
| V4 stress with missed fills and adverse exit | 66 | -$178.42 | -$325.61 | -$4.93 | 0.27 | $338.81 |

The interruption stress removed six fills and added a further three-pip adverse exit cost to one. The variation changed the trade sample. The baseline endured 11 consecutive losses and its five largest winners contributed 50.5% of gross wins.

The median baseline favorable excursion was **3.80 pips**, versus **8.35 pips adverse**. Maxima were 36.90 pips favorable and 18.50 pips adverse. Excursions mark the position on the exit-side quote from after the entry tick through the actual replay exit. Stress median excursions were 3.55 favorable and 8.35 adverse. The premise assumed the afternoon expansion would generate enough follow-through to pay for execution and reach a minimum 12-pip target. The observed excursions and hit rate show why the trade failed.

### Net P&L by year, side and exit

| Slice | Trades | Net P&L |
|---|---:|---:|
| 2023 | 24 | -$26.14 |
| 2024 | 40 | -$81.56 |
| 2025 | 37 | -$84.17 |
| 2026 through October | 43 | -$257.02 |
| Long, comparable window | 40 | -$199.44 |
| Short, comparable window | 40 | -$141.75 |
| Stop, comparable window | 38 | -$435.67 |
| Target, comparable window | 6 | +$112.58 |
| Time exit, comparable window | 33 | -$6.70 |
| News exit, comparable window | 3 | -$11.40 |

The full 2023–2026 baseline produced **144 trades**, **-$257.93 price P&L**, **-$448.89 net**, **-$3.12 per trade**, a **0.48 profit factor**, and **$520.43** maximum intraday equity drawdown. That was **37.59 fills per year**, implying **2.66 years** for 100 fresh fills at the historical pace. The prespecified planning estimate was 50 fills per year and two years. The comparable window ran at 43.68 fills per year.

## Evidence and limits

The tester-only EA compiled with zero errors and warnings. The executable Strategy Tester launch returned without an audit while MT5 was already open. The published results use the read-only replay of **34,011,358 MetaQuotes-Demo bid/ask ticks across 994 sessions**. An independent native MT5 history check sampled the first and last fill per year and direction. All **16** matched the five closed M15 bars, the frozen signal, first eligible quote, entry price, stop, size, exit quote at the recorded second and price P&L. The standalone EA run remains unverified. [MT5 Strategy Tester](https://www.metatrader5.com/en/terminal/help/algotrading/testing) · [MT5 historical tick API](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py)

The replay uses the same retrospective high-impact news proxy and $14-per-lot round-trip assumption as the prior experiments. The native broker fill path is not directly tested. The stress model narrows entry eligibility and models added execution costs using the original quote path. [TradingView calendar](https://www.tradingview.com/economic-calendar/) · [FundedNext instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

Both baseline and stress expectancy were negative and baseline profit factor fell below 1.20. The original gates kept this candidate out of sequential Phase 1/2 and funded simulations. No further candidate or parameter variation was tested.

[Frozen protocol](PROTOCOL.md) · [Reproduction steps](README.md) · [Next prompt](NEXT-PROMPT.md)
