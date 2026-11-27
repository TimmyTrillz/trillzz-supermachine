"""S005 — Compressed Asian range breakout at the London liquidity arrival."""
from .common import allowed, mk, day_bar

SPEC = {
    "id": "S005", "name": "Compressed Asian-range breakout at London open", "family": "Compression / expansion + session liquidity",
    "hypothesis": "When the Asian session range is narrow relative to daily ATR, a London-morning close outside that range "
                  "starts a directional move that continues for the rest of the European/US day.",
    "rationale": "Intraday FX volatility has a strong deterministic session pattern and volatility clusters "
                 "(Andersen-Bollerslev 1998; Ito-Hashimoto 2006). The London open is when European order flow and "
                 "information accumulated overnight arrive; Osler (2003) shows stop-loss orders cluster just beyond "
                 "recent extremes, so a break of a tight range can trigger stop cascades.",
    "features": "High/low of broker 02:00-09:45 bars (Tokyo/Sydney session), ATRd, bar closes 10:00-12:45 broker.",
    "entry": "Asian width <= max_width_atr*ATRd. First completed bar between 10:00 and 12:45 broker whose close is beyond "
             "the range by >= 0.05*ATRd -> trade in breakout direction. One trade per symbol per day.",
    "exit": "Stop = clamp(width, 0.3, 1.0)*ATRd from entry; target = tgt_mult*stop; time exit at ~22:45 broker.",
    "failure_regime": "False breaks (stop runs that reverse); quiet summer/holiday sessions; news-driven US afternoon reversals.",
    "sources": "R009;R002;R004",
    "falsifier": "Breakout direction has no after-cost edge vs random entries with the same exits.",
}

PARAMS = {"max_width_atr": 0.6, "tgt_mult": 1.5, "buffer_atr": 0.05}
VARIANTS = [
    {"max_width_atr": 0.45, "tgt_mult": 1.5, "buffer_atr": 0.05},
    {"max_width_atr": 0.6, "tgt_mult": 2.5, "buffer_atr": 0.05},
]


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        done_day = None
        for i in range(b.n):
            t = b.ts[i]
            if not (10 <= t.hour <= 12) or t.date() == done_day or not allowed(ctx, s, i):
                continue
            a, z = day_bar(ctx, s, i, 2, 0), day_bar(ctx, s, i, 9, 45)
            if a is None or z is None or z - a < 24:  # need a nearly complete Asian session (>= 25 of 32 bars)
                continue
            hi = max(b.h[a:z + 1]); lo = min(b.l[a:z + 1])
            atr = ctx.atrd[s][i]
            width = (hi - lo) / 0.0001
            if width > p["max_width_atr"] * atr:
                done_day = t.date(); continue
            buf = p["buffer_atr"] * atr * 0.0001
            side = "BUY" if b.c[i] > hi + buf else ("SELL" if b.c[i] < lo - buf else None)
            if side is None:
                continue
            stop = min(max(width, 0.3 * atr), 1.0 * atr)
            hold = max(4, 92 - (t.hour * 4 + t.minute // 15) - 1)  # exit around broker 22:45
            out.append(mk(s, i, side, stop, p["tgt_mult"] * stop, hold))
            done_day = t.date()
    return out
