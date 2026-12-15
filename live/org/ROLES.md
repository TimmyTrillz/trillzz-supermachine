# Roles (per TB-EXEC-006, 2026-12-15 01:52 UTC; supersedes TB-EXEC-005 where they differ). Forex only, research and paper only.

Thread title (exact) | TB-EXEC-006 role | Owns
---|---|---
Search A: simulator and FX costs | Recover the strongest previously positive after-cost strategies | Historical reconstruction, execution accuracy, independent validation (incl. B23 audit, long-term only); challenge_sim; fx_costs; tick-cost collector; forward tracker / FORWARD_DASHBOARD.md
Search B: FX mean reversion and central-bank events | Genuinely distinct short-duration FX strategies | Executed historical backtests on approved data; no repeat of S17/S18/F8 without a documented material correction; check X15 ownership with C before Tokyo pre-fix work
Search C: multi-day FX | Structural, behavioural and institutional FX mechanisms | Accessible historical data only; avoid rejected mechanisms (EXHAUSTION_REGISTER.md); C24 status
Search D: combined portfolio and bot engineering | Essential A13 validation and critical safety defects | Paper EA + risk engine; A13 audit, SUMMARY.txt, ea_test_A13_audit.zip; no unnecessary architectural expansion
Mirror: ChatGPT live status branch | Central evidence mirror | research/live-status branch: PROJECT_STATE, org/, JOBS, decision logs, CENTRAL_REGISTER, directives, evidence

Every research cycle must produce one of: an executed historical profitability test; a recovered, independently checked historical result; a materially improved validation of a surviving candidate; or precise evidence of why execution is blocked plus the next authorised avenue. Documentation, dashboards, infrastructure and proposals do not count.
Rank candidates separately for: long-term profitability, challenge completion, capital preservation, first payout within 14 days, sustainable funded performance.
Do not repeat M80, M82, M83, F8, S17, S18 without a documented material correction. No purchases, live orders, deployment, martingale, loss chasing or contaminated holdouts.
Cross-project recovery (OPUS, TRUE OPUS, SUPERMACHINE) is assigned to the Bot Skills Organisation project; check trillzz-team / LANES.md before claiming work.
Allocation (TB-EXEC-005): 50% discovery, 25% backtesting, 15% adversarial validation, 10% EA engineering.
