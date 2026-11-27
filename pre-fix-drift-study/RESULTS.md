# EUR/USD 15:00 London pre-fix short

**Verdict: reject for EA design.** A fixed 15:00 short lost on average before commission in both cost scenarios and after costs in every calendar year. The sample and pairing gates passed.

The rule shorts at the first spread-qualified 15:00 London quote and exits 30 minutes after entry, with the frozen exit tolerance and continuity rule. The same-date 12:00 short serves as a descriptive comparison. Both scores reuse the verified MetaQuotes-Demo bid/ask endpoints from the 961-date feasibility audit. The feasibility audit had already examined unsigned movement to select the clock. This signed test uses the same development population. [Frozen protocol](PROTOCOL.md)

## Preflight and returns

Stressed entries counted from statuses before signed scoring were **200, 198, 152 and 162** by year, against the 50-per-year floor. The baseline recorded 756 eligible entries and stress recorded 712. Exit and continuity requirements left 745 baseline and 702 stressed scored events. Within same-day pairs, one date supplies both legs. Pairing retained **699/745 (93.8%)** baseline and **630/702 (89.7%)** stressed events.

Returns are pips per observation. Gross includes the recorded spread. Net deducts commission and the applicable stress surcharge.

| Sample | N | Signed midpoint | Gross | Net | Positive net share |
|---|---:|---:|---:|---:|---:|
| Baseline, all 15:00 shorts | 745 | −0.10 | −0.39 | **−1.79** | 42.7% |
| Baseline, paired 15:00 | 699 | −0.05 | −0.34 | −1.74 | 42.8% |
| Baseline, paired 12:00 | 699 | +0.27 | −0.01 | −1.41 | 42.8% |
| Stress, all 15:00 shorts | 702 | −0.09 | −0.32 | **−2.84** | 37.3% |
| Stress, paired 15:00 | 630 | +0.23 | +0.05 | −2.46 | 37.8% |
| Stress, paired 12:00 | 630 | +0.12 | −0.05 | −2.53 | 34.6% |

The paired 15:00-minus-12:00 **gross** increment averaged **−0.33 pips baseline** and **+0.10 pips stress**. The **net** increments were **−0.33** (95% interval −1.59 to +0.81) and **+0.08 pips** (−0.97 to +1.07), respectively. The all-event net intervals were **−2.67 to −0.93** baseline and **−3.79 to −1.99** under stress. Each interval uses 2,000 resamples of 16 calendar quarters. The paired point estimates change sign across cost scenarios, which also change entry times and which dates qualify.

| Year | Baseline net | Stressed entries → scored | Stressed net | Stressed paired net increment |
|---|---:|---:|---:|---:|
| 2023 | −1.67 | 200 → 198 | −2.75 | −0.29 |
| 2024 | −1.01 | 198 → 191 | −2.13 | +0.29 |
| 2025 | −3.23 | 152 → 151 | −4.52 | −1.14 |
| 2026 through October | −1.14 | 162 → 162 | −2.21 | +1.16 |

## Decision

The study passed the stressed annual-count, same-day coverage and paired-quarter gates. It failed all-event net, paired net across both scenarios, stressed confidence bounds and annual profitability. There was almost no average midpoint movement in the predicted direction despite the large unsigned movements in the feasibility audit. The noon control also lost after costs. Its different clock and news exposure limit causal interpretation about benchmark flows.

No orders, replacement quote queries, exit changes, EA design or phase replay. November 2026 onward remains sealed. The $12.50 planned risk and original Stellar Lite gates still apply to later EA work.

## Reproduce

```powershell
python pre-fix-drift-study/run.py preflight
python pre-fix-drift-study/run.py outcomes
```

[Input hashes](frozen-inputs.sha256) · [Preflight](artifacts/preflight.json) · [Outcomes](artifacts/outcomes.jsonl) · [Paired outcomes](artifacts/paired-outcomes.jsonl) · [Summary JSON](artifacts/summary.json) · [Next prompt](NEXT-PROMPT.md)
