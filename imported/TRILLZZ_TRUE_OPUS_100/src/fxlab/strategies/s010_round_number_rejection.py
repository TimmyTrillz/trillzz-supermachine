"""S010 — Rejection at big-figure round numbers (take-profit order clustering)."""
import math
from .common import allowed, mk

SPEC = {
    "id": "S010", "name": "Big-figure first-touch rejection", "family": "Order clustering at round numbers",
    "hypothesis": "On the first touch of a big figure (e.g. 1.0800) after an approach, price tends to bounce away "
                  "because take-profit orders cluster exactly at round numbers.",
    "rationale": "Osler (2000, FRBNY EPR; 2003, JF) uses actual dealer order books: take-profit orders cluster at "
                 "round numbers (reversals), stop-loss orders cluster just beyond them (acceleration). A tight stop "
                 "just beyond the figure is the logical exit if the level breaks.",
    "features": "Bar high/low/close relative to the nearest 0.0100 multiple; prior 8-bar extremes.",
    "entry": "SELL if bar high reaches within 1 pip of figure F above, close >= 3 pips below F, and the prior 8 bars' highs "
             "were all >= 3 pips below F (first touch). Mirror for BUY at a figure below.",
    "exit": "Stop stop_pips (i.e. a few pips beyond the figure), target tgt_pips, time exit hold_bars.",
    "failure_regime": "Trending sessions where figures are run through (stop-loss cascades); spread cost on small targets.",
    "sources": "R015;R016",
    "falsifier": "After-cost P&L non-positive; or rejection no better than random first-touch of non-round levels.",
}

PARAMS = {"step": 0.0100, "stop_pips": 10, "tgt_pips": 15, "hold_bars": 8, "lookback": 8}
VARIANTS = [
    {"step": 0.0050, "stop_pips": 10, "tgt_pips": 15, "hold_bars": 8, "lookback": 8},
    {"step": 0.0100, "stop_pips": 14, "tgt_pips": 20, "hold_bars": 16, "lookback": 8},
]

PIP = 0.0001


def generate(ctx, p):
    out = []
    st, LB = p["step"], p["lookback"]
    for s, b in ctx.data.items():
        for i in range(LB, b.n):
            if not allowed(ctx, s, i):
                continue
            up = math.ceil(b.c[i] / st - 1e-9) * st  # nearest figure at/above close
            dn = math.floor(b.c[i] / st + 1e-9) * st
            prior_h = max(b.h[i - LB:i]); prior_l = min(b.l[i - LB:i])
            if b.h[i] >= up - 1 * PIP and b.c[i] <= up - 3 * PIP and prior_h <= up - 3 * PIP:
                out.append(mk(s, i, "SELL", p["stop_pips"], p["tgt_pips"], p["hold_bars"]))
            elif b.l[i] <= dn + 1 * PIP and b.c[i] >= dn + 3 * PIP and prior_l >= dn + 3 * PIP:
                out.append(mk(s, i, "BUY", p["stop_pips"], p["tgt_pips"], p["hold_bars"]))
    return out
