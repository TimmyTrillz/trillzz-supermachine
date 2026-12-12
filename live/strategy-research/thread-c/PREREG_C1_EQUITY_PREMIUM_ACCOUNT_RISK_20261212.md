# Thread C, batch C1 — equity risk premium at account-level risk, judged on challenge outcomes
Written 2026-12-12 ~11:50 UTC, BEFORE computing any return from the files named below.

## Why this avenue (and why it is different)
Review of all past work (repo trillzz-supermachine, 68 branches; OPUS 1/True Opus/Codex imports; threads A and B, ~65,000
rules) shows two failure causes: (1) gross edge ~0 for timing rules, and (2) ideas with a real premium (CVM carry/value,
gold trend, NDX-TREND-VOL, XAU Donchian) killed as "size-infeasible" because every position had to fit a $25-40
per-trade stop. Cause (2) is fixable: risk can be budgeted at account level (target volatility + equity kill switch)
instead of per-trade stops. No thread has ever scored an index long position held as a premium (NDX-TREND-VOL was
killed at preflight on sizing, never scored). Thread A owns timing trend/carry rules; B owns intraday, events,
stocks, mean reversion, pairs, ML. C1 has NO timing signal: always long, only the size changes.

## Data (hashes in data/SHA256.txt and results/INPUT_SHA256.txt)
- D (discovery, choose sizing only): Shiller S&P 500 monthly (datasets/s-and-p-500 on GitHub), 1927-01..2009-12.
  Price-only. Known flaw: monthly AVERAGE prices understate volatility; therefore D only ranks variants, V decides.
- V (validation): MetaQuotes-Demo US500, US30, DE40 M15/daily bars -> daily 21:00-UTC-style closes, 2016-01..2024-12
  (true intraday from 2016; 2012-15 files are sparse daily bars and are NOT used).
- H (holdout, report only): Shiller S&P monthly 2025-01..2026-11.
- Rates: FRED 3-month interbank (data/fred_rates, US and EZ) 2009-2024; before 2009 Shiller 10-year yield (conservative proxy).

## Costs (base)
- Financing on longs: (3m rate + 2.5%/yr) x notional / 365 per calendar day. No dividend credit (conservative).
- Trading: spread US500 0.6 pt, US30 2.5 pt, DE40 1.5 pt + slippage 0.25 x spread, per unit, on every change in position.
  Stress: spread x2 and financing markup 3.5%.
- D: financing = Shiller 10y + 2.5%; trading cost 0.05% of traded notional.

## Variants (8, all counted)
Sizing S in {CONST, VM} x target annual vol T in {8%, 12%, 16%, 20%}.
- CONST: notional = equity x T / 16% (16% = assumed long-run index vol), reset monthly.
- VM (volatility-managed, Moreira & Muir 2017): notional = equity x T / sigma_hat, sigma_hat = annualised std of the last
  21 daily returns (V) or last 6 monthly returns x sqrt(12) (D), leverage cap 3 x T/16%. Reset monthly.

## Account rules simulated (FundedNext Stellar Lite $5k)
- Phase 1: close everything when equity >= $5,400 -> pass; phase 2 restarts at $5,000, target $5,200.
- Breach: equity <= $4,600, or day loss >= $200 (on daily closes; V adds a 1.25x intraday cushion: a day whose close-to-close
  loss x 1.25 >= $200 counts as breached).
- Own guard: flatten for the rest of the day if the day loss reaches $150 (V only, approximated on closes).
- A new attempt starts at every month start; each phase capped at 36 months; report pass within 12 and 24 months.

## Selection in D
Pick the one variant with the highest P(pass both phases within 24 months) subject to breach <= 20%.

## V pass criteria (all must hold for the chosen variant)
1. US500: P(pass both within 24 months) >= 50% over monthly starts 2016-01..2022-12.
2. US500 breach rate <= 20%.
3. Daily net return series of the chosen sizing on US500 2016-2024 has mean > 0 with one-sided stationary-bootstrap
   p < 0.05 (block 20 days, 10,000 draws).
4. Equal-weight IDX3 basket (US500, US30, DE40, each sized to T/sqrt(3)... i.e. basket vol-scaled to T): pass >= 40%.
5. Bull-market guard: re-run 1 with US500 daily returns shifted so that their mean equals D's net mean daily drift
   (removes the 2016-2024 bull-run luck). Pass >= 40%.
Labels: NO-GO, or VALIDATED-PENDING-OWNER (needs the owner's risk-policy decision because positions carry no per-trade
stop, plus demo forward test and FundedNext index swap/contract check). Only 8 variants -> 1 confirmatory test in V.
