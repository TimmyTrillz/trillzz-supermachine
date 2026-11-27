# Shortlist #2, daily equity-hedge rebalancing (equity move day t -> FX day t+1): paper check = KILL

Date 2026-11-27 · model claude-opus-5-5 · trillzz-idea-screen step 3 (literature size). No data, no returns, no
M-ID claimed, nothing sealed.

| Source | What was read | What it says about the timing | Effect size |
|---|---|---|---|
| Melvin & Prins (2013 ECB workshop draft) | **Full draft text, on disk** (`external_data/literature/`) | Fund managers "usually do not adjust their hedges every day, but only on the last fix of the month". The effect sits in the hour before the month-end 4pm fix; 72% of it reverses by noon the next day | 10% equity appreciation -> **14 bp** currency depreciation |
| Hau & Rey (2006, RFS 19(1)) | abstract and secondary descriptions | **Contemporaneous** joint determination of equity returns, flows and FX. No next-day lag claimed | not used |
| Camanho, Hau & Rey (2022, RFS 35(11)) | abstract | Fund-level rebalancing, **monthly** data. Stronger when FX volatility is higher | a US$7.1bn equity outflow -> 1% dollar move |

## Comparison (1-day hold, 7 FX pairs, 2010-2024)
- **Bar to beat:** MDE = 3.865 / sqrt(~6,500) = 0.048, plus cost/RMS 0.07, = **0.118 SD per trade**.
- **Generous upper bound on a daily effect:**
  - assume Melvin & Prins' 14 bp per 10% equity move applied every day, all of it next day;
  - a typical 1% daily equity move then gives about 1.4 bp;
  - the daily FX RMS is about 55 bp, so that is about **0.03 SD**. That is 4x too small.
- **The documented flow is monthly and same-hour, not daily and lagged.**

**Verdict: KILL** (on paper; no data used).
- The month-end version is the registry's M06: still BLOCKED, and it fails counting (12 events a year).
- Shortlist #3 (USD -> gold next session) rests on the same kind of slow-catch-up idea, with fast arbitrage against
  it. Expect the same result unless a paper shows otherwise.

Sources: Melvin & Prins draft (local); https://econpapers.repec.org/RePEc:oup:rfinst:v:19:y:2006:i:1:p:273-317 ;
https://www.nber.org/papers/w9398 ; https://papers.ssrn.com/abstract=3127061 ;
https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:11:p:5228-5274.
