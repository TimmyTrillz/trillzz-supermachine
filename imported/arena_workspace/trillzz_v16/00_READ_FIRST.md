# TRILLZZ v16: broker reality and edge discovery

24 November 2026, claude-opus-5-5. Nothing was traded, purchased or downloaded. No risk setting was changed. The reserved 2018–2022 data and the protected 2025+ data were not read; the H.10 loader stops at 2017-12-31.

## Decision
- **Execution baseline:** DELIVERED and tested (8/8 tests pass).
- **New experiment:** **NOT RUN.** None of the 10 candidates passed the preflight.
- **The binding constraint is statistical power, not ideas.**
  - The strongest genuinely new FX mechanism is K2: the delayed dollar reaction to FOMC-day 2-year-yield news.
  - On 1999–2017 history it needs an effect of about **39 pips** (all 152 scheduled meetings) or **56 pips** (meetings with a large yield move) to be detectable at t = 3.
  - The plausible delayed move is about **5–19 pips**.
  - So it is **underpowered by 2–3×**, even before its two missing inputs are counted.
- **v15 outputs are preserved unchanged.**

## A. Commission uncertainty: both scenarios are kept
| Scenario | Per standard lot per side | 0.01-lot round trip | Basis |
|---|---:|---:|---|
| **C07** | $3.50 | $0.07 | The historical engine assumption |
| **C14** | $7.00 | $0.14 | The official page's "$7 … per side", *if* the $7 is per standard lot |

The official page says "$7 on Forex and Oil" and "Commission charged per side". **It does not state the lot unit.** Neither scenario is broker-confirmed.

**What would settle it, without placing any trade:**
1. **A written FundedNext confirmation** for the exact account, meaning Stellar Lite plus the platform you use. Ask:
   - Is the forex commission $7 per 1.00 standard lot (100,000 units) per side, i.e. $0.07 per side at 0.01 lot?
   - Is it charged on both opening and closing?
2. **The MT5 Symbol Specification** (Market Watch → right-click → Specification) for AUDUSD, NZDUSD, EURUSD, GBPUSD and USDJPY: contract size, volume min/step/max, spread type, swap type and long/short values, 3-day-swap day, margin currency, and stops level.
   - MT5 usually does **not** show commission here.
3. **An existing account statement** (History → Report), if the account already has past deals. The per-deal "Commission" column reveals the basis immediately. No new trade is needed.
4. **Server time vs UTC** from the MT5 Market Watch clock.

## B. Unified execution and sizing interface (`execution/`)
`execspec.py` covers AUDUSD, NZDUSD, EURUSD, GBPUSD and USDJPY:
- pip size, contract size, lot min/step;
- USD pip value (USDJPY converted at the current price) and USD notional (USDJPY: USD units);
- spreads by session;
- commission scenarios C07 and C14;
- hypothetical swaps, with Wednesday triple swap as stated on the official page;
- an itemised round-trip cost;
- per-trade nominal stop risk;
- `max_lots` against the remaining gross-notional headroom.

The frozen `P0` policy ($1,000 / $12.50 / $50 / $150) cannot be changed through arguments. Any alternative must be built explicitly and is auto-labelled NOT_APPROVED.

**Every parameter carries an evidence status** (`execution/evidence_status.json`):

| Parameter | Status |
|---|---|
| Commission | AMBIGUOUS_OFFICIAL |
| Leverage 1:100; Wednesday triple swap | VERIFIED_OFFICIAL |
| Contract size | AMBIGUOUS_OFFICIAL |
| Min lot/step, swap rates, slippage | HYPOTHETICAL |
| 4-pair spreads | OBSERVED_THIRD_PARTY (HistData 2023-24 by session) |
| USDJPY spread | OBSERVED_THIRD_PARTY (2016 sample only) |

`accountsim.py` runs one shared account across symbols:
- floating equity is marked every M15 bar at the adverse extreme;
- shared gross-notional and per-trade risk checks;
- the $50 daily pause and the $150 shutdown are triggered on floating worst-case equity, liquidating at adverse marks;
- stop-first and gap-aware fills, per-side commission, swaps;
- full fill-level logs.

`test_execution.py` covers pip values (including the USDJPY conversion), both commission scenarios, the P0 caps (EURUSD 0.01 refused; USDJPY 0.01 = $1,000 fits only alone), the itemised cost, stop-first, the shared notional cap, a floating-loss pause and triple swap. **All pass.**

**Cost evidence** (`execution/cost_table.csv`, 0.01 lot, median observed third-party spreads, London session):

| Symbol | Notional | Round trip C07 | Round trip C14 | P0 fit |
|---|---:|---:|---:|---|
| AUDUSD | $660 | 1.9 pips | 2.6 pips | 0.01 (stops up to ~110 pips) |
| NZDUSD | $600 | 2.0 | 2.7 | 0.01 |
| EURUSD | $1,080 | 1.2 | 1.9 | **refused (notional)** |
| GBPUSD | $1,270 | 1.7 | 2.4 | **refused (notional)** |
| USDJPY | $1,000 | 1.75 | 2.8 | 0.01, **only with nothing else open** |

These use third-party spreads. The legacy 3.1-pip proxy (1.5-pip spread) is more conservative. Real FundedNext spreads are unknown.

## C/D. Discovery preflight (`discovery/preflight_v16.csv`)
| Candidate | Why it is not run |
|---|---|
| K1 FOMC-cycle even weeks | No FX evidence (the source paper is about equities); FOMC calendar not on disk |
| **K2 Delayed dollar reaction to FOMC yield news** | **MDE 39–56 pips vs plausible 5–19 pips.** Also missing: FOMC dates 1999–2017 and FRED DGS2 1999–2016 (both free, but need approval). The source paper reports the effect only for 2000–2008 |
| K3 Turn-of-month flows | Month-end-flow family, which you excluded |
| K4 12-month momentum | Same mechanism as S001 |
| K5 Day-of-week | No economic mechanism |
| K6 Multi-currency COT | Sibling of D2-12/D2-19; only AUD COT data on disk |
| K7 Non-US central-bank drift | Siblings of S012/D2-11/D2-18; calendars missing; about 60 development events |
| K8 Spread-shock reversal | The liquidity-reversal family is exhausted |
| K9 Options / order flow / funding / surprises | Data is paid or blocked |
| K10 S011 compliant variant | Validation, not discovery. Needs independent (reserved or protected) data, which is a protocol decision |

**The exact constraints that block discovery:**
1. **Power.** Economically grounded FX event mechanisms produce 8–50 independent events a year and 4-day moves with an RMS of about 126 pips (AUD). Effects of 5–20 pips need about 600–2,500 events. That is far more history than the 19-year H.10 development window, and more than any single-currency event calendar provides.
2. **Account economics under P0.** At most one AUDUSD/NZDUSD 0.01 position at a time ($0.10 per pip), or USDJPY 0.01 alone. Even a validated +10 pips net on 100 trades a year earns about $100 a year.
3. **Data.** The mechanisms with the strongest literature (order flow, option positioning, consensus surprises) need data that is paid, blocked, or not on disk.

## Files
- `execution/`: `execspec.py`, `accountsim.py`, `test_execution.py`, `make_cost_table.py`, `cost_table.csv`, `evidence_status.json`.
- `discovery/`: `preflight_v16.py`, `preflight_v16.csv`, `k2_power.json`.
- No trade-level records exist, because no experiment was run.

```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_v16; & $py -I execution\test_execution.py; & $py -I execution\make_cost_table.py; & $py -I discovery\preflight_v16.py
```

Sources: FundedNext CFD Symbols & Conditions (official); Roussanov & Wang, "Following the Fed" (2024 WP; search summary only, not read in full); Federal Reserve IFDP Note 2017-09-22 (search summary); Cieslak, Morse & Vissing-Jorgensen, JF 2019 (equities).
