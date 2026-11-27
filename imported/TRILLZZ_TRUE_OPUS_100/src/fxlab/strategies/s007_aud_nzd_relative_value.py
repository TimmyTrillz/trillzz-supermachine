"""S007 — AUD vs NZD relative-value reversion (two-leg, dollar-neutral)."""
import math
from .common import allowed, mk

SPEC = {
    "id": "S007", "name": "AUDUSD/NZDUSD spread reversion", "family": "Cross-pair relative value",
    "hypothesis": "AUD and NZD share commodity, China and risk-sentiment exposure, so short-run divergence of "
                  "log(AUDUSD) - log(NZDUSD) from its 10-day mean tends to close within ~2 days.",
    "rationale": "Pairs trading of close substitutes earns a reversion premium (Gatev-Goetzmann-Rouwenhorst 2006). "
                 "AUD/NZD are among the most economically linked currency pairs; temporary divergences come from "
                 "idiosyncratic flows. Risk: genuine monetary-policy divergence (RBA vs RBNZ) makes the spread trend.",
    "features": "Timestamp-aligned closes of AUDUSD and NZDUSD; rolling 960-bar (~10 trading days) mean/std of the log spread.",
    "entry": "When z crosses above +z_in: SELL AUDUSD and BUY NZDUSD; below -z_in: BUY AUDUSD and SELL NZDUSD. "
             "Pair cooldown = hold_bars so both legs are flat before a new pair signal.",
    "exit": "Each leg: stop k_stop*ATRd, target k_tgt*ATRd, time exit hold_bars. Legs exit independently (interface limit).",
    "failure_regime": "Policy divergence (RBA/RBNZ surprises); trending spread; legs exiting asymmetrically.",
    "sources": "R011",
    "falsifier": "Combined two-leg after-cost P&L non-positive in either year.",
}

PARAMS = {"window": 960, "z_in": 2.0, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192}
VARIANTS = [
    {"window": 960, "z_in": 2.5, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192},
    {"window": 1920, "z_in": 2.0, "k_stop": 1.0, "k_tgt": 0.75, "hold_bars": 192},
]


def generate(ctx, p):
    A, N = ctx.data["AUDUSD"], ctx.data["NZDUSD"]
    nidx = ctx.idx["NZDUSD"]
    pairs = []  # (ia, in) aligned
    for ia, t in enumerate(A.ts):
        jn = nidx.get(t)
        if jn is not None:
            pairs.append((ia, jn))
    spread = [math.log(A.c[a]) - math.log(N.c[n]) for a, n in pairs]
    W = p["window"]
    out, last_sig, prev_z = [], -10 ** 9, None
    sx = sxx = 0.0
    for k, x in enumerate(spread):
        sx += x; sxx += x * x
        if k >= W:
            u = spread[k - W]; sx -= u; sxx -= u * u
        if k < W - 1:
            continue
        mu = sx / W; sd = max(sxx / W - mu * mu, 0.0) ** 0.5
        z = (x - mu) / sd if sd > 0 else 0.0
        a, n = pairs[k]
        crossed_up = prev_z is not None and prev_z <= p["z_in"] < z
        crossed_dn = prev_z is not None and prev_z >= -p["z_in"] > z
        prev_z = z
        if not (crossed_up or crossed_dn) or k - last_sig < p["hold_bars"]:
            continue
        if not (allowed(ctx, "AUDUSD", a) and allowed(ctx, "NZDUSD", n)):
            continue
        sa, sn = ("SELL", "BUY") if crossed_up else ("BUY", "SELL")
        atr_a, atr_n = ctx.atrd["AUDUSD"][a], ctx.atrd["NZDUSD"][n]
        out.append(mk("AUDUSD", a, sa, p["k_stop"] * atr_a, p["k_tgt"] * atr_a, p["hold_bars"]))
        out.append(mk("NZDUSD", n, sn, p["k_stop"] * atr_n, p["k_tgt"] * atr_n, p["hold_bars"]))
        last_sig = k
    return out
