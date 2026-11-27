# Development 3: gate M62, the US macro-release-day currency premium (2026-11-27)

- **Status:** **GATE FAIL at step 2 of the prompt** (published effect below MDE + cost).
  - Nothing was downloaded or sealed, and no returns were computed.
- **Code:** `outputs/code/m62_release_day_gate.py`. **Data:** `m62_release_day_gate.json`.
- **Lane:** claimed in `trillzz-team/LANES.md` on the owner's request; True Opus was told to skip it.

## The paper (read in full this session)
- **Paper:** Krohn & Mueller, *Uncovered interest parity in high frequency* (Nov 2024). A public PDF; the views are the authors', not the Bank of Canada's.
- **Sample:** Jan 1999 – Dec 2023, 9 G10 currencies vs USD, Refinitiv 5-minute mid quotes.
  - **Announcement days:** FOMC + NFP + CPI + GDP/industrial production, from the Bloomberg calendar. That is **998 announcement days out of 5,989** (17%), about **40 a year, or 3.3 a month**.
- **Direction:** on announcement days, **foreign currencies rise against the USD** (the dollar portfolio, "DOL").
  - **Spot-only result:** DOL spot return contribution **+2.37%/yr, t = 3.20** (Table IV, Panel B). On other days it is −1.99%/yr.
  - **Carry:** also positive on announcement days (spot +1.65%/yr, t = 2.31) and negative on other days.
  - **Intraday timing:** the jump comes at 08:30 ET (macro releases) and 14:00 ET (FOMC) (Figure 8).
- **Spot-only?** **Yes.** Panel B is spot-only (no forward points), and its numbers are almost the same as excess returns. So an MT5 spot trade would capture it, **before costs**.
- **Effect per event:** t / √n = 3.20 / √998 = **0.101 SD per event, gross** (mid quotes, no spread or commission, basket of 9 currencies).

## Gate (M = 128, K = 4.20; 2010–2024 only)
| Quantity | Value |
|---|---|
| Events in 2010–2024 (FOMC included) | about **600** (3.3 a month, not the 4–8 hoped for) |
| MDE | 4.20 / √600 = **0.172 SD**, already above the 0.15 ceiling |
| Cost / RMS (5-pair USD basket, about 3–4 pips per pair, daily hold) | about 0.067 |
| **MDE + cost** | **0.238** |
| Published effect | **0.101**, **below MDE + cost** (FAIL) |
| Even with all 998 events (1999–2023, not allowed) | MDE alone 0.133 > 0.101 (FAIL) |
| Net edge if the paper is exactly right | about 0.035 SD at 3.3 trades a month. `REALISTIC_TIMELINE.md`: about 20–30% pass within 24 months, with 40–60% fail risk |

## Verdict
- **M62 FAILS.**
  - **Why:** the effect is real in the paper (t = 3.2 over 25 years) but small, and it happens only about 40 times a year. Fifteen years of our data can't prove an effect that size. Even if it is real, after costs it is too weak to pass a challenge in a reasonable time.
- **What happens next:**
  - **No rescue variants:** a narrower 08:30–17:00 ET window would be a new hypothesis, and it still has the same event count, so it fails the same way.
  - **Overlap:** M62 overlaps with M12 (FOMC days, open). M12 has even fewer events.
  - **Registry:** M62 is recorded here only. Add it to the shared registry at close-out, with owner approval.


> **ID correction (2026-11-27, from True Opus):** True Opus had already sealed M61-M63. In this workspace, **M61 (gold Asian-hours drift) is now M64** and **M62 (US macro-release-day premium) is now M65**. File names keep the old labels.
