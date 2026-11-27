# Broker specification checklist: AUDUSD, NZDUSD, EURUSD, GBPUSD

Date: 2026-11-21. Model: claude-opus-5-5.

**Machine-readable version:** `outputs/VERIFIED_VS_ASSUMED_COSTS.csv` (per pair × field, all four categories).

**Tool:** `src/fxlab/broker_spec.py` (import and validation) and `src/import_broker_spec.py` (command line).

## Evidence categories (never mixed silently)
| Code | Meaning | Status today |
|---|---|---|
| **A_OFFICIAL** | Official published FundedNext conditions (web pages, read 2026-11-21) | Partial: contract size, leverage, commission amount (basis unclear), triple-swap day (conflicting), server time |
| **B_SERVER** | Actual conditions read from a connected FundedNext trading server | **None.** No account or terminal has been connected |
| **C_THIRD** | Free-trial / third-party demo conditions or third-party quotes | HistData spreads only (third-party quotes, NOT FundedNext). No demo server read |
| **D_ASSUMPTION** | Conservative research assumptions | Complete set (`config/broker_specs/D_conservative_assumptions.csv`) |

**ACTUAL-mode checks use B only.** Missing server facts are never filled with A, C or D values (tested), so every
actual-mode check currently returns **BLOCKED_UNKNOWN**.

## Checklist (identical for all four pairs; fill per pair)
| Field | Where to read it (MT4/MT5: Market Watch → right-click symbol → Specification) | A official | B server | C third-party | D assumption (conservative) | Needed for |
|---|---|---|---|---|---|---|
| Contract size | "Contract size" | 100,000 | ☐ | - | - | all money arithmetic |
| Minimum volume | "Volume min" / "Minimal volume" | not published | ☐ | - | 0.01 | min-lot feasibility |
| Volume step | "Volume step" | not published | ☐ | - | 0.01 | sizing |
| Maximum volume | "Volume max" | "no fixed maximum" | ☐ | - | - | (optional) |
| Digits / tick size | "Digits", "Tick size" | not published | ☐ | - | 5 / 0.00001 | pip conversion |
| Tick value | "Tick value" (USD per tick per lot) | not published | ☐ | - | 1.0 | consistency check (contract × tick) |
| Typical spread | Market Watch spread at fixed UTC times, **without trading** (record 08:00, 13:00, 21:30 UTC on 5 days) | "raw from 0.0" (no numbers) | ☐ | EUR 0.3, GBP 0.8, AUD 1.0, NZD 1.1 (HistData) | EUR 1.0, GBP 1.4, AUD 1.2, NZD 1.6 | costs |
| Rollover spread | Same, around 21:00-22:00 UTC | - | ☐ | EUR 0.7, GBP 1.5, AUD 1.9, NZD 1.8 | 2 × typical | costs at rollover |
| Commission | Account trade history after a trade, or the account's commission schedule (owner) | $7 "per side", lot basis unstated | ☐ | - | $7 per lot per side ($0.14 per 0.01 round trip) | costs |
| Swap long / short | "Swap long", "Swap short" | method only (rate differential) | ☐ | - | −0.5 pip/night both sides (scenario S3) | holding cost |
| Swap unit | "Swap type" (points / percent / money) | not published | ☐ | - | pips | holding cost |
| Triple-swap day | "3-days swap" | Wednesday, **conflicting** wording | ☐ | - | Wednesday | holding cost |
| Leverage | Account information / margin calculation | 1:100 | ☐ | - | **1:30** (stress) | margin |
| Margin currency / mode | "Margin currency", "Calculation" | - | ☐ | - | - | margin |
| Stops level / freeze level | "Stops level", "Freeze level" (points) | not published | ☐ | - | 30 points (3 pips) | minimum stop distance |
| Execution / trade mode | "Execution", "Trade" | - | ☐ | - | market / full | order handling |
| Margin call / stop-out | Account / server settings | not published | ☐ | - | 100% / 50% | liquidation risk |
| Server time | Terminal clock vs UTC | GMT+2 / GMT+3 DST | ☐ | - | same | session alignment |
| Slippage | Not a specification field; only observable from real fills | - | (never, without trading) | - | 0.5 pip per side | costs |

## How to capture category B safely (owner action; no trading needed)
1. **Log in to the actual account:** challenge or free trial on the **same FundedNext server and platform** intended for
   use. A FundedNext *free trial* counts as **C_THIRD** unless FundedNext states its server conditions equal the paid
   account's.
2. **Open the Specification window** for each pair and take a screenshot. Copy the text into a `.txt` file.
3. **Import:**
   `python -I src/import_broker_spec.py mt-text spec_EURUSD.txt --symbol EURUSD --category B_SERVER --source "<server, account id, screenshot file>" --captured <UTC time> --out config/broker_specs/B_actual_server_EURUSD.csv`
   Or transcribe into the CSV template `config/broker_specs/B_actual_server_TEMPLATE.csv`.
4. **Re-run** `python -I src/execution_readiness_report.py config/broker_specs/B_actual_server_*.csv`. Actual-mode
   checks then compute instead of reporting BLOCKED_UNKNOWN. Conflicts with category A are listed, never auto-resolved.

**Do not place a trade to discover costs.** No live trading is authorised.

## Precise remaining blockers to future strategy testing
1. **No category B facts.** Without them every actual-mode execution check is BLOCKED_UNKNOWN: minimum volume and step,
   stops level, swap long/short with unit and triple day, commission basis, leverage, stop-out.
2. **Commission lot basis.** $0.07 vs $0.14 per 0.01-lot round trip is the largest single cost uncertainty
   (about $660 over 2023-24 on the frozen strategies).
3. **Actual swaps.** They decide whether any multi-day hold is viable (scenario S3 alone exceeds $12.50 after about
   8 months).
4. **Platform and region.** If the owner is a US client, only Match-Trader is available, and **no EA is allowed there**.
   An automated strategy would then be impossible on this account.
5. **Account-rule conflicts** #1 (5 vs 2 minimum days) and #2 (equity vs balance floor) need the owner's account facts.
6. **The research evidence itself.** No strategy has passed: S011 and S019 are RESEARCH ONLY; S004, H1 and value are
   blocked. Execution readiness removes cost uncertainty, but it does not create an edge.
7. **P0 notional.** P0 ($1,000) admits only a single 0.01-lot AUDUSD or NZDUSD position. EURUSD and GBPUSD at the
   minimum lot exceed it.
