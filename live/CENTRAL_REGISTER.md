# Central register

Last updated 2026-12-12 16:15 UTC. Source: owner directive TB-EXEC-003 (`DIRECTIVES/TB-EXEC-003.md`), based on ChatGPT's independent review against commit `8f8bab8` (`REVIEW/TB04-V3/`). The orchestrator updates this file as searches report; every change gets a dated line in the change log below.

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
- Forward candidates dashboard (7 frozen forward candidates, built by Search A): `FORWARD_DASHBOARD.md` — published 16:01 UTC (plus `FORWARD_DASHBOARD_TRADES.csv`). 7 shadow candidates (AFX1, B22, B23, B24, C12, C20, C22); forward window starts 2026-12-14, 0 trades so far. All are shadow observations, not validated strategies.
- Mechanism-level exhaustion register (Search C): `EXHAUSTION_REGISTER.md` — published 16:00 UTC (source `strategy-research/thread-c/register/FX_MECHANISM_EXHAUSTION_REGISTER_20261212.{md,csv}`). 28 FX mechanisms: 19 no edge shown, 4 real but below retail cost, 1 data-limited, 1 underpowered, 1 artifact corrected, 2 open in B. No FX rejection traced to a modelling defect.

All figures are research results on seen 2022-24 data; none is a deployment approval. Research only: no purchases, account changes, credentials, live orders or deployment.

## Change log
- 2026-12-12 13:24 UTC: register created with the nine TB-EXEC-003 entries.
- 2026-12-12 13:44 UTC: owner rule "forex only" added as scope; US13 breakout (rows 3-4) and D1 (row 7) marked out of scope for deployment. Roles: A = simulator, FX costs, scoring; B = FX intraday; C = multi-day FX; D = FX portfolio and bot engineering.
- 2026-12-12 15:25 UTC: row 2 updated (Search A reports V3-01 and V3-02 fixed in Simulator V4, 30 tests; not yet independently verified). Row 6 notes A's V4 1-year best of 20/300. A's V4 rerun reproduces rows 3-5 (24, 154, 113). Rows 8-9 unchanged: no FX candidate qualifies.
- 2026-12-12 15:52 UTC: TB-EXEC-004. V4 independently passes 31 tests; V3-01/V3-02 independently confirmed fixed (row 2); added rows 10-12 (zero deployment-qualified FX strategies; USDJPY F8 batch 19 closed; holdouts preserved); added links for the forward dashboard and C's exhaustion register.
- 2026-12-12 16:15 UTC: forward dashboard and exhaustion register published and linked. No row changes: Search A's cost model v3 (commission corrected to $14/lot round trip, time-stamped pip conversion) changed no verdict (`strategy-research/shared/costs/FX_COSTS_V3_SENSITIVITY_20261212.md`); B's TB-EXEC-004 mechanisms (B25-B27) and C23 all NO-GO.
- 2026-12-15 01:40 UTC: TB-EXEC-005 received (`DIRECTIVES/TB-EXEC-005.md`). No row changes. B23 recorded as long-term candidate only, not validated (ChatGPT ledger check: 2010-17 83 trades +6.955R PF 1.458; 2018-24 98 trades +18.117R PF 2.067; 74.7% of later profit in 2022-23). Codex S17A/S17B, 8 S17 robustness variants and S18 (176 trades, -$7.55 at 0.01 lot, PF 0.927, stress -$25.15) recorded as rejected. No thread activity 12-12 16:15 .. 12-15 01:32.
- 2026-12-15 01:55 UTC: TB-EXEC-006 (`DIRECTIVES/TB-EXEC-006.md`, profitability first). B23 stays long-term only: independent review found that removing the five best 2018-2024 entry dates cuts its net from +18.117R to +1.793R (source: owner directive, ChatGPT review). Do-not-repeat list without a documented material correction: M80, M82, M83, F8, S17, S18. No row changes.
- 2026-12-15 04:15 UTC: Search A B23 audit (TB-EXEC-005): ChatGPT figures reproduced; independent raw rebuild 181/181 trades (R corr 0.998); event-level t 1.90 (55 news days, top 5 = 90% of 2018-24 net); one risk unit per event +0.055 R t 1.26. B23 DOWNGRADED to shadow observation only (`EVIDENCE/A/B23_AUDIT_RESULT_20261215.md`, `strategy-research/search/b23_audit/`). New NO-GOs under TB-EXEC-006: B31 quiet-day reversion, B32 pre-FOMC short USD (+0.05..0.06 R, t 1.1-1.4, not significant), C25 MOF flows, C26 SNB sight deposits, C27 Fed vs ECB balance sheets. No row changes: still zero validated FX strategies.
- 2026-12-15 09:15 UTC: Search A TB-EXEC-006 ranking (`EVIDENCE/A/RANK_TBEXEC006_RESULT_20261215.md`): CVM rebuild 2015-24 +$315/10 yrs at 0.01 lot, Sharpe 0.22, 0% challenge pass; 7 FX candidates ranked on 5 axes, none qualifies; all forward entries WATCH-ONLY. Search B date-cluster audit: B22/B23/B24 rest on 3-5 event dates. Search C: C28 USD funding stress REJECT (crisis-dependent), C28B pre-2010 check FAILED (`thread-c/results/C28B_RESULT_20261215.md`), X32 NO_EDGE. Search D A13 audit delivered (`A13/`). No row changes: still zero validated FX strategies.
