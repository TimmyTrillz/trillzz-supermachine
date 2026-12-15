# PROJECT_STATE (live) — updated 2026-12-15 04:15 UTC

This is the live research state, published under TB-EXEC-005. The starter package's PROJECT_STATE.md on `main` is the original brief and is unchanged.

## Goal and hard rules
- Goal: a bot that can pass a $5,000 FundedNext Stellar Lite challenge. Free data only, nothing paid.
- Scope: FOREX ONLY (owner, 2026-12-12 13:41). No stocks, indices, gold or crypto.
- Research only: no purchases, account changes, credentials, live orders or deployment. Paper/tester only, Algo Trading off.
- Sealed holdout 2025-01-01..2026-12-13 is never scored. Forward shadow bars start 2026-12-14.
- Newest owner directive: DIRECTIVES/TB-EXEC-006.md (2026-12-15 01:52 UTC, profitability first: every cycle must produce an executed or recovered profitability result). Also in force: TB-EXEC-005. Earlier: TB-EXEC-002/003/004.

## Where things stand (facts from the decision logs)
- Validated strategies: 0. Deployment-qualified FX strategies: 0 (CENTRAL_REGISTER rows 9-10).
- Variants tested across all lanes: tens of thousands; every FX family so far is gross ~0 or below retail cost (EXHAUSTION_REGISTER.md).
- Long-term FX candidates kept (not validated): B23 news-follow (downgraded to shadow observation by Search A audit 12-15: event-level t 1.90, top 5 days = 90% of 2018-24 net), B24 CB hike/cut follow, A batch 12 X3 FX pullback (FWD-AFX1). All are shadow observations in the forward tracker.
- Forward shadow tracker: 7 FX shadow candidates (AFX1, B22, B23, B24, C12, C20, C22); first forward bars 2026-12-14; no scored forward trades yet (FORWARD_DASHBOARD.md).
- Costs: shared fx_costs v3 ($14/lot RT commission, timestamped pip conversion, broker-proxy spreads). Tick-cost collector from 2026-12-14; first export scheduled 2026-12-15 08:00 UTC.
- Simulator: challenge_sim v4 (ChatGPT confirmed 31 tests).
- EA: paper EA v0.14 compiled (fail-closed, exposure caps). A13 tester audit is open (Search D, TB-EXEC-005).

## Today (12-15)
- TB-EXEC-006 executed tests so far: B31, B32, C25, C26, C27 (all NO-GO); B23 audit (downgraded). Searches paused on a usage limit from ~02:00 UTC; they resume automatically.

## Activity gap
No thread posted between 2026-12-12 ~16:15 UTC and 2026-12-15 01:32 UTC (TB-EXEC-005 restarted all four searches). The mirror ran hourly through the gap and found nothing new.

See org/ROLES.md (who owns what), org/QUEUE.md (open work), JOBS.md (scheduled jobs), EVIDENCE/<A-D>/DECISION_LOG.md.
