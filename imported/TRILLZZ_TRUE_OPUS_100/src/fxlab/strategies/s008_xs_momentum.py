"""S008 — Cross-sectional currency momentum across AUD, NZD, EUR, GBP (vs USD)."""
from .common import allowed, mk

SPEC = {
    "id": "S008", "name": "Weekly cross-sectional currency momentum", "family": "Relative strength (cross-sectional)",
    "hypothesis": "Among the four non-USD currencies, the past-month winner outperforms the past-month loser over the "
                  "following week.",
    "rationale": "Menkhoff-Sarno-Schmeling-Schrimpf (2012) find a winner-minus-loser currency spread up to ~10% p.a., "
                 "partly eaten by costs, consistent with under-/over-reaction and limits to arbitrage. Long winner / "
                 "short loser is roughly dollar-neutral, unlike S001.",
    "features": "Completed broker-day closes of all four pairs; ATRd per pair.",
    "entry": "Every Monday, decision on the completed 09:45 broker bar. Rank 20-day returns (completed days). "
             "BUY top-ranked pair, SELL bottom-ranked pair. Require spread between them >= 1.0 average ATRd.",
    "exit": "Each leg stop 2.5*ATRd, target 5*ATRd, time exit 480 bars (~1 week of M15 bars).",
    "failure_regime": "Momentum crashes at turning points; only four assets so ranking is noisy.",
    "sources": "R012",
    "falsifier": "Two-leg after-cost P&L non-positive in either year.",
}

PARAMS = {"lookback_days": 20, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0}
VARIANTS = [
    {"lookback_days": 60, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0},
    {"lookback_days": 5, "k_stop": 2.5, "k_tgt": 5.0, "hold_bars": 480, "min_gap_atr": 1.0},
]


def generate(ctx, p):
    out = []
    E = ctx.data["EURUSD"]
    L = p["lookback_days"]
    for i in range(E.n):
        t = E.ts[i]
        if not (t.weekday() == 0 and t.hour == 9 and t.minute == 45):
            continue
        rets, ok = {}, True
        for s in ctx.data:
            j = ctx.idx[s].get(t)
            if j is None or not allowed(ctx, s, j):
                ok = False; break
            days, k = ctx.days[s], ctx.dob[s][j]
            if k - 1 - L < 0:
                ok = False; break
            rets[s] = ((days[k - 1]["c"] / days[k - 1 - L]["c"]) - 1.0, j, ctx.atrd[s][j], days[k - 1]["c"])
        if not ok:
            continue
        ranked = sorted(rets.items(), key=lambda kv: kv[1][0])
        lo, hi = ranked[0], ranked[-1]
        # gap in pips-equivalent: return difference * price / pip vs mean ATR
        gap = (hi[1][0] - lo[1][0]) * ((hi[1][3] + lo[1][3]) / 2) / 0.0001
        if gap < p["min_gap_atr"] * (hi[1][2] + lo[1][2]) / 2:
            continue
        for (s, (r, j, atr, _)), side in ((hi, "BUY"), (lo, "SELL")):
            out.append(mk(s, j, side, p["k_stop"] * atr, p["k_tgt"] * atr, p["hold_bars"]))
    return out
