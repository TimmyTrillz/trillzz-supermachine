# Thread D batch D2: risk sizing and allocation rules for the risk engine (D-only research)
Written 2026-12-12 ~13:35 UTC, after D1 (NO-GO; D1 value-add rule kept K1 gap follow + E1 pre-FOMC; dropped K2 PEAD
(no 365-day value in OOS) and K3 breakout (= market drift: always-long control beats it, and its 20-day holds take slots
from K1)). No sizing variant below has been run before hashing.

## Streams (fixed)
S1 = K1 + E1 (the D1 bot). S2 = K1 + E1 + K2 (diagnostic). Windows 2022-24 (OOS) and 2018-24. Base and stress costs.

## Engine (mirrors Search A's reference risk engine limits)
Per-trade risk r fixed at entry; P&L = R x r. Entry refused if: open count >= max_open; total open risk + r > $150 (funded
3% rule, kept from day 1); realized-today loss + open risk + r > $160 (daily $200 - $40 buffer); balance - open risk - r <
$4,650. One position per symbol. Keep-alive on (min trade after 50 days idle). Daily loss and floor breaches checked on
realized P&L (floating = none, as v2 default) and, as stress, with every open trade at its stop.

## Sizing rules (12 configurations)
F25, F37.5, F50, F62.5, F75: fixed $ risk, max_open = floor(150 / r).
P50/25, P75/37.5: phase-aware: r1 in Phase 1, r1/2 in Phase 2 (P2 target is half).
C10, C15: cushion-scaled: r = min($75, x% of (balance - $4,650)), x = 10/15, floor $12.50.
T50: target-taper: $50, but cap r at (remaining-to-target + $25) so the last trade doesn't over-risk.
G50: $50, halve risk after 3 consecutive losses until a win (drawdown brake).
V50: $50 x clip(0.5, 1.5, 20-trade rolling mean |R| target 1 / realized |R|) (volatility targeting on the stream).

## Selection metric (decided now)
Primary: 365-day P(pass both phases) at OOS base, subject to breach+halted <= 10% under stress floating AND expected net
per attempt after the $32.99 fee > 0 under stress costs. Ties -> lower breach. The winning rule goes to Search A as the
engine spec. If nothing meets the breach cap, the spec is the highest-pass rule that does, labelled not deployable.
Note: FundedNext bans "gambling" (overleverage, all-in near limits); max risk tested is $75 = 1.5% per trade, $150 total.
