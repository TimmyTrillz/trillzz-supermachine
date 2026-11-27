---
name: trillzz-idea-screen
description: Fast 10-minute feasibility screen for any TRILLZZ trading idea (a YouTube strategy, an owner hunch, a paper, a new data source) BEFORE the trillzz-gate - checks the registry and the other chats' lanes, the economic reason, holding period vs costs, trade count vs data length, data availability and price, and whether it could pass a funded challenge in time. Use whenever someone proposes "try X", "what about Y strategy", "what other strategy", sends a video or asks for the next idea.
---

# TRILLZZ idea screen: kill or keep in 10 minutes, with no returns computed

Lessons from 40+ tests (2026-11). Most ideas could have been killed by counting alone, before any data work. This
screen does that, so the gate and backtests are only spent on ideas that can actually prove themselves and actually
reach the owner's goal.

## Order (stop at the first hard FAIL; report in plain English)
1. **Lanes and IDs.** Run the `trillzz-team` check, and claim the next free M-ID in LANES.md before using it: is another chat already on this market, horizon or mechanism? If so,
   pick something different or hand it over.
2. **Registry.**
   - Run `python -I ~/.claude/skills/trillzz-gate/scripts/registry_lookup.py <words>`. Its keyword search can miss,
     so also grep `C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY/MECHANISMS.csv` for synonyms.
   - DO_NOT_RETEST, or the same mechanism with new settings: **STOP**.
3. **Literature size check** (as OPUS 1 does). If a published effect size exists (Sharpe or SD per trade), it must
   exceed MDE + cost/RMS. If it can't, KILL without data.
4. **Reason.** Name who is forced to trade, when, and why the price effect lasts long enough to be caught after costs.
   - No named flow or risk premium means it is an indicator pattern. Say so; it starts at low odds.
   - Published "same-minute" effects (news, fixes) are mostly gone by the time a retail trade can be filled.
5. **Counting.** Run:
   ```
   python -I ~/.claude/skills/trillzz-idea-screen/scripts/screen.py --hold 1d --per-year 150 --markets 7 --rho 0.5 --years 15
   ```
   - Holds under about 4h fail on cost alone.
   - Correlated markets add little: 3 yen crosses at rho 0.8 count as 1.14 bets.
   - Rare events (a few a year) never pass.
6. **Data.**
   - Is the exact input available for the whole sample, with no 2025+ rows? Use a free source first.
   - Known limits:
     - FRED blocks automated downloads from this machine, so the owner downloads in their own browser;
     - MT5 indices before 2016 are daily-only;
     - MT5 calendar forecasts are USD-only from 2018;
     - FX M15 data is 2010-2024; the H.10 daily series is 1985-2024.
   - A paid source needs the owner's decision: state the price, licence and what must be verified first.
7. **Challenge speed.** Run `trillzz-challenge-math` with an optimistic but plausible edge.
   - If the 6-month pass odds are under 2x the luck baseline (about 22% at 1% risk, 20 trades/month), say so plainly:
     at best a slow diversifier, not the bot that gets funded.
8. **Decision line:** KILL, PARK (needs data or money), or GO TO GATE. Give one sentence of why, and the single next
   step.

## What has already failed (don't re-propose without genuinely new inputs)
- FX trend and MA settings: they worked in 1985-2009 and broke in 2010-2024. Factory F1: 177 settings, sealed
  8f6427d3.
- FX mean reversion, COT crowding (M30, M30-LONG), turn of month (M62), gold PM fix (M63), panic-switch yen (M60),
  oil to CAD weekly (M22).
- Intraday news continuation (M15), London-fix reversals (M04, M05, M59), AUD/NZD spread (M09), rate-differential
  drift (M20).
- Gold Asian-hours / overnight drift (OPUS 1, ID M64; failed: the published effect is below cost + MDE) and the US
  macro-release-day USD premium (OPUS 1, ID M65; 0.10 SD per event at 3.3 events/month is too small). Both closed
  2026-11-27.
- The only sealed PASS anywhere is CVM: monthly carry + value + momentum, OPUS 1, now live on demo. It is real but
  slow.

## Where the remaining hope is (2026-11-27 view)
- 1-3 day holds across many uncorrelated markets, driven by a named flow.
  - Example: order flow from CLS (M37) is blocked on price, and the owner must ask CLS for a quote.
- Ideas whose evidence is **fresh**: tested on 2010-2024 with training inside that period, because pre-2010 behaviour
  misleads.
- **Combining** several weak but genuinely independent edges raises Sharpe roughly by sqrt(number of edges) if they
  are uncorrelated. That is often the only realistic route to Sharpe >= 1.
