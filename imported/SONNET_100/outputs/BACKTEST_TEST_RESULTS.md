# BACKTEST TEST RESULTS (quality gate) - all re-runnable

Run from `outputs/code/` with `python -I <script>`. Pure-Python stdlib. Deterministic (poison test uses fixed seeds).

| # | Test | Script | Result |
|---|---|---|---|
| 1 | Engine unit tests, suite 1 (9 tests: next-bar fill, stop-first, short stop on ask, flat-price round-trip costs, hold limit, gap flat, no fill after gap, overlap) | `test_engine.py` -> `ENGINE_TESTS.txt` | 9/9 PASS |
| 2 | Engine unit tests, suite 2 (16 tests, expected values computed by hand in comments: stop gapped through (long and short), target on limit/ask, spread doubling hours, 1.5x and 2x cost arithmetic (2.5 and 4.0 pips), pair-specific spread, hold=1 exit, overlap boundary, per-symbol independence, PF/win accounting, daily-floating drawdown = 3.00 USD, determinism, gap-flat) | `test_engine2.py` -> `audit/engine_tests2.txt` | 16/16 PASS (one initial failure was an arithmetic error in my test, A5: 10 pips = 0.0010 not 0.0001; fixed in the test; engine unchanged) |
| 3 | **Reproducibility**: re-run all 89 variants from source and compare trades and net USD per year with the original TRIAL_LEDGER values | `quality_gate.py` -> `audit/reproducibility_check.txt` | **0 mismatches / 89** |
| 4 | **Future-poisoning causality test**: for each of 12 cut times (mid-session and signal-slot-aligned: 17:45 fix slot, 00:00 daily slot, Monday 00:00, Monday 03:45/07:45, H4 block end 11:45, 23:45), replace *all bars after the cut* with random garbage and require identical signals up to the cut, for **every one of 89 variants** (not just the selected ones) | `audit_causality.py` -> `audit/causality_poison_test.md` | **89/89 PASS (0 non-causal)** |
| 5 | **Leak-injection controls** (power check): two deliberately leaky strategies (reads today's full-day close at 10:00; reads next bar's close) | same | Both **DETECTED** (next-bar leak at 12/12 cuts; same-day leak at 6/12 cuts). The first 4-cut run did NOT detect the next-bar control (the cuts missed its trigger bars): preserved in `audit/causality_poison_test_run1_4cuts.md`; I changed the control and cut set, not any strategy. |
| 6 | Truncation test (batch runner) | `run_batch.py` | identical signals for all selected configs (weaker than #4; superseded) |

## What the tests prove and do not prove
- **Prove (for this code and data):** signals never use bars after the signal bar or incomplete day/H4 aggregates; fills are at the next bar's open; costs, stops, targets, overlap handling and accounting behave as specified, including worst-case gaps; the published numbers are reproducible from source.
- **Do not prove:** that the *assumptions* match a real broker (spreads, slippage, intrabar order of stop vs target, swaps, server timezone/DST). The poison test has a blind spot: a leak that only manifests when no signal occurs at the bar just before a cut (mitigated with 12 cuts incl. slot-aligned ones, not eliminated).
- Detection power of test #4 is demonstrated only on two leak types.

## Item-by-item answers to the audit request
| Item | Status |
|---|---|
| Look-ahead bias | Tested (#4, #5); none found |
| Delayed execution | Next-bar open fills tested (T1, A10); entry never at signal close; skip if next bar not +15 min |
| Future-data contamination | 2022 warm-up only (signals start 2023-01-01); poison test; selection by 2023 only; 2024 visible but not used for selection |
| Missing data | Gaps >15 min after signal skip the trade (counted); flat before >1h gaps (T7, A16); 3 holiday gaps/pair; weakness: holiday gap knowledge |
| Spread | Modelled per pair, x2 at broker hours 23-00 (A6, A9), applied to ask side; historical `spread_points` unused |
| Slippage | 0.1/0.3/0.5 pip per side by scenario; stops also slip; targets do not |
| Commission | $0 base; $0.07 / $0.14 round trip in stress scenarios (A7, A8) |
| Exits | stop / target / time / pre-gap flat; stop-first within bar (T2) |
| Trade overlap | One position per strategy-symbol (T9, A11, A12) |
| Stop-loss gaps | Fill at worse bar open +slip (A1, A2) |
| Portfolio accounting | Per-strategy daily floating equity (A13, A14). **Multi-strategy/account-level accounting is not implemented.** |
