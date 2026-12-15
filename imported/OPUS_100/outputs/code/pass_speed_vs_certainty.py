"""MATHS ONLY (no strategy returns): FundedNext Stellar Lite (+8% then +4%, static -8% each phase) for a steady edge of a given
annual Sharpe at different account swing sizes. Monthly normal steps, 20,000 runs, fixed seed. Daily 4% limit, own 6% stop,
minimum lots and inactivity rules are NOT modelled, so results are optimistic."""
import random, math, json
random.seed(20261215); OUT = {}
def run(sr, vol, months=360, n=20000):
    mu, sd = sr * vol / 12, vol / math.sqrt(12); t = []; f = []
    for _ in range(n):
        ph, e = 1, 0.0
        for m in range(1, months + 1):
            e += random.gauss(mu, sd)
            if e <= -8: f.append(m); break
            if ph == 1 and e >= 8: ph, e = 2, 0.0
            elif ph == 2 and e >= 4: t.append(m); break
    t.sort(); p = lambda k: round(sum(x <= k for x in t) / n, 3)
    return dict(pass_6m=p(6), pass_12m=p(12), pass_60m=p(60), pass_ever_30y=p(360), fail_12m=round(sum(x <= 12 for x in f) / n, 3), fail_ever=round(len(f) / n, 3), median_months_if_pass=t[len(t)//2] if t else None)
for sr in (0.0, 0.42, 1.0, 2.0):
    for vol in (3, 6, 12, 20):
        OUT[f"sharpe{sr}|swing{vol}%"] = r = run(sr, vol); print(sr, vol, r)
json.dump(OUT, open("outputs/dev/pass_speed_vs_certainty.json", "w"), indent=1)
