# Batch 13 pre-registration — near-miss fix: trend entries with trailing (chandelier) exits, $37.50 research (2026-12-12)
Written before any batch-13 statistic. Diagnosis of near-misses 1-3 (batches 11-12): long-horizon trend entries were
positive in both periods but exited on fixed 20-60 day timers, which caps the winners trend-following relies on.
Fix: replace the time exit with a chandelier trailing stop. Everything else (data, costs, entry floors, $37.50 sizing,
0.01-lot minimum, max 2 open per basket, periods D <2022 / V 2022-2024 as batch 12) is unchanged.
Exit rule: initial stop k x ATR20 at entry (k 3, 5); trailing stop = highest close since entry - m x ATR20_entry
(m 3, 5, 8) for longs (mirror for shorts); stop = the tighter of the two; maximum hold 250 days.
Entries:
- E1 Donchian breakout N 50/100/200, side long / short.
- E2 X1 cross-asset ranking (N 120/250, long / long-short, top 2 each Monday), ALL44 only.
Universe ALL44 (FX18, metals, IDX7 true-M15 years, US13, CRYPTO4). E1 per symbol (not crypto), per class, ALL44.
Selection exactly as batch 12. US13 flagged for survivorship.
