# CVM live inputs: status and problems (2026-11-26)

## Done
- **Download (owner approved):** 16 FRED series from 2024-12, about 53 KB, in `DATA_EXT/fred_inputs_2025_26/`. They are hashed and read-only.
  - The prompt said "15 series" but named 16; all 16 named series were downloaded.
  - No exchange rates were downloaded.
  - These are used as live inputs only and are never used to evaluate a strategy.
- **Input file built** (`outputs/forward/CVM/cvm_inputs.csv`, 1971-01 to 2026-11) and copied to `MQL5\Files\TRILLZZ_OPUS\forward\CVM\`.
  - The history part is byte-identical to the sealed history file.
  - Every CPI value matches the sealed lag rule: 0 mismatches.
  - No revisions were found between the old and new downloads.

## Implementation note FA1 (disclosed; the sealed forward plan says "rates available at that month-end")
- **The problem:** OECD monthly rates are published 1–2 months late. A live bot therefore can never have the rate for the month just ended.
- **The rule used:** live rows (from 2024-12) use the **latest published rate, carried forward at most 3 months**.
- **Checked before adopting it:** the sealed backtest re-run with rates lagged 1 and 2 months (`cvm_long/diagnostic_rate_lag.json`):

  | Rate lag | 1976–2009 | 2010–2024 | p_RC |
  |---|---|---|---|
  | 0 months (sealed) | +$3,483 | +$917 | 0.0051 |
  | 1 month | +$3,892 | +$935 | 0.0051 |
  | 2 months | +$3,577 | +$1,069 | 0.0051 |

  So the backtest's use of the same-month average rate did not create its result.

## PROBLEM: several series on FRED have stopped updating
| Series | Last value on FRED | Effect on the bot |
|---|---|---|
| UK, Switzerland, Canada CPI (OECD) | Mar–Apr 2025 | value signal **missing** for GBP, CHF, CAD |
| Japan CPI (OECD) | Jun 2021 | value signal missing for JPY (already the case in the backtest after 2021) |
| Australia, NZ CPI (OECD, quarterly) | Q1 2025 | carried forward by the sealed rule, so it is **stale** |
| UK and euro-area 3-month rates (OECD) | Jan 2026 | carry signal missing for GBP and EUR from about May 2026 |
| US CPI (BLS) | 2025-10 missing (no release) | value missing for every currency in signal month 2025-12 only |

**What the bot would see at its first live rebalance (signal month 2026-11):**
- **GBP: not tradable.** It has momentum only.
- **JPY, CHF, CAD:** carry + momentum.
- **EUR:** momentum + value.
- **AUD, NZD:** all three signals, but their value signal uses stale CPI.

**This is not the strategy that was tested.** GBP was the largest historical contributor, and after 2010 the profit came mostly from value, which would now be missing or stale for most currencies.

## Owner decision needed
- **A (recommended): replace the stopped series with current official ones.** Candidates are the national statistics offices and central banks: ABS, Stats NZ, ONS, Swiss FSO, Statistics Canada, Japan's Statistics Bureau, the Bank of England, and the ECB (Euribor 3M), or current FRED/OECD replacements.
  - The signal **definitions** do not change; only the data source does. That is disclosed as an implementation amendment.
  - Each source and file is listed for approval before download.
- **B: run with the stale and missing inputs.** It is still a valid **mechanics** test, but it tests a weaker version of the strategy.

## Strategy Tester check (2024, simulation): prepared, not run
- **Why not:** MT5 was open (by the owner or another session) when it was needed, and Claude never closes MT5.
- **Ready to run:**
  - the EA is installed in `MQL5\Experts\TRILLZZ_OPUS\`, with a hash identical to the sealed build;
  - the history inputs are copied into the tester agents' sandboxes;
  - the settings are in `config/mt5/run_TRILLZZ_FWD_CVM_tester2024.ini` (EURUSD H1, every tick based on real ticks, 2024, £5,000 deposit).
- **After it runs:** the logs are copied to `outputs/forward/CVM/tester_2024/` and checked with `cvm_live_replay.py`.

## Update 2026-11-27: option A, D1–D4 (owner approved "Approve D1–D4")
- **Downloaded** to `DATA_EXT/official_inputs_20261127/` (hashed, read-only):
  - ONS D7BT (12 KB);
  - ABS 6401017.xlsx (80 KB; series A2325846C, "All groups CPI; Australia");
  - Statistics Canada table 18-10-0004-01 zip (15.4 MB, under the 25 MB limit). Only the all-items Canada series was kept; the zip's sha256 is recorded and the zip itself was deleted, as instructed.
  - BoE IUMASOIA (HTML table, 57 KB).
- **Overlap check** (sealed rule: month-on-month changes within 0.15 pp in at least 90% of overlapping months), in `OVERLAP_CHECK.json`:

| Source | Overlap | Within 0.15 pp | Result |
|---|---|---|---|
| Statistics Canada CPI | 1,334 months | 100% | **PASS**: spliced from 2025-04 (ratio 0.790) |
| BoE SONIA vs OECD UK 3-month rate | 132 months (2015–2026) | 91.7% | **PASS**: used from 2026-02 (**FA2**) |
| ONS UK CPI vs OECD UK CPI | 446 months | 84.1% | **FAIL, dropped**. The decade-by-decade match is 57% in the 1980s, 69% in the 1990s, 96% in the 2000s, 92% in the 2010s and 86% in the 2020s. The levels differ slightly (2025-03: OECD 136.1 vs ONS 136.5), probably because OECD used a different data vintage. It is not a parsing error |
| ABS Australia CPI vs OECD Australia CPI | 306 quarters | 69.3% | **FAIL, dropped**. The alignment was checked (no shift fits better). The match is **100% for every decade since 1990**; all misses come from rounding of early index values (1948–1985) |

- **FA2 (disclosed amendment):** from 2026-02 the UK rate input is the BoE monthly-average SONIA, an overnight rate, instead of the OECD 3-month interbank rate, which stopped in Jan 2026.
- **Rebuilt `cvm_inputs.csv`:** history unchanged, 0 lag-rule mismatches. It is copied to the MT5 Files folder.
- **First live rebalance (signal month 2026-11): all 7 currencies eligible.**

  | Signals available | Currencies |
  |---|---|
  | all three | AUD, NZD, CAD |
  | carry + momentum | GBP, JPY, CHF |
  | momentum + value | EUR |

- **Still missing or stale:**
  - GBP, JPY and CHF value;
  - AUD and NZD value, which uses stale Q1 2025 CPI;
  - EUR carry (no ECB data).
- **Owner decisions open:** the dropped ONS and ABS sources failed only on old history. Whether to judge the overlap on recent decades is the owner's call; the threshold is not changed after seeing the numbers.
- **Strategy Tester 2024: skipped.** terminal64 was still running (the process has been open since 2026-11-26 22:40).

## Update 2026-11-27 (later): FA3, ECB retry, tester
- **FA3 (owner decision, disclosed; made AFTER seeing the full-history overlap results):** the ONS UK CPI and ABS Australia CPI were re-judged on 2000-01 onwards with the same rule (within 0.15 pp in at least 90% of months). See `FA3_OVERLAP_CHECK.json`:

  | Source | Overlap | Within 0.15 pp | Max difference | Result |
  |---|---|---|---|---|
  | ONS UK CPI | 303 months | 92.1% | 0.33 pp | **PASS**: spliced from 2025-04 (ratio 0.99707) |
  | ABS Australia CPI | 101 quarters | 100% | 0.11 pp | **PASS**: spliced from 2025-04 (ratio 1.33747) |

- **Rebuilt `cvm_inputs.csv`:** history unchanged, 0 lag-rule mismatches, copied to MT5.
- **First live rebalance (signal month 2026-11):**

  | Signals available | Currencies |
  |---|---|
  | all three | AUD, NZD, GBP, CAD |
  | carry + momentum | JPY, CHF |
  | momentum + value | EUR |

  **Still missing:** JPY and CHF value, and EUR carry. NZD value uses Q1 2025 CPI (Stats NZ not readable).
- **ECB retry:** HTTP 503 again; it has failed on every attempt. EUR carry stays missing.
- **Strategy Tester 2024: skipped again.** terminal64 is still running (open since 2026-11-26 22:40).
  - This terminal also holds another project's `TRILLZZ_Continuous_Tick_Collector` EA, which may be why it stays open.
  - **Alternative:** the owner runs the tester by hand inside the open terminal, and Claude imports and checks the logs.

## Update 2026-12-15: December row (for the January 2027 rebalance), preview only
- **Built** in `preview_2026_12/cvm_inputs_preview.csv` from files already on disk. **Not installed in MT5**; the live file is unchanged.
- **Inflation:** every value the sealed lag rule needs for December is already on disk (October for monthly series). Known gaps are unchanged: JPY and CHF CPI missing, NZD CPI stale.
- **Rates:** latest on disk is October (Japan: September), carried forward under FA1 (limit 3 months). EUR stays missing. Japan is at the 3-month limit.
- **Optional refresh, about 28-31 December, needs owner approval:** six FRED rate files (US, AU, NZ, JP, CH, CA; under 1 KB each last time) and the Bank of England SONIA page (57 KB last time).

## Update 2026-12-15 (later): December row INSTALLED
- **Owner:** "Yes, add it" (chat, 2026-12-15). One row (2026-12) appended to the EA's `cvm_inputs.csv`; every earlier line is byte-identical.
- **New sha256:** `c0f4868b2598305d3ab184d3b75b4588db715e1c6339b5e7f2b163722152da73`. **Old file kept:** `cvm_inputs_backup_20261215.csv` (`d542ff1e...`).
- **Rates** are the October values (Japan: September) carried forward under FA1. A refresh before the January rebalance is optional and not approved yet.

- **Rate refresh approved by the owner 2026-12-15** ("Yes, approve"): 6 FRED rate files + Bank of England SONIA page, about 28-30 December, 2026-12 row only. Not downloaded yet.
