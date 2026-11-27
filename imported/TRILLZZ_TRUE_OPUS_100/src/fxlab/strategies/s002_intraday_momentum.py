"""S002 — Intraday momentum: London-open first half-hour return predicts late-NY-session return."""
from .common import allowed, mk, day_bar

SPEC = {
    "id": "S002", "name": "London-open half-hour -> late-session momentum", "family": "Intraday momentum",
    "hypothesis": "The sign of the first 30 minutes after the London open predicts the return of the last hour before "
                  "the NY equity close (broker 22:00-22:59).",
    "rationale": "Elaut-Frommel-Lampaert (2018) find a positive first-half-hour / last-half-hour relation in an FX market "
                 "with explicit hours, linked to liquidity providers' aversion to overnight inventory and to informed "
                 "trading; Gao-Han-Li-Zhou (2018) show the analogous effect in US equities. The London open is the "
                 "largest liquidity arrival; late-day position squaring may push in the same direction.",
    "features": "Bars 10:00 and 10:15 broker (London 08:00-08:30, fixed under EU-DST broker clock); 20-day ATRd.",
    "entry": "Signal on completed 21:45 bar; side = sign(close(10:15) - open(10:00)); require |r1| >= min_r1_atr*ATRd.",
    "exit": "Time exit after 4 bars (22:00-22:45 bars), stop 0.5*ATRd, target 1.0*ATRd.",
    "failure_regime": "Days dominated by US macro news (direction resets at 15:30 broker); thin late-session liquidity.",
    "sources": "R007;R008",
    "falsifier": "No positive after-cost P&L, or zero-cost diagnostic itself non-positive (no predictability at all).",
}

PARAMS = {"min_r1_atr": 0.10, "hold_bars": 4, "k_stop": 0.5, "k_tgt": 1.0}
VARIANTS = [
    {"min_r1_atr": 0.20, "hold_bars": 4, "k_stop": 0.5, "k_tgt": 1.0},
    {"min_r1_atr": 0.10, "hold_bars": 8, "k_stop": 0.5, "k_tgt": 1.0},
]


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        for i in range(b.n):
            t = b.ts[i]
            if not (t.hour == 21 and t.minute == 45) or not allowed(ctx, s, i):
                continue
            a, c = day_bar(ctx, s, i, 10, 0), day_bar(ctx, s, i, 10, 15)
            if a is None or c is None:
                continue
            r1 = (b.c[c] - b.o[a]) / 0.0001
            atr = ctx.atrd[s][i]
            if abs(r1) < p["min_r1_atr"] * atr:
                continue
            out.append(mk(s, i, "BUY" if r1 > 0 else "SELL", p["k_stop"] * atr, p["k_tgt"] * atr, p["hold_bars"]))
    return out
