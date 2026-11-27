# S011 execution correction: outage handling (engine v3)

Date: 2026-11-20. Model: claude-opus-5-5. Code: `src/fxlab/engine_v3.py` (v3.0). Tests: `tests/test_engine_v3.py`;
the full suite passes **23/23** (v1 5, v2 13, v3 5). v1 and v2 code and every output they produced are unchanged.
S011 frozen inputs are copied with hashes to `outputs/s011_audit/frozen_inputs/FROZEN_SHA256.txt`, and the signal
file hash (`205fcdf3...`) is asserted by the audit script before any computation.

## What was wrong in v2
v2 (batch 2) handled an intraweek data hole such as the shared **2024-07-02 11:45 -> 2024-07-03 00:00** outage by
closing any open trade at the **close of the last bar before the hole** (`GAP_EXIT`). At 11:59 nobody could know an
outage was about to begin, so this fill used information that only exists afterwards: a retrospective fill at a
pre-gap price. v2 also rejected trades whose **fill bar** later turned out to be "stale", which is likewise only
knowable after the fill bar prints.

## v3 rules (causal)
| Rule | Treatment |
|---|---|
| H1 | No exit is ever made at a pre-gap price because a gap follows. Open positions stay open into the hole. |
| H2 | The first observable price after a hole is the next bar's OPEN. Stop/target are checked there gap-through style: STOP_GAP fills at the open minus stop slippage, TARGET_GAP at the open. |
| H3 | `BAR_COUNT` (default, referee-like): max_hold counts existing bars. `CONSERVATIVE`: any position still open at the first post-hole bar is closed at that OPEN minus an extra 1.0 pip (`GAP_FIRST_AVAILABLE`). |
| H4 | A signal just before a hole fills at the first post-hole open (flag `entry_after_gap`). It is neither rejected (that would need foreknowledge) nor filled at a pre-gap price. CONSERVATIVE adds 1.0 pip to such fills. |
| H5 | Stale SIGNAL bars are still rejected (knowable at decision time). The stale FILL-bar rejection is removed. |
| H6 | A trade open at the end of the data is closed at the last close and flagged `UNRESOLVED_END_OF_DATA`. |

Hand-calculated tests (all pass):
- Reopen below the stop gives STOP_GAP at 1.09695 = -31.5 pips. v2 would have shown +1.0 pip at the pre-gap close.
- A BAR_COUNT hold through the gap gives a TIME exit at -1.0 pip.
- CONSERVATIVE closes at the first available open (+3.0 net, +5.0 gross).
- A signal before a hole fills at the reopen (1.10510).
- A stale fill bar is accepted; a stale signal bar is rejected.

## Effect on S011
**None.** S011 trades run from broker 01:00 to 20:00 or 21:00 on 16 Tue/Wed/Thu FOMC days. No S011 trade:
- enters after a hole or crosses one (`gap_treatment = none` on all 64 ledger rows),
- has a stale fill bar,
- crosses the broker 00:00 rollover, so swap = $0.00 on every trade (it is shown explicitly in the ledger rather than
  assumed).

v2 and v3 produce **identical** S011 trades: same entries, exits and P&L to the cent (+$127.11 BASE). CONSERVATIVE gap
treatment is also identical (S011_ROBUSTNESS_RESULTS.csv).

## Effect on every other frozen primary (information only; decisions unchanged)
Source: `outputs/s011_audit/v3_reeval_all_primaries.txt`.

| ID | v2 net $ | v3 net $ | Diff $ | Trades changed |
|---|---|---|---|---|
| S001 | -236.81 | -269.73 | -32.92 | 13 |
| S005 | -117.36 | -125.25 | -7.89 | 2 |
| S007 | -62.42 | -66.02 | -3.60 | 3 |
| S008 | +67.79 | +61.32 | -6.47 | 4 |
| S009 | -594.67 | -603.54 | -8.87 | 3 |
| S002, S003, S006, S010, S011, S012, S013 | unchanged | unchanged | 0.00 | 0 |

The v2 outage exits were **systematically favourable**: in total they flattered results by $59.75. That is the
signature of a retrospective fill: exiting just before an unpredictable discontinuity avoids its risk for free. The v3
figures equal the original batch-1 (v1) figures exactly, because v1 held through holes and filled at the reopen. No
accept/reject decision changes. The batch-2 v2 information-only re-evaluation tables are preserved as written; this
document supersedes them for interpretation.
