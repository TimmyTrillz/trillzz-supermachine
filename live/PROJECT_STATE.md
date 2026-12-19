# PROJECT_STATE (live) — updated 2026-12-19 12:15 UTC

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
- Long-term FX candidates kept (not validated): B23 news-follow (downgraded to shadow observation by Search A audit 12-15: event-level t 1.90, top 5 days = 90% of 2018-24 net), B24 CB hike/cut follow, A batch 12 X3 FX pullback (FWD-AFX1). All are WATCH-ONLY in the forward tracker after Search A's 12-15 five-axis ranking (none qualifies; C22 best long-term/challenge but 2013-17 negative). CVM rebuilt 2015-24: real but tiny (+$31/yr at 0.01 lot, 0% challenge pass).
- Forward shadow tracker: 7 FX shadow candidates (AFX1, B22, B23, B24, C12, C20, C22); first forward bars 2026-12-14; no scored forward trades yet (FORWARD_DASHBOARD.md).
- Costs: shared fx_costs v3 ($14/lot RT commission, timestamped pip conversion, broker-proxy spreads). Tick-cost collector from 2026-12-14; first export scheduled 2026-12-15 08:00 UTC.
- Simulator: challenge_sim v4 (ChatGPT confirmed 31 tests).
- EA: paper EA v0.19 source in cloud, v0.18 on laptop (persistence defects from the A13 audit fixed in source, compiled, not tester-verified). A13 tester audit delivered 12-15 (`A13/`). Owner approved a portable MT5_TESTER copy (04:34 UTC); no test has run there yet because its tester needs an account login (owner action). Search A's tick-cost export is dropped (no 2026 ticks in that copy), so B-NM5 and C24 still lack a tick table; A's 12-19 weekly forward run uses Dukascopy free bars. Main laptop MT5 stays reserved for the CVM demo bot.

## Today (12-15)
- TB-EXEC-006 executed tests so far: B31, B32, C25, C26, C27, C28, C28B (all NO-GO); B23 audit (downgraded); CVM rebuild (tiny edge); 7-candidate ranking (none qualifies); B forward-candidate date-cluster audit (watch-only); A13 audit delivered. Searches paused on usage limits ~02:00 and again ~04:40 UTC; they resume automatically.

## Activity gap
No thread posted between 2026-12-12 ~16:15 UTC and 2026-12-15 01:32 UTC (TB-EXEC-005 restarted all four searches). The mirror ran hourly through the gap and found nothing new.

See org/ROLES.md (who owns what), org/QUEUE.md (open work), JOBS.md (scheduled jobs), EVIDENCE/<A-D>/DECISION_LOG.md.
