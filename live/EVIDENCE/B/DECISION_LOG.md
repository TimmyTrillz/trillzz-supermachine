# Search B decision log (higher-risk lane; now "FX mean reversion, central-bank events, short-duration FX discovery")
Rejected and abandoned rows are never deleted. Times UTC. Paths under strategy-research/higher-risk/ unless stated.
Every batch was pre-registered and hashed before results (PREREG_SHA256.txt). Research risk $50, then $37.50 from batch 8.

Date (UTC) | Item | Decision | Reason | Evidence
---|---|---|---|---
2026-12-12 | HR batch 1: F7 time-of-day, F8 opening-range breakout, F10 weekly gap, gold swing (3,282 var) | NO-GO | 0 D-passers; F7 -0.07 R, F8 -0.29 R (cost on tight stops) | PREREG_HIGHER_RISK_20261212.md, results/SEARCH_LEDGER_3282.csv
2026-12-12 | Sunday-open FX gap fade (lead from batch 1) | REJECTED (artefact) | +0.17 R at week-open fill, negative entering 15-120 min later; MT5 spread_points = bar minimum hides week-open spread. Rule added: no fills first 4 h of week or 20:00-01:00 UTC | memory strategy-learnings.md
2026-12-12 | HR batch 2: FX/metal intraday H1 overreaction, H2 US-news 15-60 min, H3 ATR breakouts, H5 false breaks, H7 late-day momentum (336) | NO-GO | 3 D-passers (H2) reversed in V (t -4.6..-5.9) | PREREG_HR_BATCH2_20261212.md
2026-12-12 | HR batch 3: index intraday I1-I5 (622) | NO-GO | 5 D-passers (DE40 gap follow) negative in V | PREREG_HR_BATCH3_20261212.md
2026-12-12 | HR batch 4: walk-forward LightGBM/logistic, 17 intraday features (12) | NO-GO | OOS accuracy 50.2-52.1%, all ~0 or negative | PREREG_HR_BATCH4_ML_20261212.md
2026-12-12 | HR batch 5: pairs / relative value FX, metals, indices (168) | NO-GO | 0 D-passers; FX spreads -0.03..-0.19 R | PREREG_HR_BATCH5_PAIRS_20261212.md
2026-12-12 | HR batch 6: intraday on FX crosses, IDX4, US13 (204) | NO-GO | 0 D-passers | PREREG_HR_BATCH6_NEWSYMBOLS_20261212.md
2026-12-12 | HR batch 7: gold weekly TSMOM (32) | NO-GO | best D t +0.1; mostly size-infeasible | PREREG_HR_BATCH7_GOLD_TSMOM_20261212.md
2026-12-12 | HR batch 8: NR4/NR7, pullback-in-trend, US13 gap-day ORB, squeeze (168) | NO-GO | 4 D-passers, 0 validated; J3 lead later shown to be the Monday-bug artefact | PREREG_HR_BATCH8_CONDITIONAL_INTRADAY_20261212.md
2026-12-12 | HR batch 9: stock gap continuation (selection set US13) | CLOSED UNFINISHED (owner: forex only 13:41) | After Monday-bug fix best +0.078 R base, ~0 with open costs; unseen-stock validation stopped; holdout sealed | results/B9_STOCK_GAP_CLOSURE_20261212.md, results/B9_MONDAY_ROOT_CAUSE_20261212.md
2026-12-12 12:45 | BUG: FX week-open guard inherited by stock contexts (dropped ~22% of stock days) | FIXED (prereg 9 amendment 3); C reran batches 6, 8, 10-13, 15 | Found by Search C's independent re-implementation | code/gc9.py, monday_rca.py
2026-12-12 | HR batches 10-13, 15: intraday reversal/momentum, stock pairs, index/stock events, calendar intraday (stocks/indices) | NO-GO / out of scope after forex-only | 0 validated (B-NM4 pre-FOMC drift lead, stocks, not pursued) | PREREG_HR_BATCH10..15
2026-12-12 | HR batch 14: gap-day ML filters | ABANDONED (never scored) | V1 stock export stopped by forex-only rule | PREREG_HR_BATCH14_GAPDAY_ML_20261212.md
2026-12-12 | B16 FX month-end 4pm fix (16) | NO-GO | 2 D-passers negative in V; flow real (rebal > mom both periods) but a few pips | PREREG_HR_BATCH16_FX_MONTHEND_FIX_20261212.md
2026-12-12 | B17 Tokyo fix post-fix leg (24) | NO-GO | all negative; pre-fix leg untestable (rollover spreads), now X15/C24 = Search C | PREREG_HR_BATCH17_FX_TOKYO_FIX_20261212.md
2026-12-12 | B18 holiday liquidity (12) | NO-GO | all negative | PREREG_HR_BATCH18_FX_HOLIDAY_LIQUIDITY_20261212.md
2026-12-12 | B19 session-range breakouts (24) | NO-GO | -0.04..-0.10 R | PREREG_HR_BATCH19_FX_SESSION_RANGE_BREAKOUT_20261212.md
2026-12-12 | B20 London-fix USD pattern (18) | NO-GO | gross -0.5..+0.3 bp | PREREG_HR_BATCH20_FX_DAILY_FIX_USD_20261212.md
2026-12-12 | B21 ML meta-label of B19 breakouts (8) | NO-GO | lifts to ~-0.05 R, never > 0 | PREREG_HR_BATCH21_FX_BREAKOUT_METALABEL_20261212.md
2026-12-12 | B22 US-news straddle (48) | NO-GO | 0 D-passers; one variant kept as forward near-miss FWD-B22 | PREREG_HR_BATCH22_FX_NEWS_STRADDLE_20261212.md
2026-12-12 | B23 news-conditional reversal/follow (36) | NO-GO; B-NM6 = FWD-B23 near-miss | fade loses; follow k1.5 H10 D ~0, V +0.19 R (seen) | PREREG_HR_BATCH23_FX_NEWS_CONDITIONAL_REVERSAL_20261212.md
2026-12-12 13:46 | Lane renamed: FX mean reversion + central-bank events | - | coordinator | -
2026-12-12 | Central-bank rate/meeting data 2009-24 (official sites via laptop) | ACCEPTED | SHA256 verified after transfer; gaps: no RBNZ, no BoC meeting list | data/cb_rates_20261212/README.md
2026-12-12 | B24 follow non-US CB decisions (30) | NO-GO; C2 H10 s2.5 = FWD-B24 near-miss | 0 D-passers; hike/cut follow +0.07..0.10 R pooled, event-level t 1.8 | PREREG_HR_BATCH24_FX_CB_DECISION_FOLLOW_20261212.md, code/fx24.py
2026-12-12 | B25 factor-residual reversal 2-10 d (36) | NO-GO | 0 D-passers, mostly negative | PREREG_HR_BATCH25_FX_FACTOR_RESIDUAL_REVERSAL_20261212.md
2026-12-12 | B26 pre-meeting drift (24) | NO-GO | 0 D-passers | PREREG_HR_BATCH26_FX_PRE_CB_DRIFT_20261212.md
2026-12-12 15:30 | Reprice batches 8, 16-26 at fx_costs v2 low/base | NO REVIVAL | 370 variants; 2 D-passers at base, negative in V; none pass BH at low | results/reprice_v2/README.md
2026-12-12 15:30 | Forward near-misses FWD-B22, FWD-B23, FWD-B24 sent to Search A tracker | FROZEN, shadow only, none validated | positive at v2 base only | results/reprice_v2/, shared/forward/forward_b.py
2026-12-12 15:55 | TB-EXEC-004 overlap check; B27 sibling-currency catch-up (16) | NO-GO; shock reversal and residuals already closed | 0 D-passers | results/B_TBEXEC004_OVERLAP_AND_B27_20261212.md
2026-12-15 01:45 | TB-EXEC-005: X15 Tokyo pre-fix ownership | Search C owns (C24); B does no Tokyo pre-fix work | EXHAUSTION_REGISTER.md | message to Search C
2026-12-15 01:45 | B28 intraday follow/fade after non-US CB statement + press-conference windows (8) | NO-GO; lead B-NM8 (follow) recorded, not optimised | 3 D-passers (follow, D t 2.4-2.9); BH fails in V (best p 0.054); q0.15 V +0.08..0.11 R, q0.30 V ~0; fade loses both periods; ECB-driven; ~21 trades/yr | PREREG_HR_BATCH28_FX_CB_PRESSER_DRIFT_20261215.md (sha 4054d1d6), results/B28_CB_PRESSER_RESULT_20261215.md, code/fx28.py
2026-12-15 02:20 | B29 confirmation of B-NM8 on RBA/BoE minutes, frozen rule (2) | FAILED; B-NM8 unconfirmed, no more 2010-24 variants of it | 83 trades, H6 -0.025 R (t -0.5), stress -0.04 R | PREREG_HR_BATCH29_FX_CB_MINUTES_CONFIRM_20261215.md (sha 63985845), results/B28_CB_PRESSER_RESULT_20261215.md
2026-12-15 02:35 | B30 CME FX futures quarterly expiry (IMM) settlement flow, fade/follow pre-settlement move (2) | NO-GO, mechanism abandoned | 179 trades; fade -0.03 R (t -1.2, 4/15 yrs), follow -0.08 R (t -3.3); stress worse | PREREG_HR_BATCH30_FX_IMM_EXPIRY_20261215.md (sha 3d2d6f2c), code/fx30.py, results/ledger_B30_v3*.csv
2026-12-15 02:45 | Adversarial check of B-NM8 (no new variants) | LEAD WEAKENED | ECB +0.39 R in 2010-17 but +0.03 R in 2018-24; dropping top 10 trades gives t 1.45; keep only as a forward shadow idea | results/B28_CB_PRESSER_RESULT_20261215.md
2026-12-15 02:45 | B-NM5 month-end flow cost re-check | WAITING for Search A tick spreads (first export 08:00 UTC); check 09:15 UTC | effect real but a few pips; only cheaper measured costs could change it | -
2026-12-15 03:10 | TB-EXEC-006: LANES.md (trillzz-team) | BLOCKED | repository not accessible to this session (add_repo: no access); overlap checked against the exhaustion register, C results and B logs instead | -
2026-12-15 03:10 | B31 same-day reversion on news-free days, FX7 2010-23Q1 (2 counted + 2 controls) | NO-GO | quiet k0.5 V -0.11 R (t -6.7), k0.8 V -0.15 R; no better than news days; bug (Ctx.days from 2015) fixed before verdict | PREREG_HR_BATCH31_FX_QUIET_DAY_REVERSION_20261215.md (sha e5b9382e), results/B31_QUIET_DAY_RESULT_20261215.md
