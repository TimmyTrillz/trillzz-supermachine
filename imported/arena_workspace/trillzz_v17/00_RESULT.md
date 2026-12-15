# V17 result (offline; no account purchased)

24 November 2026. Nothing was traded, purchased or downloaded. No reserved or protected data was read. v16 is unchanged.

## 1. Is there any real after-cost edge in everything tried so far? **No.**
`edge_test/reality_check.py` puts all 33 executed strategies that have trade-level files (Opus S001–S013 and Arena A1/D1/D2) on one daily calendar for 2023–24. It then runs a joint block bootstrap with 10,000 draws.

| Costs | Best strategy (t) | Naive p of best | White Reality Check p | Hansen SPA p |
|---|---|---:|---:|---:|
| C14 ($0.14 RT) | S011 (2.07) | 0.019 | **0.59** | **0.32** |
| C07 ($0.07 RT) | S011 (2.14) | 0.016 | **0.56** | **0.30** |

- The result is the same when the defective S008 and D2-02 are included.
- The tested universe is a **lower bound** on everything actually tried (479 Opus configuration rows, plus unknown other runs), so the true p-values are weaker still.
- **No existing candidate qualifies for MT5 demo forward testing as an "edge".** That includes S011, D2-03 and D2-10.

## 2. S011 at permitted size (`s011/s011_capacity.json`; no validation was run)
- **Frequency:** 8 FOMC events a year. Stops are up to 123 pips, which is $12.60 of risk per 0.01 leg, so the largest-stop legs breach the $12.50 cap.
- **Development earnings:** $122.63 at C14 for all four legs. This is selection-biased: it is the best of 33 strategies, and Reality Check p = 0.59.
- **Upper-bound income if the development mean persisted:**
  - **P0 (one AUD or NZD leg): $12–16 a year, so 25–33 years to $400.**
  - NOT APPROVED: $2,500 ceiling (AUD+NZD) 14 years; $5,000 ceiling (four legs) 6.5 years.
- **Rule conflicts as specified:**
  - it enters inside the 00:00–02:00 settlement window;
  - four same-direction USD legs count as one-sided exposure;
  - its exit coincides with the FOMC statement, so in the funded stage profits fall to 40% (Opus audit: $127 → $26).
- **Decision:** do not spend resources validating S011.

## 3. What this means for the deployment decision
- **Do not buy the challenge.** There is no evidenced edge.
- **Even a real edge would be capacity-bound under P0.** The $1,000 gross-notional limit caps exposure at about one AUD or NZD 0.01 position. That is roughly **$70–100 a year of P&L volatility**, so reaching $400 takes about 400 / (Sharpe × $70–100) years. At a Sharpe of 1 (a strong FX system) that is **about 4–6 years**. This is the earlier Opus finding, re-derived from the v16 execution model.
- **Research alone cannot remove this ceiling.** Revisiting it is an owner policy decision and stays NOT APPROVED.

## 4. What would actually change the decision
1. **More independent development data for the two P0-tradeable pairs.**
   - Free HistData AUDUSD and NZDUSD 2010–2017, with bid/ask ticks or M1 bars.
   - This roughly quadruples the development days, which is needed for any statistically meaningful intraday or event result.
   - **It needs your download approval.** 2018–2022 stays reserved and 2025+ stays protected.
2. **Only after a frozen strategy passes development and the sealed 2018–2022 validation:** a forward test on an **MT5 demo**, using the v16 `accountsim` rules ($1,000 / $12.50 / $50 / $150).
3. **A one-time owner decision on whether P0 sizing will ever be reviewed.** Without that, even a validated Sharpe-1 system implies a multi-year challenge.

## Parked (no account)
`BROKER_EVIDENCE_CHECKLIST.md` and `intake/` (template plus `validate_intake.py`) are ready, but are only needed if an account is ever purchased. The C07 and C14 commission scenarios are both kept.

```powershell
$py = "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe"; cd C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_v17; & $py -I edge_test\reality_check.py; & $py -I s011\s011_capacity.py
```
