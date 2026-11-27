# Fast forex strategy hunt for the framework (2026-11-27)

- **Status:** screen only. **No candidate passed**, so nothing was sealed, built or backtested. No returns were computed and nothing was downloaded.
- **Scope:** forex only. Skipped: DO_NOT_RETEST, plus True Opus's active items (YouTube strategies, gold flow/event).

## 1. What 2% a month means on $5k
- **Goal:** 2% = **$100 a month**. Each trade risks $40 (1R, 0.8%).
- **20 trades a month:** each trade must average **+$5 after costs (+0.125R)**.
- **10 trades a month:** each trade must average **+$10 (+0.25R)**.
  - **Correction:** this replaces the "+0.18" in the prompt, which was a Sharpe-2 figure, not the 2%-a-month one.
- **Counting (`screen.py`, 1-day hold, 8 pairs, rho 0.5, 15 years):** K 3.87, cost/RMS 0.07, MDE + cost = **0.117 SD per trade**. Power is fine (167 trades a month across pairs), so **the edge size decides everything.**

## 2. Published research checked
| Candidate | What I read | Reported strength | Registry / lane | Screen verdict |
|---|---|---|---|---|
| **Volume-conditioned daily reversal "RevL"** (Gargano, Riddiough & Sarno 2017) | **full text** (pdftotext) | Sharpe **1.82** gross; 13.1%/yr after bid-ask (interbank costs); 31 pairs incl. EM; **Nov 2011 – Dec 2016 only** | the plain reversal is closed (M25/M26). The edge comes **only** from CLS settlement volume (RevH without it: Sharpe 0.46). MT5 tick volume is a broker quote count, not CLS volume; the closest tested idea is M52 (tick-volume reversal, closed). CLS data = True Opus's parked M37 | **PARK:** needs **paid CLS volume data**. Even then, the gross daily Sharpe of 1.82/√252 = **0.115 SD per day** sits right at the 0.117 bar **before retail costs**, so it fails at C14 costs. A 5-year, post-publication sample adds decay risk |
| Hourly FX trading rules (Sokolovski 2011) | abstract | unprofitable at observed costs | indicator rules (M47, M95 closed) | KILL |
| Intraday swings around fixes (Krohn, Mueller & Whelan) | abstract | "not easy to exploit once transaction costs are accounted for" | M04 / M05 / M59 closed | KILL |
| Intraday carry (Krohn & Mueller 2024: carry is earned during the day) | full text, read earlier | about 3.6%/yr total carry → about 0.025 SD per day | M19 open, but the daily slice is about 5× below cost + MDE | KILL |
| EURUSD time-of-day pattern (QuantRocket blog) | abstract | Sharpe 0.70, net | time-of-day M10/M44 closed; not peer-reviewed | KILL |
| Daily predictability in general (Levich & Poti) | abstract | "transaction costs can explain much of the daily excess-predictability" | — | supports the pattern of results above |

## Verdict
- **No published fast forex strategy clears the bar at retail costs** with data we have.
- **The only strong one (RevL)** needs paid CLS volume and is marginal even then. True Opus already has it parked (M37, awaiting a CLS quote).
- **Why it keeps happening:** at 1-day holds, costs take about 0.07 SD per trade, and published daily FX edges are about 0.03–0.11 SD.
- **Owner decision needed (not research):**
  - (a) price CLS volume data, via True Opus's M37 quote; or
  - (b) accept a lower monthly target with the edges we have; or
  - (c) keep searching with a wider scope (more markets), which needs the owner's OK because the owner said forex only.
