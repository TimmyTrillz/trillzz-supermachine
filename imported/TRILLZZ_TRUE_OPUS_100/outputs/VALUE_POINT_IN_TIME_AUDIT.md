# Currency value: point-in-time audit

Date: 2026-11-20. Model: claude-opus-5-5.

| Input | Revised after first release? | Vintages available? | Point-in-time verdict |
|---|---|---|---|
| Spot FX (H.10, project candles) | No (market prices) | n/a | **PIT** |
| US CPI-U NSA | BLS practice is not to revise NSA CPI-U. **Not re-verified this session** | ALFRED exists, but the vintage request was not verified | **Probably PIT** with a 1-2 month publication lag |
| Euro-area HICP, UK CPI, AU CPI (quarterly), NZ CPI (quarterly) | Not verified (not retrieved: FRED/OECD series 404) | Not verified | **Unverified.** It would need national-source release calendars and revision policies. AU/NZ are quarterly, so the signal lags by about a quarter plus a publication lag |
| BIS REER levels | **Yes:** weights and history revised; base re-referenced (2020 = 100) | No public vintages found | **NOT PIT.** Usable only for unconditional magnitudes |
| OECD PPP | **Yes:** re-benchmarked with each ICP round | Endpoint returned 403 | **NOT PIT** (and unavailable) |
| MSSS fundamentals (productivity, export quality, NFA, output gap) | Yes (national accounts) | The authors state real-time data do not exist | **NOT PIT.** The adjusted value measure is excluded |

## Verdict
- **Fundamental-adjusted value:** **cannot** be reconstructed from information known at the time. Excluded.
- **Unadjusted 5-year CPI-RER change:** **plausibly** reconstructable with conservative lags (for example monthly CPI
  lagged 2 months; AU/NZ quarterly CPI lagged one quarter plus 1 month). FX is unrevised, and NSA CPI indices are
  rarely revised.
  - **Conditional:** the four foreign CPI release and revision histories still need verifying. That was **not done**,
    because the power gate (VALUE_POWER_ANALYSIS.md) fails first.
  - **Consequence:** step 2 does not by itself stop the study; step 3 does.
- **Not inspected:** no return or signal-return relationship was examined at any stage.
