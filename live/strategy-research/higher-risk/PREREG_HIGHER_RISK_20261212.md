# Pre-registration: higher-risk branch search — 2026-12-12 (written before any strategy result in this branch was seen)

## Scope and split with the $25 thread (no double counting)
Owner, 2026-12-12 01:49 UTC: run a second branch "where the risk per trade limit can be altered SENSIBLY" so results scale
(about double). This branch inherits PREREG_SEARCH_PROTOCOL_20261212.md (periods, costs, selection rules 1-6, labels)
EXCEPT where changed below. Agreed split (message from the $25 thread 2026-12-12 01:51 UTC):
- THIS branch: F7 time-of-day windows, F8 session opening-range breakout, F10 gaps (weekly FX/metal open gap, index
  overnight gap), G = gold (XAUUSD) multi-day swing rules on daily bars.
- $25 branch: F1-F6 and F9 on FX, silver and indices. Not tested here.
Variants here are counted separately; the multiple-testing correction runs over all of this branch's D-passers.

## Data (plumbing checked before writing: headers and bar spacing only)
MetaQuotes-Demo exports in trillzz-shared/data/mt5_hist_copy_20261212 (189 files, SHA256.txt there), server clock
UTC+2/+3 (EU DST), converted to UTC. FX/metals are M15 2010-2024. Indices: daily bars to 2016, hourly from 2017.
2025-26 R01 data stays sealed (held by the owner's laptop, not copied).

## Periods
- Time-of-day rules (F7, F8, F10 FX/metal weekly gap): D = 2015-01-01..2017-12-31 (clock verified from 2015 only).
- Gold daily swing (G): D = 2010-01-01..2017-12-31.
- Index overnight gap (F10i): daily bars, D = 2013-01-01..2017-12-31 (stop/target checked on daily high/low, stop
  assumed first when both are touched in one bar). Label INDEX-COSTS-UNVERIFIED.
- V = 2018-01-01..2024-12-31 for all. H = 2025-26 only for EURUSD/GBPUSD/AUDUSD/NZDUSD finalists, opened once.

## Symbols
F7/F8/F10: EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP XAUUSD XAGUSD. F10i: US500 US30 DE40. G: XAUUSD.

## Sizing (the change this branch exists for)
Risk budget B per trade. Lots = floor(B / risk_at_stop_per_0.01_lot) x 0.01 (lot step 0.01, min 0.01); skip the trade
as size_infeasible if that is 0. risk_at_stop includes round-trip commission, spread and stop slippage (same formula as
code/engine.py risk_usd_at_stop). Result unit R = net $ / B. The SEARCH is run at B = $50 (primary). Feasibility is also
logged at B = $25 so the gain from the higher budget is visible. R-expectancy is nearly budget-independent; the budget
changes (a) which trades can be taken and (b) pass/breach odds, measured below.

## Costs
Unchanged from PREREG_SEARCH_PROTOCOL_20261212.md (FX $7/lot/side, spread max(bar, table), slip 0.3/side + 1 pip on
stops, swaps; gold $0.35/oz RT min; silver/indices as stated there). Stress run as stated there. Costs scale with lots.

## Rule grids (every variant counted and logged)
Common: daily ATR(14) from 21:00-UTC daily bars known at the prior close. All entries at an M15 bar open; exits on M15
path (stop, target, or time). Long and short separate.
- F7 time-of-day: entry at UTC hour h in 0..23 (weekdays), hold H in {1,2,4} h, protective stop 0.5 x ATR. 10 sym x 24 x 3 x 2 = 1,440.
- F8 opening-range breakout: sessions Asia 00:00, London 07:00, NY 13:00 UTC; range = first N in {1,2} h; entry by
  stop order at range high (long) / low (short) within the next M in {3,6} h, one trade per session-direction; stop at
  the far side of the range or at mid-range {1.0, 0.5}; target {1R, 2R, none}; otherwise exit at range end + 8 h.
  10 x 3 x 2 x 2 x 2 x 3 x 2 = 1,440.
- F10 weekly gap (FX/metals): gap = first weekly bar open - Friday last close; trade if |gap| >= g x ATR, g in
  {0.10, 0.25, 0.50}; fade or follow; exit at {4 h, 24 h, gap-fill price (fade only, else 24 h)}; stop 0.5 x ATR beyond
  entry. 10 x 3 x 3 x 2 = 180 (follow+fill duplicates collapse to 24 h and are counted once: 150 distinct, 180 logged).
- F10i index overnight gap: gap = daily open - prior close, |gap| >= g x ATR, g in {0.25, 0.5, 1.0}; fade or follow;
  exit at close or (fade only) gap fill; stop 0.5 x ATR. 3 x 3 x 2 x 2 = 36.
- G gold swing (XAUUSD daily, entry next bar open after the signal close, one position at a time per variant):
  G1 Donchian N in {10,20,55} entry, exit on opposite M in {5,10,20} channel, stop k in {1.5,2,3} x ATR: 54.
  G2 MA cross (10/50, 20/100, 50/200), exit on reverse cross, stop {2,3} x ATR: 12.
  G3 RSI(2) pullback with SMA200 filter: entry RSI < t in {5,10,20} (long, short mirrored > 100-t), exit RSI crosses
  {50,70 (mirrored)} or N in {5,10} days, stop {2,3} x ATR: 48.
  G4 z-score(lookback {10,20}) reversion z in {1.5,2,2.5}, hold {3,5,10} days, stop {2,3} x ATR: 72.
  Total G = 186.
Grand total = 3,282 variants logged.

## Selection
Rules 1-6 of PREREG_SEARCH_PROTOCOL_20261212.md unchanged, applied in R at B = $50 (D: >= 40 trades, mean R > 0, t >= 2;
V: mean R > 0 base and stress, BH q = 0.10 over all D-passers in this branch, >= 30 V trades, >= 4/7 years positive;
>= 60% of grid neighbours positive in V; de-dup at daily P&L correlation 0.6; holdout at most 10 finalists).

## Challenge simulation (FundedNext Stellar Lite $5K, the hard limits)
Run on V-period trades of each survivor and of an equal-risk portfolio of survivors, at B in {$25, $37.5, $50, $75, $100}.
- Phase 1 target +$400, Phase 2 +$200 (fresh $5,000), closed trades only; >= 2 trading days per phase.
- Breach: equity <= $4,600 at any time, or day loss >= $200 (realized + floating + costs) from the day's start
  balance; server day = 00:00 server time (UTC+2/+3). Floating loss of a trade = its M15 max adverse excursion.
- Internal guard (part of the strategy, applied identically at every B): no new trade if that day's realized loss plus
  open risk plus the new trade's risk would exceed $180; open risk across trades capped at max(2B, $100) and <= $150.
- Starts: every trading day of V as a start date (overlapping windows), run forward on the actual trade sequence until
  pass both phases, breach, or 12 months. Also a 2,000-path block bootstrap (20-trading-day blocks of daily R).
- Report per B: P(pass both within 12 months), P(breach), P(neither), median days to pass, worst drawdown in $.
- Recommended B = the value with the highest P(pass both within 12 months) among B with P(breach) <= P(breach at $25)
  + 10 percentage points. If none clears selection, report the simulation for the best D-and-V-positive variants as
  ILLUSTRATIVE ONLY and say so.
- Quick Strike: share of trades whose exit falls in their entry M15 bar is reported (must be < 30%).

## Labels
As in the parent protocol. None of these is permission to trade: demo forward test, FundedNext symbol specs and MT5
parity remain required. Live risk above $25 needs the owner's explicit approval of a specific B.
