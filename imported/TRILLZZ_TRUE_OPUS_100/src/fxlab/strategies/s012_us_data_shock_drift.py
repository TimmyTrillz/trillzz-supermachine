"""S012: continuation after an abnormal price shock at the US 08:30 ET data-release time."""
from datetime import datetime, timedelta

from .common import allowed, mk
from .s011_fomc_short_usd import _broker_from_ny

SPEC = {
    "id": "S012", "name": "US 08:30 data-shock continuation", "family": "Macro news transmission / post-news drift",
    "hypothesis": "When the 08:30 ET bar shows an abnormally large directional move (a data surprise, as revealed by "
                  "price itself), the move continues over the next two hours as order flow keeps transmitting the news.",
    "rationale": "Evans & Lyons (2008, JFE) find roughly two-thirds of macro news' effect on DM/$ arrives via subsequent "
                 "order flow rather than the instant repricing, i.e. adjustment is not fully instantaneous. CONTRARY: "
                 "Andersen-Bollerslev-Diebold-Vega (2003, AER) find surprises produce quick jumps in the conditional "
                 "mean, which implies little drift. This strategy tests which dominates in 2023-24 at M15 resolution.",
    "features": "Range and body of the bar starting 08:30 ET (broker 15:30, or 14:30 in DST-mismatch weeks); median "
                "range of the same clock bar over the prior 20 trading days; daily ATR.",
    "entry": "Shock if range >= k_shock * prior-20-day median range of that clock bar AND |close-open| >= 0.5*range. "
             "Side = sign(close-open). Decision on the completed 08:30 bar, fill at 08:45 ET bar open.",
    "exit": "Stop 0.5*ATRd, target 0.75*ATRd, time exit after hold_bars.",
    "failure_regime": "Knee-jerk reversals (positioning), revisions/second-line data in the same release, 10:00 ET data.",
    "sources": "R021;R022",
    "falsifier": "Zero-cost post-shock return in the shock direction not positive; BASE net <= 0 in either year.",
    "support": "INDIRECT (Evans-Lyons: order-flow transmission over time; DM/$ 1990s). Directly CONTRADICTED at the "
               "minute level by ABDV 2003. Continuation at a 2-hour horizon on retail M15 bars is an unsupported assumption.",
}

PARAMS = {"k_shock": 3.0, "hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.75}
VARIANTS = [
    {"k_shock": 2.0, "hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.75},
    {"k_shock": 3.0, "hold_bars": 16, "k_stop": 0.5, "k_tgt": 0.75},
]


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        days = ctx.days[s]
        hist = []  # prior ranges of the 08:30-ET bar (completed days only)
        for dd in days:
            d = dd["date"]
            if d.weekday() >= 5:
                continue
            t = _broker_from_ny(d, 8, 30)
            i = ctx.idx[s].get(t)
            if i is None:
                continue
            rng = (b.h[i] - b.l[i]) / 0.0001
            body = (b.c[i] - b.o[i]) / 0.0001
            if len(hist) >= 20:
                med = sorted(hist[-20:])[10]
                if med > 0 and rng >= p["k_shock"] * med and abs(body) >= 0.5 * rng and allowed(ctx, s, i):
                    atr = ctx.atrd[s][i]
                    out.append(mk(s, i, "BUY" if body > 0 else "SELL", p["k_stop"] * atr, p["k_tgt"] * atr,
                                  p["hold_bars"]))
            hist.append(rng)  # appended AFTER the decision: today's bar never enters its own baseline
    return out
