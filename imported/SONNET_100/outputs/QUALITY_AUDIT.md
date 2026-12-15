# QUALITY AUDIT (research quality gate) - Sonnet 5.5, 2026-11-19

Scope: everything done in batches 1-2 (S001-S020, 89 variants). Nothing was deleted or altered: `TRIAL_LEDGER.csv`, `batches/`, `signals/`, `attempts/` are unchanged. All new files are additions. Hidden 2025+ data and the other researcher's workspace were not accessed.

## 0. Verdict in five lines
1. **No strategy is validated, none is profitable, none merits referee holdout.** 0/20 selected configs pass the pre-declared gates; 83/89 variants are REJECT and 6 are WATCHLIST (positive both years at base cost, all fail other gates: S010 v01-v05, S013 v02).
2. **Distinctness was overstated** in my earlier FINAL_STATUS ("20 distinct mechanisms"). The 20 ideas collapse to **11 mechanism clusters**; 9 of the 20 ideas are not independent discoveries. Corrected in FINAL_STATUS.md.
3. **Research support is weak for all 20** (RESEARCH_EVIDENCE.md): best case S003 (FX-literature, institutional scale), otherwise analogies, volatility-only sources, generic indicators or my own hypotheses. Two catalog citations were wrong/misleading (S017 cited R11 which describes reversal; S008/S002 cited R01 which does not support them).
4. **Backtester**: mechanically sound on 25 deterministic tests and a future-poisoning test of all 89 variants (details BACKTEST_TEST_RESULTS.md), but its *assumptions* (modelled costs, M15 bid, stop-first, flat-before-gaps, no swap) are not validated broker behaviour.
5. **Funded-account feasibility**: all selected configs fit 0.01 lot and the provisional drawdown limits, but 17/20 have negative net P&L, and the 3 with tiny positive totals (S007, S010, S018: +$3.54, +$31.16, +$2.42 over 2 years) are 1-8% of a single phase-1 target; none is feasible as a challenge strategy.

## 1. Research quality
See RESEARCH_EVIDENCE.md (per-strategy table). Key points: a read abstract is not validation; 3 seed sources unread (R02, R04, R12); R14-R16 added. FundedNext rules come from conflicting secondary sources and the official page returned 404.

## 2. Distinctness
See DISTINCTNESS_AUDIT.csv, audit/pnl_correlation_matrix.csv. Clusters: C1 daily trend (S001, S011), C2 cross-pair momentum (S013, S014), C3 intraday trend persistence (S012, S015, S017), C4 compression/range breakout (S004, S005, S019, S020), C5 intraday mean reversion (S002, S009), C6 fixing reversal (S003), C7 weekend open (S010, S016), C8 vol shock (S007), C9 time-of-day seasonality (S008), C10 cross-pair lead-lag (S006), C11 trend pullback (S018). Largest daily-P&L correlations between selected configs: S001-S013 (0.67), S011-S020 (0.49), S011-S019 (0.36), S015-S019 (0.34), S007-S009 (0.32); daily P&L correlations are mostly small because most strategies trade sparsely, so low correlation here does **not** prove distinct economics - clusters were assigned from the mechanism, correlation is supporting evidence only. The same-symbol-day overlap column is dominated by S001 (trades every pair every day) and should be read with that in mind. All 89 trials are retained; variants in a cluster are not counted as independent discoveries. Effective independent hypotheses tested: **11**, not 20 and not 89.

## 3. Backtest validity (full detail: BACKTEST_TEST_RESULTS.md)
Verified: next-bar fills, bid/ask treatment, spread/slippage/commission arithmetic by hand-computed tests, stop gaps, target conditions, overlap boundary, equity/drawdown accounting, determinism, no-look-ahead via future-poisoning on all 89 variants with leak-injection controls, and full reproduction of every original ledger line (0 mismatches over 89 variants).

**Defects / weaknesses found and disclosed (none changes a conclusion, because all conclusions are negative; each would matter if a strategy ever looked positive):**
- **Flat-before-gap rule uses the future gap** for non-weekend (holiday) gaps - 3 per pair per year; mild optimism. Weekends are predictable. (A16 test documents it.)
- **Stop-first** convention inside a bar is conservative for trades that would have hit target first, optimistic in no case.
- **Constant slippage and modelled spreads**; no news widening; spreads doubled only at broker hours 23-00. This penalises daily-bar strategies' 00:15 entries by ~0.8 pip extra; S001's mean loss is -2.3 pips/trade so this cannot flip its sign.
- **Swaps ignored** (S001, S011, S013, S014, S016, S020 hold overnight) - could be positive or negative per side.
- **No portfolio accounting**: drawdown and daily-loss are computed per strategy, not for several strategies running in one account (not needed while none qualifies).
- **t-stats treat trades as independent** (overlapping/correlated pairs): too optimistic. p_adj uses Bonferroni on 89 variants (conservative given 11 clusters, but ignoring dependence).
- **Selection hygiene**: 2024 is visible in the ledger for every variant; selected variant came from 2023 only. A first look at 2024 numbers informed my narrative, so 2024 is not an untouched test.
- **Causality test first run (4 cuts) had a control with no power** (LEAK_NEXT_BAR undetected because cuts missed the leaky slots). I fixed the *test*, not any strategy; the 4-cut result is preserved in audit/causality_poison_test_run1_4cuts.md and the 12-cut re-run is reported.

## 4. Complete results
`COMPLETE_RESULTS.csv`: every strategy x every variant x (ALL + 4 pairs) = 445 rows, with 2023/2024 P&L, trades, win rate, profit factor, max drawdown, 1.5x and 2x cost P&L, evidence class/confidence and exact reason. Reproduced from source: audit/reproducibility_check.txt.

## 5. Funded-account feasibility (audit/FEASIBILITY.csv)
No "previously frozen risk constraints" exist in this workspace beyond CHALLENGE.md (0.01-lot equivalent, $5,000 balance, no lot/notional scaling, mandatory stops, no martingale/grid/averaging). Those were retained unchanged. FundedNext limits (4% daily, 8% max, 8%/4% targets) are **provisional secondary-source numbers**, flagged unverified. Results: worst single-trade loss <=0.30% of balance (stops up to ~70 pips x $0.10); worst standalone day -1.18% (S018); max standalone drawdown 15.9% (S004) breaches the 8% max-loss limit; S001 (11.1%) and S017 (10.1%) also breach it; others pass. Minimum lot (0.01) is not a binding constraint - it is the lot size used. Cost as % of the median target ranges 1.5% (daily trend, wide targets) to 36% (S010 - gap fade with small targets); cost >10% of target (S002, S003, S004, S006, S010, S017) makes a strategy structurally hard even before checking edge.

## 6. Data gaps
DATA_REQUIREMENTS.md. 

## 7. What I would not claim
Any positive-looking result (S010 +$31 over two years from 176 trades; S013 v02; S018 +$2.42; S007 +$3.54) is indistinguishable from noise and fails 1.5x costs where tested.
