# Central register

Last updated 2026-12-12 13:44 UTC. Source: owner directive TB-EXEC-003 (`DIRECTIVES/TB-EXEC-003.md`), based on ChatGPT's independent review against commit `8f8bab8` (`REVIEW/TB04-V3/`). The orchestrator updates this file as searches report; every change gets a dated line in the change log below.

**Scope (owner rule 13:41 UTC): forex only.** No stocks, indices, gold or crypto. Entries 3, 4 and 7 concern stock-based strategies and are kept as record only; they cannot become deployment candidates.

## Current entries

| # | Item | Status | Source |
|---|---|---|---|
| 1 | Simulator V3: original five defects (TB04 probes) | **Corrected** | REVIEW/TB04-V3/HANDOFF.md |
| 2 | Simulator V3-01 (duplicate profitable-day counting) and V3-02 (adverse-excursion timing) | **Outstanding** (Search A to deliver V4) | TB-EXEC-003 |
| 3 | US13 breakout, strict inactivity, 3-year | **24/300** starts passed | REVIEW/TB04-V3 |
| 4 | US13 breakout, inactivity disabled, 3-year | **154/300** starts passed | REVIEW/TB04-V3 |
| 5 | Best strict result, 3-year | **113/300** | TB-EXEC-003 |
| 6 | Best strict result, 1-year | **19/300** | REVIEW/TB04-V3 |
| 7 | D1 combined portfolio | **Rejected** | thread-d/D1_D2_RESULT_20261212.md |
| 8 | Actual probability of receiving a reward within 14 days | **Unknown** | TB-EXEC-003 |
| 9 | Independently approved deployment candidates | **Zero** | TB-EXEC-003 |

All figures are research results on seen 2022-24 data; none is a deployment approval. Research only: no purchases, account changes, credentials, live orders or deployment.

## Change log
- 2026-12-12 13:24 UTC: register created with the nine TB-EXEC-003 entries.
- 2026-12-12 13:44 UTC: owner rule "forex only" added as scope; US13 breakout (rows 3-4) and D1 (row 7) marked out of scope for deployment. Roles: A = simulator, FX costs, scoring; B = FX intraday; C = multi-day FX; D = FX portfolio and bot engineering.
