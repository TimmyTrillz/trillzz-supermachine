# GBP/USD lead test for EUR/USD at 15:00 London

**Verdict: stop at preflight.** Synchronized quotes and yearly event frequency passed. Same-clock controls failed the frozen 60% coverage floor in both cost scenarios. No signed EUR/USD forward returns were opened by this study. November 2026 onward remains sealed.

GBP/USD's signed 14:45–15:00 London midpoint move set direction when its absolute change reached five pips. Controls had smaller GBP/USD moves. The registered test matched on signed EUR/USD movement within 1.5 pips, within calendar quarter, and within the same below-two-pip group at the same time. The formation collection queried both symbols only before 15:00. The preflight used news and entry statuses from the archived EUR/USD feasibility audit. [Frozen protocol](PROTOCOL.md)

| Year | Synchronized dates / scheduled | Stressed eligible events |
|---|---:|---:|
| 2023 | 248/250 (99.2%) | 127 |
| 2024 | 247/252 (98.0%) | 82 |
| 2025 | 249/250 (99.6%) | 73 |
| 2026 through October | 208/209 (99.5%) | 64 |
| All | 952/961 (99.1%) | 346 |

Median inter-symbol endpoint skew was 270 ms at 14:45 and 304 ms at 15:00, with maxima of 7.92 s and 6.58 s. Overall and each year passed the 90% and 85% thresholds respectively.

| Cost scenario | Events | Entry-eligible controls | Frozen pairs | Rate | Maximum possible under same constraints |
|---|---:|---:|---:|---:|---:|
| Baseline | 369 | 379 | 183 | 49.6% | 191 (51.8%) |
| Stress | 346 | 358 | 164 | 47.4% | 171 (49.4%) |

The maximum is a diagnostic from a bipartite match on the frozen admissible pairs, without using prices after the decision. Of the 346 stressed events, 148 had zero admissible controls, even allowing reuse. Median absolute EUR/USD formation movement was 6.50 pips for events and 2.78 pips for controls. The five-pip GBP/USD rule selected much larger contemporaneous EUR/USD moves. The small EUR/USD group matched 38 of 39 stressed events, which leaves that subgroup short of the required 50 dates even pooled over all years. A different pairing order could not clear the full study's floor.

This leaves the proposed incremental effect unmeasured. No expectancy, pass rate or payout estimate follows from the stop. The original $12.50 planned risk and Stellar Lite gates remain in place. No orders or deployment.

## Reproduce

```powershell
$env:PYTHONPATH = (Resolve-Path .mt5/python-bindings).Path
python gbp-lead-study/run.py coverage
python gbp-lead-study/run.py preflight
```

The outcome command rejects the failed preflight before loading the forward price fields. The diagnostic changes no pairs.

[Coverage](artifacts/coverage.json) · [Formation log](artifacts/formation.jsonl) · [Preflight](artifacts/preflight.json) · [Frozen pairs](artifacts/pairs.jsonl) · [Matching diagnostic](artifacts/match-diagnostic.json) · [Project audit](../EURUSD-PROJECT-AUDIT.md)
