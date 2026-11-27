# ENGINE V2 DELTA (engine_v2.py, version 2.0.0)

`outputs/code/engine.py` (v1) and every v1 result (TRIAL_LEDGER original 181 lines, signals, trades, reports) are **unchanged**; v2 lives in `outputs/code/engine_v2.py` and is used only for new work (S034+) and for the comparison below. A byte-level snapshot (194 files + SHA-256 list) was taken before any change: `snapshots/pre_v2_20261119/` and `snapshots/pre_v2_20261119.sha256`; after this phase all 193 non-ledger files verify identical and the ledger differs only by 2 appended rows.

## Defects corrected

| # | v1 defect | v2 behaviour | Evidence |
|---|---|---|---|
| D1 | After the entry bar, a bar opening beyond the stop was filled at the stop level (optimistic). | Fill at the bar open (adverse gap; SELL uses ask open); entry-bar gaps flagged `stop_gap_entry`. | tests D1 (BUY, SELL, entry-bar) |
| D2 | Favourable gaps beyond a target were ignored (filled at target). | Fill at the better open (`target_gap`). | tests D2 (BUY, SELL) |
| D3 | Daily floating equity used the bid open as entry reference, omitting entry spread/slippage and ignoring side-correct marking. | Marks use actual entry fill; longs marked at bid, shorts at ask; commission accrued while open. | test D3: v2 equity -0.14 vs v1 shows no entry cost |
| D4 | No swap hook. | `swap` parameter (pips/night per side), default 0 = **still NOT modelled** (no rate/swap data). | test D4 |
| D5 | Trade records lacked fills. | `entry_px`, `exit_px`, reason incl. gap types, engine tag. | code |

Unchanged on purpose (so differences are attributable): next-bar-open fills, spread model, commission, stress scenario, same-bar stop-first, flatten before >60 min gaps. **Not fixed / still unmodelled:** swap and carry, intrabar path, news-time spread widening, broker stop-level and requote rules, DST mapping of broker clock, slippage on stops beyond the stress hypothesis.

## Regression tests
`outputs/code/tests_v2.py` -> `ENGINE_V2_TESTS.md`: **29/29 PASS; failures: none.** (29 checks): 16 same-as-v1 equivalences (8 scenarios x base/stress), D1/D2 gap fills, entry-bar gap, gap-flat, time-exit index, D3 accounting, D4 hook, and a differential run on all 30 selected signal files x 2 scenarios.

## v1 -> v2 on all 30 selected signal files (38,206 trades per scenario)
| Scenario | gap fills in v2 | trades whose result changed | total net v1 | total net v2 | change |
|---|---|---|---|---|---|
| base | 141 | 130 | $-6089.61 | $-6100.22 | $-10.61 |
| stress | 142 | 135 | $-10573.61 | $-10594.76 | $-21.15 |

Every changed trade is attributable to a gap fill (test DIFF); no other trade differs. The effect is small (~0.2% of total losses) and does not flip any strategy's yearly sign (see the earlier gap sensitivity). Per-strategy figures: `ENGINE_V2_TESTS.md` (differential table).
