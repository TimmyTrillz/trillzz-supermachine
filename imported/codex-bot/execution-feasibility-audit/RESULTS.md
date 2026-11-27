# EUR/USD 30-minute execution feasibility

**15:00 London was the only window to clear the frozen screen.** The stressed sample had 702 usable dates and 376 moved by at least twice their own round-trip break-even cost. The audit measured unsigned endpoint movement. It assigned no trading direction or hypothetical strategy return.

## Pooled development results

Cost and absolute midpoint movement are pips. Brackets show the 25th and 75th percentiles. The last two columns compare each date's absolute move with its own cost. The cost uses both endpoint half-spreads, 1.4 pips of commission, and under stress an additional 0.5 pip each side and half the entry spread.

| London entry | Costs | Usable / 961 | Break-even, median [IQR] | Absolute move, median [IQR] | Median move / cost | At least 1× | At least 2× |
|---|---|---:|---:|---:|---:|---:|---:|
| 09:00 | Baseline | 843 | 1.55 [1.42, 1.80] | 4.55 [2.25, 8.05] | 2.72× | 82.4% | 63.3% |
| 09:00 | Stress | 780 | 2.60 [2.40, 2.90] | 4.43 [2.19, 7.83] | 1.63× | 69.2% | 41.9% |
| 12:00 | Baseline | 907 | 1.50 [1.40, 1.80] | 3.90 [1.88, 6.70] | 2.33× | 78.9% | 56.4% |
| 12:00 | Stress | 825 | 2.55 [2.40, 2.85] | 3.85 [1.85, 6.70] | 1.45× | 65.2% | 36.6% |
| 15:00 | Baseline | 745 | 1.55 [1.45, 1.80] | 5.80 [2.70, 10.60] | 3.57× | 85.6% | 70.7% |
| 15:00 | Stress | 702 | 2.60 [2.40, 3.00] | 5.80 [2.66, 10.55] | 2.15× | 74.9% | **53.6%** |

## By year and window

Each row shows baseline and stress usable dates out of scheduled dates. The movement and cost columns refer to stressed entries. The machine-readable summary includes both cost scenarios' annual distributions, spread distributions, and exclusion counts.

| London entry | Year | Baseline usable | Stress usable | Stress cost, median pips | Stress absolute move, median pips | Stress at least 2× |
|---|---|---:|---:|---:|---:|---:|
| 09:00 | 2023 | 216/250 | 216/250 | 2.40 | 4.62 | 45.8% |
| 09:00 | 2024 | 224/252 | 224/252 | 2.73 | 4.35 | 39.7% |
| 09:00 | 2025 | 220/250 | 157/250 | 2.65 | 4.60 | 42.0% |
| 09:00 | 2026 through October | 183/209 | 183/209 | 2.60 | 4.00 | 39.9% |
| 12:00 | 2023 | 242/250 | 242/250 | 2.40 | 4.05 | 43.4% |
| 12:00 | 2024 | 235/252 | 235/252 | 2.70 | 3.40 | 26.8% |
| 12:00 | 2025 | 232/250 | 150/250 | 2.55 | 4.07 | 38.7% |
| 12:00 | 2026 through October | 198/209 | 198/209 | 2.70 | 3.95 | 38.4% |
| 15:00 | 2023 | 198/250 | 198/250 | 2.40 | 6.70 | 61.1% |
| 15:00 | 2024 | 191/252 | 191/252 | 2.75 | 5.20 | 49.2% |
| 15:00 | 2025 | 194/250 | 151/250 | 2.65 | 6.35 | 55.6% |
| 15:00 | 2026 through October | 162/209 | 162/209 | 2.60 | 4.90 | 47.5% |

The registered gate required at least 50 stressed usable dates in each year, 50% at 2× cost pooled and 40% at 2× in each year. Both earlier windows failed both movement floors. The 15:00 window passed the yearly movement floor with a minimum of 47.5% and the frequency floor with a minimum of 151 usable dates. The news screen removed 106, 31 and 202 dates at 09:00, 12:00 and 15:00 respectively. At 15:00, another 46 stressed entries were blocked by spread, one lacked an entry quote, four lacked an exit quote and six exceeded the quote-gap limit.

## Research decision

Use 15:00 London as the sole clock for the next directional hypothesis. The change worth testing is a direction tied to institutional USD demand before the London benchmark, using the same 30-minute horizon and cost model. Earlier interdealer research documents USD appreciation ahead of major fixes over longer periods. Its observation does not establish a tradeable 15:00–15:30 EUR/USD drift on this broker. One fixed short is a direct test of that proposition. An exit sweep or a higher take-profit has no role in this audit. [Bank of Canada working paper](https://www.bankofcanada.ca/2021/10/staff-working-paper-2021-48/)

The audit uses only development dates. The next hypothesis would reuse the same development population and still need untouched validation. No directional test, phase replay or EA was run. November 2026 onward stays sealed. The $12.50 planned risk and original Stellar Lite gates apply to any subsequent EA.

## Reproduce

```powershell
$env:PYTHONPATH = (Resolve-Path .mt5/python-bindings).Path
python execution-feasibility-audit/run.py
```

[Frozen rules](PROTOCOL.md) · [Input hashes](frozen-inputs.sha256) · [Window log](artifacts/windows.jsonl) · [Summary](artifacts/summary.json) · [Next prompt](NEXT-PROMPT.md)
