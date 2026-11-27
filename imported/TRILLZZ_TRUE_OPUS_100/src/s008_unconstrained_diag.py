"""S008 post-defect correction: UNCONSTRAINED diagnostic (added after the v8 seal; not preregistered; used for no decision).
Engine v6 paths, 0.01 lot per leg, no account limits -- the same setting in which the invalid original S008 figures were
produced -- so the corrected two-leg basket can be compared like for like. Writes outputs/v8/S008_UNCONSTRAINED_DIAG.json."""
import json, math, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.engine import BASE, STRESS
from fxlab import engine_v4 as E4, engine_v6 as E6
from fxlab.strategies.common import Context
from replay_v8 import load

ctx = Context(); p = E4.PreparedV4(ctx.data); out = {}
for sid in ("S008", "S008R", "S008R_V1CMP"):
    sigs = load(ctx, sid)
    for cost in (BASE, STRESS):
        res, _ = E6.run(p, sigs, cost, sid)
        cl = [r for r in res if r.status == "CLOSED"]
        wk = defaultdict(float)
        for r in cl:
            wk[ctx.data[r.symbol].ts[r.sig_i]] += r.realised_usd
        u = list(wk.values()); n = len(u); m = sum(u) / n
        sd = (sum((x - m) ** 2 for x in u) / (n - 1)) ** 0.5
        y = lambda yr: sum(r.realised_usd for r in cl if ctx.data[r.symbol].ts[r.sig_i].year == yr)
        out[f"{sid}|{cost.name}"] = {"closed_legs": len(cl), "weekly_units": n, "open_at_end": sum(1 for r in res if r.status == "OPEN_AT_DATA_END"),
                                     "realised": sum(u), "2023": y(2023), "2024": y(2024), "unit_t": m / (sd / math.sqrt(n)),
                                     "pf": sum(x for x in [r.realised_usd for r in cl] if x > 0) / -sum(x for x in [r.realised_usd for r in cl] if x < 0)}
        print(sid, cost.name, {k: round(v, 2) for k, v in out[f"{sid}|{cost.name}"].items()})
json.dump(out, open(os.path.join(ROOT, "outputs", "v8", "S008_UNCONSTRAINED_DIAG.json"), "w"), indent=1)
