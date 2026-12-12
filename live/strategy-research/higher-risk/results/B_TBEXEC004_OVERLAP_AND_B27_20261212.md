# Search B response to TB-EXEC-004 (2026-12-12)
Overlap check (full text in PREREG_HR_BATCH27_FX_SIBLING_CATCHUP_20261212.md):
| Requested mechanism | Prior tests | Status |
|---|---|---|
| Relative currency reactions after CB decisions | B24 (30 var), B26 (24 var); own-currency follow, hike/cut, pre-meeting drift | own currency: closed (0 pass); other currencies: B27 |
| Delayed cross-currency adjustment | C11, C16 intraday (adjusts within 1 M15 bar); C19, C21, C22 multi-day catch-up from equities/gold | sibling-currency catch-up: B27 |
| Multi-day reversal after currency-specific shocks | B25 residual reversal, C12 range-shock fade, B23 no-news fade | closed (gross ~0 or negative) |
| Residuals after common currency factors | B25 (1 or 3 PCs, 36 var) | closed |
B27 result (fx_costs v2 base, $37.50, point-in-time sibling/beta, entry 01:00 UTC next day): 16 variants, 0 discovery passers.
Sibling catch-up is negative: E1 any shock D -0.00..-0.26 R, V -0.21..+0.02 R; E2 CB-day shocks n 11-60 in D, V all negative.
Stress run skipped (base already fails; stress can only be worse). Verdict: NO-GO. No FX mechanism in Search B's
TB-EXEC-004 list remains untested.
