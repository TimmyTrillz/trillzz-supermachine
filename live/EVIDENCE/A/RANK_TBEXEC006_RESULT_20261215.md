# TB-EXEC-006 Search A: recovered FX candidates, independently checked and ranked (2026-12-15)
Seen data only (2010-24); 2025-26 sealed. No rule was changed. Challenge numbers: shared challenge_sim V4, $37.50 risk, 300 block
bootstraps of 2018-24, inactivity "maintenance" (priced keep-alive trades); strict-inactivity figures are in the CSV.

## Executed this cycle
1. **CVM independent rebuild (2015-24).** CVM was the only sealed-test pass in the earlier projects (OPUS 1: 2010-24 +$917, Sharpe 0.43,
   from FRED noon rates). Search A rebuilt it from MetaQuotes-Demo MT5 prices with its own code (search/cvm_rebuild/cvm_rebuild.py).
   Signal code matches the live EA's 2024 Strategy Tester selections **11/11 months**. Result with real execution (01:00 UTC entry,
   intraday stops, fx_costs v3 base, signed swap): **+$315 over 10 years ($31/yr at 0.01 lot), Sharpe 0.22, 6/10 positive years**;
   sealed-style (close entry, close stops, 0.5 pip/night markup proxy): +$13. 2010-14 cannot be rebuilt here (value needs 60 months of
   prices; MT5 data starts 2010; FRED is blocked in this cloud). Verdict: CVM is a real but tiny, slow edge; 0% challenge pass.
2. **B23 audit** (B23_AUDIT_RESULT_20261215.md): event-level t 1.90; +1.8 R of +18.1 R without its 5 best dates (matches the
   independent review and Search B's audit). Watch-only.
3. **Date-cluster robustness for all 7** (ROBUST_DATE_CLUSTER_TBEXEC006.csv) and **five-axis challenge scoring**
   (RANK_TBEXEC006_FX_CANDIDATES.csv).

## Results
| Candidate | Early period mean R (t) | 2018-24 mean R (t) | Date-level t | 2018-24 R without top 5 dates | $/yr at $37.50 | Max DD (R) | Pass 1y / 3y (maint.) | Breach 3y | 14-day payout | Exp. net after fee 3y |
|---|---|---|---|---|---|---|---|---|---|---|
| B23 US-news follow 10d | 2010-2017 +0.084 (1.4) | +0.185 (2.8) | 1.90 | +1.8 of +18.1 | 98 | 3.6 | 0% / 4% | 0% | 0% | $-31 |
| B24 CB rate-change 10d | 2010-2017 +0.037 (0.6) | +0.088 (2.2) | 1.47 | -0.1 of +29.5 | 160 | 18.4 | 0% / 11% | 0% | 0% | $-20 |
| B22 CPI straddle 60m | 2010-2017 +0.013 (0.4) | +0.090 (2.0) | 0.89 | -30.5 of +42.7 | 232 | 44.2 | 8% / 12% | 0% | 0% | $-4 |
| C12 range-shock follow 3d | 2011-2017 +0.143 (1.5) | +0.170 (1.5) | 1.19 | -6.0 of +22.8 | 123 | 11.0 | 1% / 12% | 3% | 0% | $-11 |
| C20 news big-day follow 3d | 2010-2017 +0.107 (1.6) | +0.108 (1.3) | 1.11 | -3.6 of +20.4 | 148 | 8.0 | 3% / 38% | 1% | 0% | $+39 |
| C22 US500-mom contrarian FX wk | 2013-2017 -0.018 (-0.5) | +0.091 (2.8) | 1.60 | +36.3 of +99.2 | 536 | 30.6 | 35% / 46% | 9% | 0% | $+200 |
| CVM monthly carry/value/mom | 2015-2017 +0.065 (0.3) | +0.077 (0.6) | 0.58 | -9.8 of +5.8 | 32 | 4.8 | 0% / 0% | 0% | 0% | $-33 |

## Rankings (separate axes; none of these is a deployable strategy)
- **Long-term profitability:** 1 C22 (only one that keeps +36 R without its top 5 dates, date-level t 1.6, but 2013-17 is negative:
  regime risk), 2 B23 (positive in both periods, but top-5 dependent), 3 C20 and 4 C12 (positive in both periods, date-level t ~1.1-1.2),
  5 CVM (positive, tiny), 6 B24, 7 B22 (negative without top dates).
- **Challenge completion:** 1 C22 (35% in 1 yr, 46% in 3 yrs), 2 C20 (38% in 3 yrs), 3 C12 / B22 / B24 (11-12%), 6 B23 (4%), 7 CVM (0%).
  CAUTION: part of C22's pass rate is variance (157 correlated legs a year, six per weekly bet). In the shared iid check a zero-edge
  stream passes 15% in 12 months at $25 and 32% at $50, but with 36-66% breach; C22's 9% breach says it is not pure luck in 2018-24,
  yet its 2013-17 period is negative.
- **Capital preservation:** 1 CVM and B23 (0% breach, max drawdown 4-5 R), 3 C20 (1%), 4 B24, B22 (0% breach but 18-44 R drawdowns),
  6 C12 (3%), 7 C22 (9% breach, 31 R drawdown).
- **First payout within 14 days:** 0% for every candidate (the earliest standard reward needs 10 business days after the first funded
  trade, after passing two phases).
- **Sustainable funded performance (expected net after the $32.99 fee, 3 yrs):** 1 C22 +$200, 2 C20 +$39, others negative.

## Bottom line
No recovered FX candidate qualifies. Every one either fails a separate early period (C22), depends on 3-5 dates (B22, B23, B24, C12,
C20), or is too small to matter (CVM). All 7 forward-shadow entries are now tagged WATCH-ONLY in the dashboard (no challenge or capital use).
