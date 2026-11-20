# SP500_AUD_NEXT_ASIA_V1 — frozen strategy, independent real-data verdict (2026-11-20)

**Decision: REJECT.** Research-only; no MT4 EA deployed, approved-limit change or funded account activity.

## Traceability
- Frozen before evaluating AUDUSD returns: `1616e1549bdfc1998de224c4c931303744a087a3`.
- New complete code on this branch: `research/sp500_aud_next_asia_v1.py`, **source Git blob `e038266a83f7c73187a4d83748991cf1e14f0951`**. It is byte-for-byte identical to the independently executed file in the owner-side archive.
- Eight synthetic regression tests: `research/test_sp500_aud_next_asia_v1.py`, **Git blob `42b33cbb4d8d115993fc571911165f82e87d9e52`**, likewise identical to executed tests. **8/8 executed and passed**.
- User original EV 2017–20 AUDUSD H1 Bid/Ask private archive SHA256 `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`.
- SPY daily adjusted close **public derived market-data** from repository `manisahni/marketdata`, commit `4621dfc553a5fa52a2e7d6093072f292f0ec47fa`, original `daily_adjclose.csv` Git blob `0caa31eb4e35edf6e8cb94a71624ec94582381a9`. Source original market-data snapshot is retrospective and may reflect dividends/revisions; market timestamps assumed at 16:00 America/New_York, always preceding 00:00 UTC next-day entry. CSV identity can be supplied through `--spy-csv` for full verification. The emitted compact direction index contains *no raw SPY price quotes*.
- All **796** originally selected directional signals have an observed 00 UTC opening quote and complete 00–12 H1 market coverage; annual counts **199/196/199/202**.

## Actual modeled results, NOT real broker returns

| Replay path | Simulated closes | Net $ | Expectancy $ | PF | First halt |
|---|---:|---:|---:|---:|---|
| Governed 2017–20 ordinary/adverse | 107 | **−41.69** | −0.389626 | 0.69905 | 2017-07-18 reserve overrun |
| Governed 2017–20 stressed/adverse | 30 | **+1.10** | +0.036667 | 1.03348 | **2017-03-01 reserve overrun, FAIL** |
| Governed 2017–20 ordinary/threshold | 312 | **−143.82** | −0.460962 | 0.65398 | No halt, insufficient equity cushion |
| Separate 2019–20 starting $5000 ordinary/adverse | 19 | **−18.06** | −0.950526 | 0.45389 | 2019-02-06 reserve overrun |
| Separate 2019–20 stressed/adverse | 19 | **−23.59** | −1.241579 | 0.35827 | 2019-02-06 reserve overrun |
| Separate 2019–20 ordinary/threshold | 338 | **−146.69** | −0.433994 | 0.67118 | Not qualified |

**NO strategy qualified**: stress +$1.10 before a prohibited model overrun is not profitable edge. Neither development split meets cost/survivability requirements; no path hit $5400.

**Full-source-clock descriptive diagnostic, NO risk halts and NO stop:** 796 signal windows gross mid-to-mid **+$67.22 TOTAL across 4 years**, after observed bid/ask sides + 1 adverse pip each side + $0.10 commission **−$246.52**, mean **−$0.309698/entry**. Same-clock reverse after-cost −$380.96; constant long −$296.84; constant short −$330.64. The observed gross cross-asset lag is far too small to pay friction under this frozen schedule. Diagnostic is NOT an achievable portfolio return.

## Working engineering deliverable

Full owner-side ZIP `TRILLZZ_SPY_AUD_RISK_TRANSMISSION_DEVELOPMENT_20261120.zip` SHA256 `558f23726b519cbf525c4698578783614ee1a8fa5fd0765ed77e301236c3cdb0` contains the **exact same** replay and eight tests, complete JSON evidence of scenarios and annual cases, full gzip trade ledgers, source manifest and a longer report. Private raw source H1 bars are **excluded**.

In a checked-out repository, run:

```bash
python -m unittest research/test_sp500_aud_next_asia_v1.py -v
python -m research.sp500_aud_next_asia_v1 /path/to/evtradelabs-data-2026-11-20.zip --output /tmp/sp500_eval
```

Preserve the strict internal $1000 aggregate gross, $12.50 planned stop-risk / 0.25% current equity, $50 daily, $4850 equity floor, 20pip adverse buffer; one assumed 0.01 lot. Verify actual broker symbol, lot/commission/swaps and execution before further EA work. H1 opposite-extrema assumption does not establish intrahour executable fills.

Classification: *related to prior VIX/global-risk mechanism, distinct new source/reaction specification; 2017–20 underlying FX years already inspected, NOT fresh holdout or statistical replication*. 2014–16 and 2021+ sealed periods never opened. Frozen result should be added to registry; do not silently tune or rename it.

**Next Codex job:** Audit the exact source and test code, reconcile results independently, register failure, then implement another **causally defensible, economically distinct** strategy only after preregistration and sufficient prior expected dollar capacity. The bot remains unvalidated; no merges or live code authorization.
