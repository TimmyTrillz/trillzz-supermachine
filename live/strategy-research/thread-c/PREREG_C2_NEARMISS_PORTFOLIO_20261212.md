# Thread C batch C2: one portfolio of the lanes' near-misses, scored only on fresh out-of-universe stocks
Written 2026-12-12 ~12:10 UTC, BEFORE any out-of-universe (OOU) data or ledger exists or is seen (B: data is hours away).
Approved by the coordinator 12:00 UTC. Thread C has not seen any OOU result.

## Why
Each near-miss below was positive in its own discovery AND validation periods, but failed mainly on trade count
(too few trades for significance, and too few to pass a challenge alone). One account can run all of them at once.
C2 tests whether the combined stream is a real, deployable edge, using only data none of the rules were chosen on.

## Components (frozen now, from their source preregs; no parameter is chosen on OOU data)
- K1 stock gap follow-through (B, PREREG_HR_BATCH9_GAP_CONTINUATION): g = 1.0 ATR, opening range R = 30 min, no volume
  filter, hold = same-day cash close (the batch-8 J3 near-miss form). Taken from B's ledger LEDGER_HR_B9_GC_v1_<costs>.csv.
- K2 PEAD follow ($25 batch 9, PREREG_BATCH9_STOCK_EVENTS family E): event day |open - prior close| > 1.5 x ATR20 with
  volume filter v = 3, enter in the gap direction, hold T = 10 days, stop k = 3 ATR. Run by thread C with that thread's
  code (search/search_b9.py logic) on the OOU set, with the batch-8 stock cost pack.
- K3 long trend breakout (A, PREREG_BATCH15_US_TREND_OOU rule R4): T2 long, N = 100, T = 20, k = 3. Taken from A's U-all
  ledger, or re-run with A's batch-11 code if no ledger is saved.
- CONTROL (survivorship check): A's batch-15 control C (long every Monday, T = 20, k = 3) on the same OOU set.

## Data and costs
OOU set = B's export (MetaQuotes-Demo US stock CFDs, M15 2015-2024, excluding US13, GOOGL and ETFs, >= 2 full years).
Location: data/mt5_us_oou/. Costs = each component's own prereg cost pack (base and stress). Risk $37.50 per trade, R = net / 37.50.

## Portfolio rule (one configuration)
Merge K1-K3 signals in time order. Equal $ risk per trade. At most 5 open positions (5 x $37.50 < $200 daily limit) and
one position per stock. If a slot or the stock is taken, skip the new signal (first come, first served; same-timestamp
ties in order K1, K2, K3).

## Gates (all must hold)
G1 portfolio mean net R > 0 under base AND stress, t >= 2.0 with month-clustered standard errors.
G2 beats the control: portfolio mean R minus control mean R > 0, Welch t >= 1.5.
G3 >= 7 of 10 calendar years positive.
G4 every component's mean R within the portfolio >= 0 (no losing passenger).
G5 shared/challenge_sim.py bootstrap, 365-day horizon, at $37.50: P(pass both phases) >= 50% and breach <= 20%
   (also report $25 and replay from monthly starts).
G6 report the share of trades in stocks FundedNext lists (deployability; not a gate).
If G1-G5 pass: one sealed 2025+ holdout run (B's V2 data, used once). Pass = mean R > 0 at base costs.
Labels: NO-GO / RESEARCH-CANDIDATE (G1-G5 + holdout). Even then a demo forward test is still required, plus the owner's
live risk decision. Only one configuration is tested, so no further multiple-testing correction applies. The component
searches' own trial counts are reported next to the result.
