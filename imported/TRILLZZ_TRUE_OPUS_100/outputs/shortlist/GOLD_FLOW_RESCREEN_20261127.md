# Gold flow/event re-screen at FundedNext-like costs (2026-11-27)

Model claude-opus-5-5. Lane: True Opus = flow/event (agreed with OPUS 1). **No strategy returns:**
- only direction-free window sizes (RMS of the window move, 2015-2024 XAUUSD M15, verified clock);
- trade counts;
- costs.

**Cost views:**
- FundedNext-like **$0.30/oz** round trip (unverified, trillzz-costs);
- M63's sealed **$0.69**;
- the sealed project view **$4.52**.

**Counting basis:** K = 4.199 (M = 127). Ceiling 0.150. About 2,575 days, so K/sqrt(N) is about 0.083.

| Window (server time) | Mechanism / forced flow | Registry | Literature size | RMS/day | S_req @ $0.30 | @ $4.52 | Verdict |
|---|---|---|---|---|---|---|---|
| **PM fix window 17:15-22:45** | Fix-related dealer and hedger flow; a reversal after the fix window persisted after the 2015 reform | **M63 CLOSED** (sealed 39422525; failed 0.168 at $0.69) | No standardised size found; post-reform reversal reported (Int. J. Money & Finance 2017) | $7.54 | **0.122 (passes)** | 0.682 | **PARK: the only one that passes at real costs, but it is a closed sealed gate.** Reopening needs verified costs + a disclosed amendment + the owner's decision |
| NY open 15:30-17:30 (8:30 ET data) | US data releases / NY desks start | M64 (gold falls in US hours) and M65 (data days) CLOSED; M36 parked | Gold reacts within **30 seconds** of a release; no drift documented | $7.96 | 0.120 | 0.651 | **KILL** (literature: too fast; overlaps closed M64/M65) |
| First NY hour 15:30-16:30 | same | same | same | $5.43 | 0.138 | 0.915 | **KILL** (same) |
| Last NY hour 21:00-22:00 (intraday momentum) | Options gamma hedging / leveraged-ETF rebalancing (Baltussen et al. 2021) | Same mechanism as **M02 (CLOSED, FX)** | no gold size found | $2.98 | **0.184 (fails)** | 1.60 | **KILL** (fails counting; closed mechanism) |
| COMEX close 19:30-21:30 | futures settlement flows | not in registry | **none found** (no named effect) | $4.12 | 0.156 (fails) | 1.18 | **KILL** |
| London AM fix 12:00-14:00 | fix flows | M63 family | no size found | $3.67 | 0.164 (fails) | 1.32 | **KILL** |
| Month-end PM fix (calendar effect persisted after the reform) | month-end rebalancing | M63 family | not standardised | - | 12 a year | - | **KILL** (rare) |

**Challenge odds (0.5% risk, about 21 trades a month, the PM-fix frequency):**

| Edge | 6 months pass / fail | 24 months pass / fail |
|---|---|---|
| Luck | 3% / 15% | 24% / 55% |
| Sharpe 0.8 | 8% / 5% | 62% / 22% |
| Sharpe 1.3 (the minimum this test can prove) | 14% / 3% | **82% / 10%** |

## Verdict
- **No new gold flow mechanism clears the screen.** No M-ID is claimed.
- **Only M63 (PM-fix reversal) would pass counting at FundedNext-like costs.** Its 2026-11-27 failure was driven by cost
  (0.090 of its 0.168).
- **Reopening it honestly needs:**
  1. FundedNext gold costs verified from FundedNext's own spec or account, not a web summary;
  2. a disclosed amendment (M63-RA1) naming the new cost input, sealed before anything is computed;
  3. the owner's explicit decision to reopen.
- Even then, at the minimum provable edge, it is a **12-24 month** pass route, not 6 months.

Sources:
- https://www.sciencedirect.com/science/article/abs/pii/S0261560617302024
- https://onlinelibrary.wiley.com/doi/10.1002/fut.21636
- https://acfr.aut.ac.nz/__data/assets/pdf_file/0011/29792/A-Aspris-Towards-a-New-Fix-Version-005-Submit.pdf
- https://www.lbma.org.uk/alchemist/issue-73/has-there-been-a-decade-of-london-pm-gold-fixing-manipulation
- https://www.researchgate.net/publication/274265609_Examining_the_impact_of_macroeconomic_announcements_on_gold_futures_in_a_VAR-GARCH_framework
- https://www.sciencedirect.com/science/article/abs/pii/S1057521925004673
