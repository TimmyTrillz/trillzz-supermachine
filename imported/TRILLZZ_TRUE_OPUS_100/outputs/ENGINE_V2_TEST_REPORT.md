# Engine v2 test report

Date: 2026-11-20. Model: claude-opus-5-5. Engine: `src/fxlab/engine_v2.py` (v2.0, SHA256 `d62d8627...`).
v1 (`src/fxlab/engine.py`, SHA256 `836e760b...`) is unchanged, and a byte-identical copy is kept as
`engine_v1_frozen.py`. Batch-1 outputs are untouched: all 76 hashes in CHECKPOINT_BATCH1_SHA256.txt verified before
v2 work began, and all batch-1 preregistered source hashes still verify.

## Test suite
`python -m pytest -q tests -p no:cacheprovider` gives **18 passed** (5 v1 tests + 13 v2 tests). Every v2 expected value
is hand-calculated in the test comments.

| # | Scenario | Hand-calculated expectation | Result |
|---|---|---|---|
| 1 | Signal timing | Fill at the NEXT bar open (1.10300 + 1.0 pip = 1.10310), not the signal close 1.10500; time exit gives -1.0 pip net, 0.0 gross | PASS |
| 2 | BUY stop gap | Open 1.09800 gaps through stop 1.09910; exit at the open minus 0.5 pip slip = 1.09795; P&L -21.5 pips, gross -20.0 | PASS |
| 3 | SELL target gap | Bid open 1.09850, so ask 1.09860 is past target 1.09900; exit 1.09860 gives +14.0 pips, gross +15.0 | PASS |
| 4 | Spread + commission | Flat market, 1.2-pip spread, $0.07: P&L -1.2 pips, -$0.19, net -1.9 pip-equivalent | PASS |
| 5 | SELL pays spread on exit | Flat market, 1.6-pip spread: -1.6 pips | PASS |
| 6 | Rollover x2 and recorded-spread max | 23:00 bar: 1.0 x 2 = 2.0 pips; recorded 30 points = 3.0 pips wins | PASS |
| 7 | Same-bar stop and target | Stop assumed first, minus 0.3 slip: -10.3 pips | PASS |
| 8 | Stale quotes | O=H=L=C with tick volume <= 3 on the signal bar or fill bar is rejected; flat but active (tv 50) is accepted | PASS |
| 9 | Missing candles (outage) | 10:30 -> 14:00 hole: forced GAP_EXIT at the last close before the hole (+1.0 pip); a signal before the hole is rejected | PASS |
| 10 | Weekend vs hole | Fri 23:45 -> Mon 00:00 is normal; 2024-07-02 11:45 -> 07-03 00:00 is a hole | PASS |
| 11 | Position overlap | Signals at bars 3 and 5 during an open trade (exit bar 5) are rejected and counted; bar 6 accepted | PASS |
| 12 | Floating drawdown and day boundary | Day 1 MTM -31 pips - $0.07 = -$3.17; day 2 exit +$1.83 total, booked +$5.00; max DD $3.17 | PASS |
| 13 | Account-level risk | 2 concurrent trades, open stop risk (20+30) x $0.10 = $5.00; funded lot for 0.5% = $25 / (30 x $10) = 0.08 | PASS |
| v1 | No-lookahead truncation | Data cut 2024-06-12 13:07; all strategies (batch 1 + S011-S013 via EXTRA_STRATS) produce identical pre-cut signals | PASS |

## 2024-07-02 shared outage: explicit handling
- All four pairs: the last bar is 2024-07-02 11:45 and the next is 2024-07-03 00:00 (12h15m). Christmas closures look
  the same. v2 classifies any intraweek gap over 60 minutes as a DATA_HOLE.
- Open trades are force-closed at the last close before the hole (`GAP_EXIT`), and fills after a hole are refused.
  Effect on frozen batch-1 signals: 25 GAP_EXITs across S001/S005/S007/S008/S009 (S001: 13). Re-simulated net
  changes are in the table below.

## Broker timezone verification
Full table: `outputs/v2/TIMEZONE_VERIFICATION.md`. FOMC statement (14:00 ET) reaction bars on the 16 statement days
from the Fed calendar:
- **H_EU (UTC+2/+3 on EU DST rules) matches 15/16.** H_NY (US-DST "NY close") matches 12/16, and H_FIX2 (fixed UTC+2)
  7/16.
- The three discriminating DST-mismatch meetings (2023-03-22, 2023-11-01, 2024-03-20) all react at broker 20:00, as
  H_EU predicts; H_NY predicts 21:00. The one non-match (2024-01-31, 22:00) is the press-conference reaction.
- Combined with the payroll evidence (14:30 instead of 15:30 in early November), this is strong internal evidence.
- **Label: SUPPORTED BY DATA, NOT VERIFIED BY BROKER DOCUMENTATION** (the broker is unidentified). The 2:00pm ET
  statement time is general knowledge, not stated on the fetched Fed page.

## S003 cost reconciliation (units audit)
Full detail: `outputs/v2/S003_COST_RECONCILIATION.md`.
- Gross 1738.7 pips (+0.839 per trade) minus spread 2693.6, entry slippage 207.2, stop slippage 10.8, and a 10.4-pip
  path effect gives BASE -1183.3 pips. Then -1183.3 x $0.10 - $145.04 commission = **-$263.37, exactly the recorded
  batch-1 figure**.
- The per-trade identity holds to 0.000000 pips on the 2,003 trades with identical time-exit paths.
- **Unit inconsistency found (v1):** `avg_pips` and `t_stat` excluded commission, while `net_usd` and profit factor
  included it, so pip expectancy looked 0.7 pips per trade better than dollar expectancy. No P&L figure was wrong. v1
  reports are left unchanged; v2 reports `gross_pips`, `pnl_pips` (after spread and slippage) and
  `net_pips_incl_comm` separately. All-in cost is about 2.11 pips per trade against a gross edge of 0.84.

## Frozen batch-1 signals under v2 (information only; v1 decisions stand)
| ID | Trades | v1 net $ (23+24) | v2 2023 $ | v2 2024 $ | v2 net $ | v2 gross exp. (pips) | v2 net exp. incl. comm (pips) | v2 GAP_EXITs |
|---|---|---|---|---|---|---|---|---|
| S001 | 363 | -269.73 | -143.41 | -93.40 | -236.81 | -4.26 | -6.52 | 13 |
| S002 | 598 | -177.06 | -78.89 | -98.17 | -177.06 | -0.87 | -2.96 | 0 |
| S003 | 2072 | -263.37 | -66.94 | -196.43 | -263.37 | +0.83 | -1.27 | 0 |
| S005 | 913 | -125.25 | -39.20 | -78.16 | -117.36 | +0.91 | -1.29 | 2 |
| S006 | 2504 | -531.91 | -268.26 | -263.65 | -531.91 | +0.06 | -2.12 | 0 |
| S007 | 192 | -66.02 | -14.17 | -48.25 | -62.42 | -0.76 | -3.25 | 3 |
| S008 | 122 | +61.32 | +74.68 | -6.89 | +67.79 | +7.78 | +5.56 | 4 |
| S009 | 2074 | -603.54 | -335.23 | -259.44 | -594.67 | -0.75 | -2.87 | 3 |
| S010 | 423 | -93.50 | -57.28 | -36.22 | -93.50 | +0.39 | -2.21 | 0 |

No batch-1 strategy changes verdict under v2. S008 still fails 2024 validation.

## Known limitations that remain
- Bar-based (M15 OHLC): the intrabar path is unknown, so stop-first is assumed. This is not tick-based.
- Costs are hypotheses. Swap/financing is not modelled (no broker swap data).
- Funded-account checks use generic hypothetical limits (5% daily, 10% total), not any firm's rules.
