# QUALITY AUDIT (independent audit of all work in batches 1-2)

Scope: S001-S030, 90 variant trials, 180 ledger rows. Auditor = same Claude Sonnet 5.5 session that produced the work, so this is a *self-audit*; its independence is limited and a human/referee should re-run `outputs/code`. Nothing previously recorded was modified: all 180 ledger rows reproduce exactly from source (`data_checks/ledger_reconciliation.txt`), selected signal files are byte-identical to the SHA-256 hashes recorded at creation (**verified**). The only code change was a result-identical memoisation in `engine.daily_equity`.

## Headline findings

1. **No validated edge.** Under base modelled costs, 1 of 30 selected variants are positive in both 2023 and 2024 (S030); under stress as well: S030. 20 lose in both years; 9 are positive in exactly one year (S012, S013, S014, S023, S025, S026, S027, S028, S029) - the typical signature of selection noise. Across all 90 variants, 5 are positive in both years at base cost (S012-V2(191 trades), S012-V3(283 trades), S025-V2(604 trades), S030-V1(52 trades), S030-V3(14 trades)).
2. **Costs flip most results negative.** Diagnostic zero-cost run (NOT a profitability claim, costs of zero are unattainable): 11 of 30 are positive in both years before costs (S002, S003, S006, S008, S009, S012, S015, S016, S018, S025, S030), meaning for the other 19 even a cost-free fill gives no consistent gain. A pre-cost positive says little: symmetric stop/target rules on a random walk earn ~0 before costs, and the small positives here are the size expected from noise. Stress-cost results of the 5 both-years-positive variants: S012-V2 stress -7.37/-3.24; S012-V3 stress -10.9/-9.51; S025-V2 stress 93.87/-19.99; S030-V1 stress 14.37/14.69; S030-V3 stress 0.96/7.99.
3. **Research backing is thin.** 14 of 30 ideas have only indirect (C1) support, 16 none (C0), zero have direct (C2). See RESEARCH_EVIDENCE.md.
4. **Distinctness is overstated.** 30 ideas fall into 7 mechanism clusters ({'A_trend_momentum': 4, 'B_range_breakout': 6, 'C_regime_switch': 2, 'D_short_horizon_reversion': 5, 'E_level_rejection_sweep': 3, 'F_cross_pair': 4, 'G_clock_time_flow': 6}); maximum pairwise daily-P&L correlation is 0.39, but for several ideas the 3 'variants' are almost the same signal set (variant signal overlap >= 0.9: S007(0.932), S009(0.942), S011(1.0), S012(1.0), S026(0.962), S027(1.0)) because they differ only in stop/target multiples. Correct counts: **90 trials -> 30 ideas -> 7 families -> 0 validated discoveries.**
5. **Backtester is mechanically sound with one documented limitation.** All structural tests pass (see BACKTEST_TEST_RESULTS.md); look-ahead 'future-poison' test passed on all 90 variant runs; gap-aware re-run finds 76 adverse non-entry gap fills across 30 strategies and changes no yearly P&L sign.
6. **Funded-account feasibility:** {'INFEASIBLE_NO_VALIDATED_EDGE': 29, 'UNPROVEN_SMALL_SAMPLE': 1}. Provisional drawdown limits would be breached (8% static = $400) by: S004, S010, S011, S016, S017, S018, S024; 4% daily ($200): none. Cost >= 10% of median target for 11 strategies.

## 1. Research quality
See RESEARCH_EVIDENCE.md. Key points: only abstracts/search snippets were read; 3 seed sources were not re-read (Moskowitz et al, PBO paper, BIS) and Krohn et al was unreadable (HTTP 403). The strongest honest statement for any candidate is 'motivated by a related published phenomenon'. Several hypotheses (S002, S007, S010, S017, S018, S024) are folklore indicator rules and should not have been framed as research-driven.

## 2. Distinctness
See DISTINCTNESS_AUDIT.csv (per strategy) and DISTINCTNESS_PAIRS.csv (all 435 pairs: P&L correlation and signal overlap). Verdict rule: DUPLICATE_RISK if |P&L corr| >= 0.5 or >= 50% signal overlap within 2 bars; none flagged at that threshold, but P&L correlation among uniformly losing strategies is dominated by the common cost drag and is a weak distinctness test, so cluster membership is the main separator. Known near-overlaps: S004/S024 (compression -> expansion), S016/S026 (regime switching), S003/S011 (opening-range breakout, different session), S009/S019/S012 (level rejection), S001/S023/S029 (trend). Variants are never counted as independent discoveries. All trials are retained.

## 3. Backtest validity (details in BACKTEST_TEST_RESULTS.md)

| Area | Finding |
|---|---|
| Look-ahead | Future-poison test (all prices/volume after 2024-03-01 randomised) leaves earlier signals identical for 30 ideas x 3 variants; earlier truncation test also passed. Rolling statistics are updated after use. |
| Execution delay | Fill at next bar open for every trade; 100% of fills are exactly +15 min after the signal bar; signals on pre-gap/last/warm-up bars refused. |
| Spread/commission/slippage | Hypothesised constants (0.7-1.4 pip, x2 at 23-00h, $0.07 RT, stress x1.5 + 0.3 pip/side). Too static: no news widening, no weekday/session variation, no slippage on stops. **Optimistic by construction in volatile minutes.** Not broker terms. |
| Exits | Same-bar stop/target resolves to stop; time exit at close; flatten before gaps. **Limitation:** after the entry bar, an open gap beyond the stop fills at the stop (T11). Quantified: 76 adverse events, no sign changes. Favourable target gaps are conservatively ignored in the recorded results. |
| Trade overlap/exposure | 0 same-symbol overlaps in 38,206 trades; <= 4 simultaneous positions per strategy; strategies are evaluated separately, **not as a combined portfolio** (no cross-strategy netting, S015 pays two spreads on two legs). |
| Missing data | Bars missing inside a day are not interpolated; gaps >60 min trigger flatten; shorter gaps (15-60 min) are allowed inside trades. |
| Accounting | Daily equity = closed P&L + floating mark at each date's last bid close (floating excludes entry spread; approximate). Per-trade P&L verified synthetically. |
| Sample/selection | Variants chosen on 2023 base net; 2024 is out-of-sample only for that single split and I have seen 2024 results (not pristine). 90 trials, ~2 years, one USD regime sequence. Expected maximum |t| from ~90 pure-noise trials is roughly 2.4-2.5, so isolated t~2 results (S025 2023 t=2.0, S030 t~2.0) are not distinguishable from chance. |
| Not validated | DST/broker timezone; intrabar path; swap; broker stop levels; hidden-year data (not accessed). |

## 4. Complete results
COMPLETE_RESULTS.csv: 900 rows = 30 strategies x 3 variants x 2 cost scenarios x (ALL + 4 pairs); per row 2023/2024/total n, net $, win rate, profit factor, max daily-equity drawdown; plus research confidence and rejection/watchlist reason. Original failed trials are all present (selected_by_2023 = no rows included).

Zero-cost diagnostic (selected variants; net $ at 0.01 lot):

| ID | gross 2023 | gross 2024 | base 2023 | base 2024 |
|---|---|---|---|---|
| S001 | -20.05 | 41.07 | -77.46 | -16.7 |
| S002 | 64.56 | 3.76 | -155.04 | -221.95 |
| S003 | 0.4 | 27.89 | -126.78 | -94.35 |
| S004 | -67.87 | -83.22 | -223.51 | -246.32 |
| S005 | 9.64 | -1.83 | -29.25 | -47.43 |
| S006 | 223.08 | 180.13 | -117.44 | -192.63 |
| S007 | -10.31 | 19.64 | -73.74 | -54.24 |
| S008 | 54.0 | 107.19 | -62.75 | -5.75 |
| S009 | 27.36 | 48.55 | -132.09 | -80.49 |
| S010 | -34.36 | 9.57 | -260.57 | -176.3 |
| S011 | -95.45 | -51.33 | -223.46 | -195.56 |
| S012 | 54.45 | 26.73 | 16.18 | -0.63 |
| S013 | 19.86 | -3.21 | 2.61 | -19.47 |
| S014 | 15.51 | -7.58 | 13.01 | -13.03 |
| S015 | 4.27 | 5.89 | -4.5 | -1.95 |
| S016 | 80.89 | 76.27 | -241.89 | -264.18 |
| S017 | -97.19 | -59.19 | -357.27 | -298.71 |
| S018 | 32.45 | 39.16 | -348.03 | -347.58 |
| S019 | -13.72 | 1.14 | -108.96 | -64.25 |
| S020 | 39.95 | -14.73 | -4.32 | -51.13 |
| S021 | 61.88 | -0.21 | -18.35 | -68.71 |
| S022 | 118.91 | -93.71 | -49.42 | -206.83 |
| S023 | -93.31 | 61.89 | -107.4 | 50.57 |
| S024 | -44.53 | -91.26 | -331.77 | -364.21 |
| S025 | 183.36 | 47.22 | 129.93 | -10.6 |
| S026 | 50.02 | -41.09 | 2.68 | -79.14 |
| S027 | -10.22 | 4.0 | -14.73 | 1.08 |
| S028 | 75.31 | -35.89 | 27.47 | -94.98 |
| S029 | -34.85 | 71.03 | -98.58 | 16.48 |
| S030 | 20.51 | 23.21 | 16.78 | 18.03 |

## 5. Funded-account feasibility (FundedNext Stellar Lite, $5,000, provisional)
- **Previously frozen risk constraints:** none were recorded in this workspace (TOP_FIVE_FROZEN.json is empty; CHALLENGE.md specifies only $5,000 paper balance and 0.01-lot-equivalent P&L). I therefore invented no constraints; I only retained: fixed 0.01 lot, no lot scaling, one position per symbol, mandatory stop, no martingale/grid.
- **Account rules used (UNVERIFIED, third-party summaries only, not the official FundedNext page):** 4% daily loss ($200) and 8% static maximum loss ($400), 5 minimum trading days, profit targets 8%/4%. Sources disagree on the daily-loss reference point (balance vs equity). Confirm on the official page before relying on anything. Broker commission/spread on that account are unknown.
- **Minimum size:** the model already uses the smallest typical lot (0.01); risk per trade is at most $26.11 (0.52% of $5,000), so position size is NOT binding; **costs are**: median round-trip cost (spread+commission) is 1.4-2.1 pips versus median targets of 12-30 pips for most M15 strategies (cost >=10% of target for 11 strategies).
- Results per strategy in FUNDED_FEASIBILITY.csv. Verdicts: {'INFEASIBLE_NO_VALIDATED_EDGE': 29, 'UNPROVEN_SMALL_SAMPLE': 1} - no strategy is executable-with-edge. Strategies breaching the provisional 8% limit would fail the challenge outright: S004, S010, S011, S016, S017, S018, S024.

## 6-8. Data gaps and continuation
DATA_REQUIREMENTS.md; CONTINUATION_PLAN.md (10 prioritised hypotheses; nothing implemented yet).

## Reproduce
`python outputs/code/complete_results.py && python outputs/code/backtest_tests.py && python outputs/code/audit_extra.py && python outputs/code/audit_docs.py` from the workspace root (Python 3.11, stdlib only; each ~1-2 min). Earlier steps: validate_data.py, run_batch1.py, run_batch2.py, make_reports.py.
