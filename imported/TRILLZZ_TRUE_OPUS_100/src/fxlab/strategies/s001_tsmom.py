"""S001 — Time-series momentum (multi-day trend persistence), per pair."""
from .common import allowed, mk

SPEC = {
    "id": "S001", "name": "Daily time-series momentum", "family": "Trend persistence (time-series)",
    "hypothesis": "A pair's own past multi-week return sign predicts its next-week return sign.",
    "rationale": "Moskowitz-Ooi-Pedersen (2012) document time-series momentum in currency futures; proposed causes are "
                 "slow information diffusion and under-reaction followed by delayed over-reaction, and hedging-demand "
                 "flows that move gradually. Edge could persist because it is a risk/behavioural premium that "
                 "pays off in trending macro regimes and loses in choppy ones (limits to arbitrage).",
    "features": "Completed broker-day closes; 20-day daily ATR (completed days only).",
    "entry": "Once per day, decision on the completed 09:45 broker bar (just before London open). "
             "Side = sign(close of previous completed day - close L completed days before). No trade if |ret| < 0.5*ATRd.",
    "exit": "Stop = k_stop*ATRd, target = k_tgt*ATRd, time exit after hold_bars.",
    "failure_regime": "Range-bound, mean-reverting years; sharp policy reversals; costs if re-entry is frequent.",
    "sources": "R001",
    "falsifier": "Non-positive after-cost P&L in both 2023 and 2024, or t-stat < 1 across both years.",
}

PARAMS = {"lookback_days": 20, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5}
# Pre-registered sensitivity variants (reported, never used to select):
VARIANTS = [
    {"lookback_days": 60, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5},
    {"lookback_days": 10, "k_stop": 2.0, "k_tgt": 4.0, "hold_bars": 480, "min_move_atr": 0.5},
]


def generate(ctx, p):
    out = []
    L = p["lookback_days"]
    for s, b in ctx.data.items():
        days, dob = ctx.days[s], ctx.dob[s]
        for i in range(b.n):
            t = b.ts[i]
            if not (t.hour == 9 and t.minute == 45) or not allowed(ctx, s, i):
                continue
            k = dob[i]  # today's index; completed days are < k
            if k - 1 - L < 0:
                continue
            ret = (days[k - 1]["c"] - days[k - 1 - L]["c"]) / 0.0001
            atr = ctx.atrd[s][i]
            if abs(ret) < p["min_move_atr"] * atr:
                continue
            out.append(mk(s, i, "BUY" if ret > 0 else "SELL", p["k_stop"] * atr, p["k_tgt"] * atr, p["hold_bars"]))
    return out
