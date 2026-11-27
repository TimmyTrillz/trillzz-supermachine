"""S006 — Low-liquidity Asian-session mean reversion (inventory-driven liquidity provision)."""
from .common import allowed, mk
from ..indicators import rolling_mean_std

SPEC = {
    "id": "S006", "name": "Asian-session band fade", "family": "Range reversion / liquidity provision",
    "hypothesis": "During Asia-Pacific hours, with no major-centre news flow, large deviations from the recent mean are "
                  "mostly temporary inventory/liquidity shocks that partly revert within a few hours.",
    "rationale": "Short-horizon FX returns show reversal where price moves reflect liquidity demand rather than "
                 "information; activity and information flow are lowest outside London/NY hours (Ito-Hashimoto 2006). "
                 "Dealers who absorb flow are compensated by subsequent reversal.",
    "features": "Rolling n-bar mean/std of close (causal), bar close, ATRd.",
    "entry": "Signal bars with broker time 02:00-08:45 only. If close > mean + k*std -> SELL; close < mean - k*std -> BUY. "
             "Require std*k >= 0.08*ATRd (ignore microscopic bands).",
    "exit": "Target = distance to mean at signal (min 3 pips); stop = stop_mult*target; time exit hold_bars.",
    "failure_regime": "Asia-session news (RBA/RBNZ/BoJ decisions, China data) producing trends; 2022-style trend markets.",
    "sources": "R002;R010",
    "falsifier": "After-cost P&L negative; zero-cost diagnostic not positive.",
}

PARAMS = {"n": 32, "k": 2.0, "stop_mult": 1.5, "hold_bars": 12}
VARIANTS = [
    {"n": 32, "k": 2.5, "stop_mult": 1.5, "hold_bars": 12},
    {"n": 64, "k": 2.0, "stop_mult": 1.5, "hold_bars": 12},
]


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        m, sd = rolling_mean_std(b.c, p["n"])
        for i in range(b.n):
            t = b.ts[i]
            if not (2 <= t.hour <= 8) or m[i] is None or not allowed(ctx, s, i):
                continue
            atr = ctx.atrd[s][i]
            if sd[i] * p["k"] / 0.0001 < 0.08 * atr:
                continue
            dev = (b.c[i] - m[i]) / 0.0001
            if dev > p["k"] * sd[i] / 0.0001:
                side = "SELL"
            elif dev < -p["k"] * sd[i] / 0.0001:
                side = "BUY"
            else:
                continue
            tgt = max(3.0, abs(dev))
            out.append(mk(s, i, side, p["stop_mult"] * tgt, tgt, p["hold_bars"]))
    return out
