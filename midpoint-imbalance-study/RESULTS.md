# EUR/USD midpoint-update imbalance

**Verdict: reject for EA design.** The quote-update imbalance passed frequency and matching. Its 30-minute returns averaged −2.71 pips after stressed costs, and the matched comparison gave no evidence of an incremental directional advantage.

The rule counted nonflat midpoint changes from 08:45 to 09:00 London. It followed the dominant direction when the absolute count imbalance exceeded the cutoff from the previous 40 formation-qualified dates. The frozen design matched these events to 09:00 controls on the signed 08:30–09:00 midpoint move, with exact membership of the under-two-pip group. The archived [200-strategy catalog](../distinct200/CATALOG.txt) includes related quote-imbalance strategies, notably “Price pressure lags quote direction.” Those rules combined imbalance with other entry conditions. This study holds clock time and signed displacement approximately fixed to measure the incremental contribution of imbalance.

[Exact rules and costs](PROTOCOL.md)

## Frequency and matched coverage

| Measure | Baseline | Stress |
|---|---:|---:|
| Eligible before forward quote access | 261 | 240 |
| Frozen preflight pairs | 220 (84.3%) | 199 (82.9%) |
| Events with a 30-minute outcome | 261 | 239 |
| Intact pairs | 219 (83.9%) | 198 (82.8%) |
| Outcome-eligible dates per year | 68.1 | 62.4 |
| Years for 100 observations at that pace | 1.47 | 1.60 |

Preflight stressed counts were 62, 77, 51 and 50 for 2023, 2024, 2025 and January–October 2026 respectively. Both the 50-per-year and 60% matching floors cleared before forward ticks were requested. One stressed event and a control date used in both scenarios were missing usable exits. The archive retained those breaks without rematching. The study examined 961 scheduled dates, with 40 warm-up observations, 150 news exclusions and 22 missing formation windows.

## 30-minute returns

Figures are pips in the forecast direction. Gross is the recorded bid/ask round trip. Net subtracts the modeled commission and, in the stressed case, the execution surcharge. Excursions are executable medians measured through the exit.

| Sample | N | Signed midpoint | Gross | Net | Favorable / adverse |
|---|---:|---:|---:|---:|---:|
| Baseline, all events | 261 | +0.20 | −0.11 | **−1.51** | 4.00 / 4.30 |
| Baseline, matched events | 219 | −0.38 | −0.70 | −2.10 | 3.80 / 4.30 |
| Baseline, matched controls | 219 | +0.55 | +0.25 | −1.15 | 3.90 / 4.80 |
| Stress, all events | 239 | +0.02 | −0.20 | **−2.71** | 3.90 / 4.20 |
| Stress, matched events | 198 | −0.44 | −0.67 | −3.19 | 3.75 / 4.20 |
| Stress, matched controls | 198 | +0.65 | +0.45 | −2.05 | 3.90 / 4.60 |

The paired gross increment was −0.95 pips baseline and −1.12 pips stress. The paired **net** increment was **−0.95 pips baseline** (95% interval −2.34 to +0.53) and **−1.14 pips stress** (−2.42 to +0.21). The stressed all-event net interval was −3.73 to −1.62, and the baseline interval was −2.54 to −0.44. Intervals resample 16 calendar quarters.

| Year | Baseline events | Baseline net | Stressed events | Stressed net | Stressed paired increment |
|---|---:|---:|---:|---:|---:|
| 2023 | 62 | −1.28 | 62 | −2.35 | −2.94 |
| 2024 | 77 | −1.55 | 77 | −2.69 | −0.76 |
| 2025 | 72 | −1.50 | 50 | −3.05 | −0.29 |
| 2026 through October | 50 | −1.75 | 50 | −2.84 | −0.60 |

Stressed longs averaged −2.64 pips (110) and shorts −2.76 (129). For moves smaller than two pips, 47 stressed events averaged −3.96 pips net, and their 45 intact pairs averaged −2.29 pips incremental net. That subgroup is descriptive.

## Interpretation

Within each scenario there were zero overlapping holding windows. Baseline and stress shared 239 event dates. In stressed matched pairs the mean absolute signed-displacement gap was 0.40 pip, and the mean signed event-minus-control move difference was +0.06 pip. One broker feed and retrospective matching characterize the development comparison. The count score describes quote updates and does not identify traded volume. The study sends no orders. The $12.50 planned risk and original Stellar Lite gates remain in force for future EA work. November 2026 onward stayed sealed.

## Reproduce

```powershell
$env:PYTHONPATH = (Resolve-Path .mt5/python-bindings).Path
python midpoint-imbalance-study/run.py preflight
python midpoint-imbalance-study/run.py outcomes
python midpoint-imbalance-study/run.py summarize
```

[Input hashes](frozen-inputs.sha256) · [Preflight manifest](artifacts/preflight-manifest.json) · [Eligibility](artifacts/preflight.csv) · [Frozen pairs](artifacts/frozen-matches.csv) · [Outcomes](artifacts/outcomes.csv) · [Paired outcomes](artifacts/paired-outcomes.csv) · [Summary](artifacts/summary.json) · [Next prompt](NEXT-PROMPT.md)
