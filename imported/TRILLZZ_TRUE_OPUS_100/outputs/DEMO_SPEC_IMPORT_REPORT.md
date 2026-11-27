# Owner MT5 demo specification import (category C_OWNER_DEMO)

Date: 2026-11-24. Model: claude-opus-5-5.

**Source:** `DEMO_SPECIFICATIONS.json` (sha256 `6db17477…`), transcribed from 15 iPhone MT5 screenshots dated
2026-11-21 (IMG_4180-4194; hashes in `outputs/er2/demo_import_report.json`).

**This is demo-server evidence, NOT FundedNext.** FundedNext server facts (B) remain UNKNOWN, by design: no FundedNext
account exists.

## 1. Screenshot validation
Every value in the JSON was compared with the screenshots, one image at a time.

| Pair | Screens | Result |
|---|---|---|
| EURUSD | IMG_4180-4183 | All fields match |
| AUDUSD | IMG_4184-4186 | All fields match. The first-tier margin is not visible |
| GBPUSD | IMG_4187-4190 | All fields match |
| NZDUSD | IMG_4191-4194 | All fields match. Filling reads "Fill or Kill, Immediate or…" (truncated), recorded as FOK and IOC |

Also seen but not imported:
- Expiration: EURUSD "All"; others "GTC, Today, Specified".
- Margin tiers in a "gbp / lot" display (three bands per symbol). **Amounts not reproduced here (redacted 2026-11-24):**
  margins in account currency encode present-day conversion rates. See the owner's own README for the screenshots.

The GBP display is consistent with 1:100 in the first band, but it is **not** treated as proof of account leverage or
deposit currency (your instruction).

## 2. What was imported
**Command:** `python -I src/import_demo_specs_json.py` → `config/broker_specs_v2/C_owner_demo_screenshots_20261121.csv`
(81 records).

| Field | EURUSD | AUDUSD | GBPUSD | NZDUSD |
|---|---|---|---|---|
| Contract size / digits | 100,000 / 5 | 100,000 / 5 | 100,000 / 5 | 100,000 / 5 |
| Min / step / max lots | 0.01 / 0.01 / 500 | same | same | same |
| Stops level | 0 points | 0 | 0 | 0 |
| Execution / trade | market / full | same | same | same |
| Filling | FOK | FOK | FOK | FOK, IOC |
| Swap long / short (**points**) | −0.7 / −1.0 | +6.3 / −14.8 | −0.2 / −2.2 | +2.8 / −6.7 |
| Same in pips (10 points = 1 pip) | −0.07 / −0.10 | +0.63 / −1.48 | −0.02 / −0.22 | +0.28 / −0.67 |
| USD per 0.01 lot per normal night | −$0.007 / −$0.010 | +$0.063 / −$0.148 | −$0.002 / −$0.022 | +$0.028 / −$0.067 |
| Weekday multipliers | Mon 1, Tue 1, **Wed 3**, Thu 1, Fri 1 | same | same | same |

- **Demo status:** recorded from your statement, because the screenshots don't show the account type.
- **Recomputed checks:** the JSON's derived numbers (swap USD, pip value, point size) were recomputed by
  `fxlab/demo_execution.py`. **All match.**

## 3. Not imported (not established by the screenshots, and not invented)
- Server name and deposit currency.
- **Account leverage.**
- **Commission.**
- Live, typical and rollover spreads; slippage.
- Tick value in account currency.
- Margin-call and stop-out levels; freeze level; server UTC offset.

## 4. Readiness after import
| View | Status |
|---|---|
| FundedNext actual (B) | BLOCKED_NOT_AVAILABLE. Expected; **not a research blocker** |
| Owner demo (C) | **PARTIAL.** Known: lot limits, stops level, swaps with Wednesday ×3, filling. Unknown: spreads, commission, leverage |
| Research (conservative) | READY. Demo values are used where they are **worse** than the assumptions (e.g. AUDUSD short swap −1.48 pip/night); demo **credits** (AUDUSD long +0.63) are not assumed |

**Differences from earlier assumptions:**
- Demo stops level is 0 (assumed 3 pips).
- Demo swaps are asymmetric: credits on AUD/NZD longs; charges up to −1.48 pip/night on AUDUSD shorts (assumed −0.5
  both sides).
- These are demo observations. They are **not** verified FundedNext costs.

## 5. Validation run (read-only)
- **Tests:** 171 passed, 5 expected failures. New:
  - `tests/test_demo_import_v2.py` (13): point↔pip, swap→USD, Wednesday ×3, FOK/IOC, no invented
    commission/leverage, demo never used as FundedNext, guards and aliases, evidence hashes, prior strategy files
    unchanged, and an import of a file in the exact SpecExport layout (synthetic values).
  - `tests/test_mql5_readonly.py` (4): no order, network or credential calls in any MQL5 file; demo-only exporters; hard
    2024-12-31 history cutoff; Python reproduces all 53 risk-controller vectors.
- **MQL5:** all four scripts compile with the local MetaEditor: **0 errors, 0 warnings** (`mql5/*.compile.log`). They
  have **not been run** on the terminal.

## 6. What the $5,000 demo can now do (no FundedNext purchase needed)
1. **Run `TRILLZZ_RiskTests`** on the demo to confirm MQL5 matches the Python risk controller (53 cases). No orders.
2. **Run `TRILLZZ_SpecExport`** to fill the remaining specification gaps automatically: server name, leverage, tick
   value, margin levels and server offset. Commission stays UNKNOWN unless you trade.
3. **Run `TRILLZZ_AccountReport`** if the demo has past deals, to measure the demo commission actually charged.
4. **With your approval:** `TRILLZZ_HistoryExport` exports the demo server's M15 bid history plus per-bar spreads,
   hard-capped at 2024-12-31. That gives about 15 years for research, instead of 2.

**What this changes, and what it doesn't:** none of this proves profitability. The central task is unchanged: no
strategy has yet shown credible positive expectancy after costs.
