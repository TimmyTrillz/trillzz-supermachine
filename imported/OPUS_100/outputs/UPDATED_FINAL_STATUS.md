# UPDATED FINAL STATUS (after S034 final falsification and new research phase)

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Challenge not complete; target 100 is not supportable with current data. Earlier status files (`FINAL_STATUS.md`, snapshots) are preserved unchanged.

## Counts
| Item | Number |
|---|---|
| Strategy IDs fully implemented and tested | **32** (S001-S030, S034, S040) |
| Pre-registered, diagnostics-only or blocked this phase | S041 (tested, failed), S042 (tested, supported, non-directional), S043 (blocked) |
| Distinct ideas / mechanism families | 32 ideas / 7 families (S034 and S040 belong to the clock-time / fix-flow family with S006, S008, S013, S020, S021, S030) |
| Strategy configurations (ledger) | 92; 184 ledger rows (original 180 rows untouched; 2 rows S034 + 2 rows S040 appended) |
| Records this phase in NEW_RESULTS.csv | 32 (S034 robustness x 16, diagnostics, strategy backtests) |
| Validated profitable strategies | **0** |
| Candidates recommended for referee holdout | **0** |
| 2025-26 data / other workspace accessed | none |

## Executed this phase
1. **Snapshot** `snapshots/pre_s034final_20261119/` (209 files + SHA-256 list) taken before changes; afterwards 208 identical, the ledger changed only by appended rows; RESEARCH_LOG.csv appended with R13-R19 after the check (old rows unchanged). Engine v1 and v2 files unchanged and recoverable.
2. **S034 final robustness** (frozen signals reproduced exactly; engine v2, identical costs): tick-volume test supports a DST-aligned NY-type broker clock; reconstructed intended hours in UTC/London/New York; tested original schedule, -1h, +1h, timezone-aware, each with and without DST-mismatch weeks; reconciled 1.89 gross pips to 0.125 net pip (costs 1.4 pips + stop/exit mechanics). All schedules within noise of zero at base cost and negative at stress. **S034 rejected, frozen** (`S034_FINAL_ROBUSTNESS.md`).
3. **Research**: Krohn et al. working paper read in full (windows, sign, mechanism, declining/volatility-dependent effect); Elaut et al., Engle-Ito-Lin, Corsi, FOMC literature, Mancini et al. at abstract level; official FOMC dates fetched. Mechanism-by-data matrix in `NEW_RESEARCH_EVIDENCE.md`.
4. **Pre-registration** (sha256 `427e013a52b283e5...`) of S040-S043 before any test; S043 registered as blocked.
5. **Diagnostics/backtests**: S040 EURUSD not supported; S040 GBPUSD passed borderline (95% CI lower bound +0.056 pip; 97.5% CI includes 0) -> implemented once: base +$9.27 (2023 +$43.47, 2024 $-34.2), stress $-44.99 -> **FAIL economic bar**. S041 failed. S042 supported as volatility-forecast evidence (non-directional).

## Passed / failed
- PASSED: S042 volatility-transmission diagnostic (non-directional); S040 GBPUSD pre-registered event-study criteria (borderline).
- FAILED: S034 (frozen rejection), S040 strategy economics (2024 negative; stress negative), S040 EURUSD, S041, and earlier S035/S036/S037/S039.
- BLOCKED: S043 pre-FOMC (no expectations data); carry, VRP, equity/bond transmission, order flow, liquidity measures (missing datasets).

## Limitations
Both years observed before registration; constant-spread cost model; swap not modelled; broker clock assumed; working-paper/abstract-level sources for several items; multiple testing not corrected.

## Referee holdout
No candidate qualifies; `TOP_FIVE_FROZEN.json` stays empty. S030, S034 and S040 are weak watchlist items at most; none should be described as profitable.

## Next highest-value experiment
Obtain real bid/ask (or broker spread/commission) history for EURUSD/GBPUSD in the 09:00-15:00 and 18:00-23:00 broker windows and re-score S034/S040 cost break-even honestly; in parallel, a pre-registered use of the S042 volatility forecast as a cost-vs-expected-move filter on existing signals (a conditioning study, not a new discovery). Do not generate more M15 indicator variants.

## Continuation checklist
- [ ] Do not rerun or tune S034/S040; they are frozen.
- [ ] Request DATA_REQUIREMENTS #5 (bid/ask or spread history) and #2 (rates/swaps) from the user.
- [ ] Re-score S001-S040 under engine v2 in a single comparison table.
- [ ] Read Krohn et al JF 2024, Elaut et al and Moskowitz et al in full before citing as support.


<!-- errata_20261126 -->
## Errata 2026-11-26 (appended; text above unchanged)
See `ERRATA_C14_EUDST_20261126.md` and `CROSS_SESSION_REVIEW.md`.
- Broker clock verified here as UTC+2/+3 on **EU** daylight-saving dates (not New York + 7h): affects only the 35 US/EU mismatch weekdays.
- At C14 commission ($0.14/round trip) S034 is base **$-29.86** (corrected clock $-24.19) and S040 base **$-26.99** (corrected clock $-16.67); all stress results negative.
- Only S030 stays positive in both years under base and stress at C14 (52 trades; watchlist only).
- Verdicts unchanged: 0 validated strategies; TOP_FIVE_FROZEN.json stays empty.
- Model from 2026-11-26: Opus 5.5 (`claude-opus-5-5`); earlier phases Sonnet 5.5.
