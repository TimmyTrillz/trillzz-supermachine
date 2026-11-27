# Clock-defect regression report (engine v4)

Date: 2026-11-20. Model: claude-opus-5-5. Reported by the independent referee; reproduced and corrected here.
Nothing earlier was overwritten: engines v1-v3, all batch outputs, S011 frozen inputs and earlier audit files are
unchanged.

## 1. The defect, reproduced
- On **2024-03-20** the broker **05:00** M15 candle is missing on **all four pairs** (95 bars that day instead of 96).
  Verified in `DATA/*_M15_BID_DEV_ONLY.csv`: 04:45 and 05:15 exist, 05:00 does not.
- Frozen S011 sets `max_hold_bars = 76` for that date: 01:00 to 20:00 broker = 14:00 ET, in a DST-mismatch week.
  Engines v1-v3 located the exit by **counting available candles** (`exit = entry_index + 76 - 1`). With one candle
  missing, the count ended at the bar opening 20:00, so all four positions closed at **20:15 broker = 14:15 New York,
  15 minutes after the FOMC statement**, carrying post-announcement exposure the strategy was designed to avoid.
- **My earlier audit missed this, and contradicted its own ledger.** S011_COMPLETE_EVENT_LEDGER.csv (v3 audit) shows
  `exit_new_york = 2024-03-20 14:15` for those four rows, while S011_EXECUTION_CORRECTION.md and
  S011_FINAL_INDEPENDENT_READINESS.md said no S011 trade touched missing data and that every exit was at 14:00 ET.
  Both statements were wrong. Cause: the v2/v3 "data hole" rule only recognised gaps longer than 60 minutes, so a
  single missing candle was invisible to it, and I did not cross-check the exit-time column.
- Scope across the data: 372-391 missing weekday 15-minute slots per pair in 2023-24, mostly holiday closures and
  the 2024-07-02 outage. Isolated single-candle gaps: 2023-01-02 08:15 (AUD, NZD), 2023-01-02 08:45 (NZD),
  2023-08-31 17:15 (all four), 2024-03-20 05:00 (all four).

## 2. Engine v4: clock-based exits (`src/fxlab/engine_v4.py`)
| Rule | What it does |
|---|---|
| C1 | The exit deadline is a **clock time**: the scheduled entry (signal bar open + 15 min) advanced by `max_hold` regular market slots (Mon 00:00-Fri 23:45 broker; holiday and outage slots count; weekends do not). An explicit event deadline (`exit_at`) overrides it. For S011 that is the FOMC statement time from the public calendar, computed by the unchanged frozen module function, and asserted equal to the clock rule for all 64 signals. |
| C2 | Exit at the **close of the bar ending exactly at the deadline**. If that bar is missing, the pre-deadline price is unobservable, so exit at the **open of the first bar at or after the deadline** (`TIME_LATE_MISSING_BAR`). Never at an earlier bar's close. |
| C3 | Entry at the open of the first printed bar after the signal bar (`entry_late` if delayed). No pre-gap price. |
| C4 | Stops and targets only on printed bars before the deadline; gap-through fills at the open; stop first on ambiguous bars. |
| C5 | Only information available at decision time can reject a trade (stale signal bar). |
| C6 | No bar at or after the deadline before the end of data: `UNRESOLVED_END_OF_DATA`. |

The referee interface's `max_hold_bars` is now read as **15-minute market-clock slots**, not printed candles.
`outputs/v4/signals/S###.csv` repeats every frozen signal with an added `exit_deadline_broker` column, so the
intended exit time is unambiguous.

## 3. Tests
`python -m pytest -q tests -p no:cacheprovider` gives **35 passed** (v1 5, v2 13, v3 5, v4 12). New v4 tests:
| Test | Hand-calculated expectation |
|---|---|
| Market-slot clock | Fri 23:00 + 8 slots = Mon 01:00; 2024-03-20 01:00 + 76 slots = 20:00 (S011 mismatch week) |
| S011 defect shape | Missing candle mid-window: exit at the close of the bar ending at the deadline (1.10050), not one bar later |
| Missing candle at **every** position 1-5 of the window (parametrised) | Positions 1-4: exit exactly at the deadline. Position 1 (entry bar): fill at the next printed open, `entry_late`. **Position 5 (immediately before the event):** exit at the first observable open at/after the deadline (1.10060), never the earlier close (1.10040) |
| Two missing candles before the event | Late exit at the first observable open |
| Explicit event deadline | Overrides max_hold (exit 1.10040 at 02:00) |
| Stop gap after a missing candle | STOP_GAP at the printed open 1.09800 (-22.0 pips) |
| SELL late exit | Pays the spread at the observed open: -6.0 pips |
| End of data | UNRESOLVED_END_OF_DATA |

## 4. Regression: all 12 frozen primaries, engines v1 to v4
Full tables: `outputs/v4/REGRESSION_SUMMARY.csv` (every strategy x engine x cost model) and
`outputs/v4/REGRESSION_CHANGED_TRADES.csv` (**every** trade that differs between v3 and v4 in any cost model: 185
rows, with v1/v2/v3/v4 exit bar, reason and P&L, the v4 deadline and the cause). v1 and v2 totals were recomputed from
the frozen engines and asserted equal to the recorded batch JSONs before comparison.

| ID | v1 BASE $ | v2 BASE $ | v3 BASE $ | **v4 BASE $** | v4 2023 / 2024 $ | BASE trades changed v3->v4 | Cause |
|---|---|---|---|---|---|---|---|
| S001 | -269.73 | -236.81 | -269.73 | **-265.82** | -145.26 / -120.56 | 30 | 29 early clock exits (holidays inside 5-day holds), 1 late exit |
| S002 | -177.06 | -177.06 | -177.06 | **-177.06** | -78.89 / -98.17 | 0 | |
| S003 | -263.37 | -263.37 | -263.37 | **-263.37** | -66.94 / -196.43 | 0 | |
| S005 | -125.25 | -117.36 | -125.25 | **-124.46** | -38.41 / -86.05 | 3 | early clock exits |
| S006 | -531.91 | -531.91 | -531.91 | **-532.02** | -268.26 / -263.76 | 1 | late exit (deadline bar = 2024-03-20 05:00) |
| S007 | -66.02 | -62.42 | -66.02 | **-62.10** | -12.29 / -49.81 | 5 | early clock exits |
| S008 | +61.32 | +67.79 | +61.32 | **+60.07** | +70.78 / -10.71 | 14 | 13 early, 1 late |
| S009 | -603.54 | -594.67 | -603.54 | **-601.10** | -334.84 / -266.26 | 4 | 2 early, 2 late (Christmas, 2024-07-02 outage) |
| S010 | -93.50 | -93.50 | -93.50 | **-93.50** | -57.28 / -36.22 | 0 | |
| **S011** | +127.11 | +127.11 | +127.11 | **+122.60** | +49.50 / +73.10 | **4** | the 2024-03-20 exits move from 14:15 to 14:00 ET |
| S012 | +2.22 | +2.22 | +2.22 | **+2.22** | +46.23 / -44.01 | 0 | |
| S013 | -19.62 | -19.62 | -19.62 | **-19.62** | -2.16 / -17.46 | 0 | |

(For S012 and S013, the recorded batch-2 figures came from v2, and v1 to v4 agree.)

**Decisions:** re-applying the pre-registered primary gates (2023 > 0; 2024 > 0 with PF > 1.05; STRESS > 0) to v4
changes nothing:
- S008 still fails 2024 (-$10.71).
- S012 still fails 2024.
- Every REJECT_DEV strategy still has 2023 <= 0.
- S011's v4 BASE and STRESS ($114.79) remain positive in both years, so its pre-registered status is unchanged.
  Its **readiness verdict remains RESEARCH ONLY** (outputs/v4/S011_CORRECTED_RESULTS.md).

## 5. Causal-fill guarantees after v4
- No exit uses a pre-gap price because a gap later occurred (v3 H1, kept).
- No time exit uses a price from before the exit order time: a missing deadline bar gives a late fill at the first
  observable open (C2).
- No trade is rejected using information that appears after the decision (v3 H5, kept).
- No time exit depends on how many candles happened to print (C1).
