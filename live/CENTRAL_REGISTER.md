# Central register

Last updated 2026-12-12 15:52 UTC. Source: owner directive TB-EXEC-003 (`DIRECTIVES/TB-EXEC-003.md`), based on ChatGPT's independent review against commit `8f8bab8` (`REVIEW/TB04-V3/`). The orchestrator updates this file as searches report; every change gets a dated line in the change log below.

**Scope (owner rule 13:41 UTC): forex only.** No stocks, indices, gold or crypto. Entries 3, 4 and 7 concern stock-based strategies and are kept as record only; they cannot become deployment candidates.

## Current entries

| # | Item | Status | Source |
|---|---|---|---|
| 1 | Simulator V3: original five defects (TB04 probes) | **Corrected** | REVIEW/TB04-V3/HANDOFF.md |
| 1a | Simulator V4 | **Independently executed by ChatGPT: 31 automated tests passed** | DIRECTIVES/TB-EXEC-004.md |
| 2 | Simulator V3-01 (duplicate profitable-day counting) and V3-02 (adverse-excursion timing) | **Corrected in V4; independently confirmed by ChatGPT in regression cases** | strategy-research/shared/SIM_AUDIT_V4_20261212.md; DIRECTIVES/TB-EXEC-004.md |
| 3 | US13 breakout, strict inactivity, 3-year | **24/300** starts passed | REVIEW/TB04-V3 |
| 4 | US13 breakout, inactivity disabled, 3-year | **154/300** starts passed | REVIEW/TB04-V3 |
| 5 | Best strict result, 3-year | **113/300** | TB-EXEC-003 |
| 6 | Best strict result, 1-year | **19/300** (ChatGPT, V3); Search A reports 20/300 on V4 | REVIEW/TB04-V3; strategy-research/shared/NEARMISS_CHALLENGE_SCORES_V4.csv |
| 7 | D1 combined portfolio | **Rejected** | thread-d/D1_D2_RESULT_20261212.md |
| 8 | Actual probability of receiving a reward within 14 days | **Unknown** | TB-EXEC-003 |
| 9 | Independently approved deployment candidates | **Zero** | TB-EXEC-003 |
| 10 | Deployment-qualified forex strategies | **Zero** | DIRECTIVES/TB-EXEC-004.md |
| 11 | USDJPY F8 opening-range lead (batch 19) | **Closed**: six failures against frozen qualification criteria (independent check) | DIRECTIVES/TB-EXEC-004.md |
| 12 | Untouched holdouts (incl. 2025-26) | **Preserved, sealed** | DIRECTIVES/TB-EXEC-004.md |

## Linked dashboards
- Forward candidates dashboard (7 frozen forward candidates, built by Search A): `FORWARD_DASHBOARD.md` — not published yet.
- Mechanism-level exhaustion register (Search C): `EXHAUSTION_REGISTER.md` — not published yet.

All figures are research results on seen 2022-24 data; none is a deployment approval. Research only: no purchases, account changes, credentials, live orders or deployment.

## Change log
- 2026-12-12 13:24 UTC: register created with the nine TB-EXEC-003 entries.
- 2026-12-12 13:44 UTC: owner rule "forex only" added as scope; US13 breakout (rows 3-4) and D1 (row 7) marked out of scope for deployment. Roles: A = simulator, FX costs, scoring; B = FX intraday; C = multi-day FX; D = FX portfolio and bot engineering.
- 2026-12-12 15:25 UTC: row 2 updated (Search A reports V3-01 and V3-02 fixed in Simulator V4, 30 tests; not yet independently verified). Row 6 notes A's V4 1-year best of 20/300. A's V4 rerun reproduces rows 3-5 (24, 154, 113). Rows 8-9 unchanged: no FX candidate qualifies.
- 2026-12-12 15:52 UTC: TB-EXEC-004. V4 independently passes 31 tests; V3-01/V3-02 independently confirmed fixed (row 2); added rows 10-12 (zero deployment-qualified FX strategies; USDJPY F8 batch 19 closed; holdouts preserved); added links for the forward dashboard and C's exhaustion register.
