# C15: FX liquidity-shock fade with limit-order execution (pre-registered 2026-12-12, before any return was computed)
Follow-up to C10 (directive TB-EXEC-003: "continue C10: liquidity-shock reversal, executable short-horizon dislocations").
C10 found a real but small reversal after 3-sigma 15-min shocks (crosses, thin volume: gross +0.022 R, ~1 pip, twin
p < 0.001) that market orders cannot capture (cost ~0.12 R). Liquidity providers are paid the spread; a fade placed as a
LIMIT order at or beyond the shock close earns the spread on entry (and on a limit take-profit) instead of paying it.
Registry check: no lane or registry entry has tested limit/pending-order execution; all prior tests use market fills.
Adverse selection is modelled: a limit fills only if price trades THROUGH it.

Shock: identical to C10 family L (|z| >= k, k 3 or 4; volume all or thin vr < 1.25; UTC hour 07-18; weekday; not first
4 h of week; ForexFactory High-impact news -15/+30 min excluded where covered, to 2023-03). S = |close_s - open_s|.
Order: fade side. Up-shock: SELL LIMIT at P = close_s + x*S; down-shock: BUY LIMIT at P = close_s - x*S; x 0 or 0.25.
Valid for bars s+1 and s+2, then cancelled.
Fill (BID bars, spread sp = max(bar spread_points, table) pips; stress x1.5):
- sell limit fills when bar BID high >= P + 0.2 pip; buy limit fills when bar BID low <= P - sp - 0.2 pip (ask <= P).
Exits: stop 0.5 x daily ATR20 from P (market; long stop when BID low <= stop, fill stop - slip; short stop when BID high
>= stop - sp, fill at stop + slip); TP option "tp" = limit at P -/+ 0.5*S (short TP fills when BID low <= TP - sp - 0.2
pip; long TP when BID high >= TP + 0.2 pip); otherwise time exit at the open of the 4th bar after the fill bar at
market (long sells BID; short buys BID + sp). Conservative intrabar rules: in the fill bar only the stop can trigger;
if stop and TP are both reachable in one bar, the stop is taken. Slip 0.3 pip (stress 0.5) on market exits only.
Commission $7/lot/side. R = net P&L / stop distance. $37.50 sizing, skip unsizable. One position per pair.
Variants: 2 units (FX7, X10) x 2 k x 2 vol x 2 x x 2 exits = 32. Holm over 32. D 2010-17, V 2018-24, 2025+ sealed.
Gates as C10. Survivor robustness: fill threshold 0.5 pip through, spread x2, drop top 5%, drop best pair, V to 2023-03.
Limitation stated up front: M15 bars cannot show queue position or the order of intrabar moves; a survivor would need
tick-data or demo forward confirmation before it counts.
