# ENGINE V2 TESTS

engine_v2 2.0.0. **29/29 PASS; failures: none.**

| Test | Result | Detail |
|---|---|---|
| R-same flat BUY time exit [base]: v2 == v1 (no gap involved) | PASS | time -0.700 vs time -0.700 |
| R-same flat BUY time exit [stress]: v2 == v1 (no gap involved) | PASS | time -1.650 vs time -1.650 |
| R-same flat SELL time exit [base]: v2 == v1 (no gap involved) | PASS | time -0.700 vs time -0.700 |
| R-same flat SELL time exit [stress]: v2 == v1 (no gap involved) | PASS | time -1.650 vs time -1.650 |
| R-same BUY target [base]: v2 == v1 (no gap involved) | PASS | target 10.000 vs target 10.000 |
| R-same BUY target [stress]: v2 == v1 (no gap involved) | PASS | target 9.700 vs target 9.700 |
| R-same BUY stop [base]: v2 == v1 (no gap involved) | PASS | stop -10.000 vs stop -10.000 |
| R-same BUY stop [stress]: v2 == v1 (no gap involved) | PASS | stop -10.300 vs stop -10.300 |
| R-same same-bar both [base]: v2 == v1 (no gap involved) | PASS | stop -10.000 vs stop -10.000 |
| R-same same-bar both [stress]: v2 == v1 (no gap involved) | PASS | stop -10.300 vs stop -10.300 |
| R-same SELL stop on ask [base]: v2 == v1 (no gap involved) | PASS | stop -10.000 vs stop -10.000 |
| R-same SELL stop on ask [stress]: v2 == v1 (no gap involved) | PASS | stop -10.300 vs stop -10.300 |
| R-same SELL target on ask [base]: v2 == v1 (no gap involved) | PASS | target 10.000 vs target 10.000 |
| R-same SELL target on ask [stress]: v2 == v1 (no gap involved) | PASS | time -1.650 vs time -1.650 |
| R-same SELL no target [base]: v2 == v1 (no gap involved) | PASS | time -0.700 vs time -0.700 |
| R-same SELL no target [stress]: v2 == v1 (no gap involved) | PASS | time -1.650 vs time -1.650 |
| D1 BUY: later-bar open below stop fills at OPEN (v2) | PASS | stop_gap exit=0.995 |
| D1 v1 still fills at stop (regression of known limitation, v1 unchanged) | PASS | stop -10.00 |
| D1 SELL: open above stop fills at ASK open (bid open + spread) | PASS | stop_gap 1.10607 |
| D2 BUY: open above target fills at OPEN (better than target) | PASS | target_gap pips=29.30 |
| D2 SELL: ask open below target fills at ask open | PASS | target_gap pips=29.30 |
| D1 entry-bar gap: stop_gap_entry at open | PASS | stop_gap_entry -0.700 |
| R gap-flat still works | PASS |  |
| R time-exit index e+hold-1 | PASS |  |
| D3 trade held across days: v2 floating at day-end includes entry spread+commission (equity < 5000 by ~0.14) | PASS | v2 equity 4999.86; v1 equity 5000.0 |
| D3 end balance after exit identical in v1 and v2 (realised P&L same) | PASS | 4999.86 vs 4999.86 |
| D4 swap hook default off; non-zero value changes pips by nights*swap | PASS | -0.700 vs -0.200 |
| DIFF every v1->v2 trade difference is attributable to a gap fill (D1/D2) | PASS | unattributed differences=[] of 78486 trades |
| DIFF number of v1 outputs == v2 outputs | PASS |  |

## Differential run, v1 vs v2 on the 30 selected signal files

| ID | scenario | trades | gap fills (v2) | trades whose result differs | net $ v1 | net $ v2 |
|---|---|---|---|---|---|---|
| S001 | base | 649 | 0 | 0 | -94.16 | -94.16 |
| S001 | stress | 649 | 1 | 1 | -168.35 | -168.37 |
| S002 | base | 2590 | 6 | 4 | -376.99 | -375.52 |
| S002 | stress | 2590 | 5 | 5 | -642.46 | -640.78 |
| S003 | base | 1351 | 1 | 1 | -221.13 | -221.18 |
| S003 | stress | 1351 | 1 | 1 | -389.11 | -389.26 |
| S004 | base | 1804 | 5 | 5 | -469.83 | -471.72 |
| S004 | stress | 1804 | 5 | 5 | -696.34 | -699.99 |
| S005 | base | 537 | 4 | 4 | -76.68 | -77.13 |
| S005 | stress | 537 | 4 | 4 | -149.89 | -150.65 |
| S006 | base | 3270 | 7 | 6 | -310.07 | -308.74 |
| S006 | stress | 3270 | 5 | 5 | -775.15 | -774.61 |
| S007 | base | 798 | 0 | 0 | -127.98 | -127.98 |
| S007 | stress | 798 | 1 | 1 | -225.12 | -225.11 |
| S008 | base | 1362 | 0 | 0 | -68.5 | -68.5 |
| S008 | stress | 1362 | 0 | 0 | -221.45 | -221.45 |
| S009 | base | 1649 | 9 | 9 | -212.58 | -221.97 |
| S009 | stress | 1649 | 10 | 9 | -397.73 | -407.95 |
| S010 | base | 2083 | 17 | 16 | -436.87 | -438.21 |
| S010 | stress | 2083 | 15 | 14 | -702.79 | -705.29 |
| S011 | base | 1663 | 10 | 9 | -419.02 | -418.68 |
| S011 | stress | 1663 | 10 | 10 | -588.37 | -588.82 |
| S012 | base | 283 | 0 | 0 | 15.55 | 15.55 |
| S012 | stress | 283 | 2 | 2 | -32.42 | -32.36 |
| S013 | base | 192 | 0 | 0 | -16.86 | -16.86 |
| S013 | stress | 192 | 0 | 0 | -38.41 | -38.41 |
| S014 | base | 41 | 0 | 0 | -0.02 | -0.02 |
| S014 | stress | 41 | 0 | 0 | -4.89 | -4.89 |
| S015 | base | 106 | 0 | 0 | -6.45 | -6.45 |
| S015 | stress | 106 | 0 | 0 | -14.91 | -14.91 |
| S016 | base | 3632 | 17 | 17 | -506.07 | -502.12 |
| S016 | stress | 3632 | 16 | 15 | -917.93 | -914.67 |
| S017 | base | 2594 | 25 | 22 | -655.98 | -661.08 |
| S017 | stress | 2594 | 24 | 23 | -954.64 | -961.42 |
| S018 | base | 4133 | 13 | 13 | -695.61 | -694.91 |
| S018 | stress | 4133 | 11 | 11 | -1187.54 | -1187.93 |
| S019 | base | 919 | 2 | 1 | -173.21 | -173.3 |
| S019 | stress | 919 | 1 | 1 | -284.05 | -284.21 |
| S020 | base | 481 | 0 | 0 | -55.45 | -55.45 |
| S020 | stress | 481 | 0 | 0 | -110.37 | -110.37 |
| S021 | base | 878 | 1 | 0 | -87.06 | -87.06 |
| S021 | stress | 878 | 0 | 0 | -185.36 | -185.36 |
| S022 | base | 1443 | 2 | 1 | -256.25 | -256.28 |
| S022 | stress | 1443 | 0 | 0 | -434.94 | -434.94 |
| S023 | base | 125 | 0 | 0 | -56.83 | -56.83 |
| S023 | stress | 125 | 1 | 0 | -70.85 | -70.85 |
| S024 | base | 3028 | 11 | 11 | -695.98 | -697.54 |
| S024 | stress | 3028 | 17 | 16 | -1040.72 | -1042.86 |
| S025 | base | 669 | 7 | 7 | 119.33 | 121.51 |
| S025 | stress | 669 | 8 | 8 | 58.27 | 59.78 |
| S026 | base | 489 | 0 | 0 | -76.46 | -76.46 |
| S026 | stress | 489 | 0 | 0 | -137.14 | -137.14 |
| S027 | base | 43 | 0 | 0 | -13.65 | -13.65 |
| S027 | stress | 43 | 0 | 0 | -18.62 | -18.62 |
| S028 | base | 750 | 1 | 1 | -67.51 | -67.52 |
| S028 | stress | 750 | 2 | 1 | -127.53 | -127.62 |
| S029 | base | 592 | 3 | 3 | -82.1 | -82.77 |
| S029 | stress | 592 | 3 | 3 | -143.86 | -144.76 |
| S030 | base | 52 | 0 | 0 | 34.81 | 34.81 |
| S030 | stress | 52 | 0 | 0 | 29.06 | 29.06 |
| S034 | base | 519 | 0 | 0 | 6.47 | 6.47 |
| S034 | stress | 519 | 0 | 0 | -41.14 | -41.14 |
| S040 | base | 518 | 0 | 0 | 9.27 | 9.27 |
| S040 | stress | 518 | 0 | 0 | -44.99 | -44.99 |