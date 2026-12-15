# S004 final verdict: BLOCKED (power gate failed; no event study, no strategy)

Date: 2026-11-20. Model: claude-opus-5-5.

| Item | Outcome |
|---|---|
| Source | The 2013 draft was read in full (mechanism, signal, window, sample, effect size, limitations). The 2015 published version is paywalled and was not read |
| Distinctness | A genuine equity-flow mechanism with a predetermined external signal. Different from the rejected fix-time patterns S003 and S013 |
| Equity data | Free licence-compatible **daily** data exists for **USD only**. EUR, ECB: monthly averages. AUD, RBA: month-end only. GBP and NZD: none found |
| FX data | Project M15 bars cover all 24 month-end fix hours in 2023-24. HistData bid/ask covers 6-8 per pair |
| Power gate (sealed sha `19229553…`) | **FAIL:** Q1 (24 independent month-ends < 60) and Q3 (equity coverage). Q2 and Q4a pass. Q4b passes for EUR/GBP only against a generous ceiling |
| Event study | **Not run** (the preregistered decision rule) |
| Strategy | **None implemented** |
| Status | **S004 = BLOCKED_DATA (unchanged), now with documented power and data blockers** |

## Other statuses (unchanged)
- S019: RESEARCH ONLY.
- Weekend-reopen H1: BLOCKED by its own power gate (not implemented).
- P0 is the baseline; P1 is research only.
- $12.50 / $25 / $50 / $150 unchanged.
- No 2025-26 FX prices touched. One disclosed incident: 2026-10 monthly-average equity values appeared in a metadata
  probe and were not used (`outputs/s004/DATA_ACCESS_INCIDENT_LOG.md`).

## What would unblock S004 (owner decisions)
1. **Equity data:** a free, licence-compatible daily source for euro-area, UK, Australian and NZ equity indices to
   2024-12-31. Not found among official sources; index providers' own end-of-day files would need their terms checked.
   A paid source is not authorised.
2. **FX history:** at least 60 month-ends of intraday FX with bid/ask, i.e. at least 2020-2024. HistData 2018-22 is
   free, but it lies outside the project's development window, so a protocol decision is needed on how pre-2023 data
   may be used.

## Next highest-value research action
The repeated blocker across H1 (weekend) and S004 is the same: **event strategies with ≤ 12-52 independent events a
year cannot be validated on a two-year development window.**

**The highest-value next step is an owner protocol decision, not another hypothesis:** whether free pre-2023 intraday
bid/ask history (HistData 2018-2022, already terms-checked) may be used as an additional, separately sealed research
sample.

Until then, the most useful single owner action remains reading the actual Stellar Lite symbol specification
(commission lot basis, swaps, minimum lot).
