# Thread D batch D1: one multi-strategy bot from existing components (portfolio construction only)
Written 2026-12-12 ~13:10 UTC. Component streams have been generated and their stand-alone means seen (they are the lanes'
published near-misses); NO combined/portfolio result has been computed before this file was hashed.

## Components (frozen rules, regenerated with the lanes' own code or the cross-checked re-implementation)
- K1 gap follow (B J3/batch 9 near-miss, g1.0 ATR, 30-min opening range, hold to close), US13, from thread C's independent
  C8 ledgers (no Monday bug). Base / stress cost packs from C8.
- K2 PEAD follow (batch 9: gap > 1.5 ATR and volume > 3x median, 10-day hold, 3 ATR stop), US13, lane A code.
- K3 long 100-day breakout (batch 11/15 R4: T=20, k=3), US13, lane A code.
- E1 pre-FOMC drift (B-NM4: long US500 and US30 19:00 UTC the day before a scheduled FOMC statement to 13:45 ET, 1 ATR stop).
- CTL always-long control (long every Monday, T=20, k=3, US13): never part of the bot; used to test whether K3 adds value
  beyond plain US mega-cap drift.
Not available as trade lists today: CVM (source ledger not in this container; ~$61/yr, negligible R), crypto (data on laptop),
out-of-universe stock versions (B's export pending). They join in D2 when they exist.

## Central risk engine (one configuration)
Merge all signals in time order; equal $37.50 risk per trade; max 4 open; one position per symbol; first come first served
(ties K1, E1, K2, K3). Entry guard = challenge_sim v2 guard (skip a new entry if its worst case would break $200 daily or the
$4,600 floor). Keep-alive trade every 50 days without a trade (v2 keepalive=True). Risk $25 version: max 6 open.

## Scoring windows
OOS window = 2022-01-01..2024-12-31 (the V window of every stock component; E1's V starts 2021 for B, we use 2022 to align).
Also report 2018-2024 (E1 availability) as a robustness view; that period includes the components' selection years.

## Outputs
Net $, max drawdown $, trades/month, mean R, month-clustered t, per-component mean R inside the portfolio, daily-R
correlation matrix between components, challenge_sim v2 bootstrap (3-month blocks, n=1000) at $37.50 and $25, 365 and
1,095 days: pass, breach, halted, inactive, unfinished, median days to funded, expected net per attempt after the $32.99 fee.

## Value-add rule (each component must earn its place)
Leave-one-out: drop each component in turn. A component stays only if removing it lowers 365-day pass odds at $37.50
(base costs) by >= 1 point AND its in-portfolio mean R under stress is >= 0. K3 must also beat CTL: swapping K3 for CTL must
not raise pass odds; if it does, K3's contribution is labelled market drift, not edge.

## Verdict labels
DEPLOYABLE-CANDIDATE: OOS 365-day pass >= 50%, breach+halted <= 20%, positive expected net after fee, under BOTH cost packs,
and K3 beats CTL. Then: sealed 2025-26 run once (owner approval needed) and demo forward test. Otherwise NO-GO, with the
gap to target stated (R/year needed vs delivered).
