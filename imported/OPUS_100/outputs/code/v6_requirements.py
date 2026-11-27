"""Requirement math (no market data): what trade rate and expectancy a strategy needs to pass FundedNext Stellar Lite $5k
(+8% then +4%) within 6 months under ACCOUNT_C v6. 1R = 0.8% = $40. Fail line = v6 own total stop 6% ($300 = 7.5R) per phase
(the firm's 8% is looser). Outcomes: 4R take-profit vs 1R stop (+4 / -1 R, minus cost_R), win rate set by expectancy.
Monte Carlo, 20,000 runs per cell, fixed seed."""
import random, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
random.seed(20261127)
COST_R = 0.10                        # ~4 pips cost on a ~40-pip stop
def run(n_month, E, months=6, sims=20000, tp=4.0):
    p = (E + 1 + COST_R) / (tp + 1)     # E = p*tp - (1-p) - cost
    npass = nfail = 0
    for _ in range(sims):
        phase, eq, done = 1, 0.0, False
        for t in range(n_month * months):
            eq += (tp if random.random() < p else -1.0) - COST_R
            if eq <= -7.5: nfail += 1; done = True; break
            if phase == 1 and eq >= 10: phase, eq = 2, 0.0
            elif phase == 2 and eq >= 5: npass += 1; done = True; break
    return round(npass / sims, 3), round(nfail / sims, 3), round(p, 3)
OUT = {}
print("trades/mo  E(R/trade)  winrate  pass<=6mo  fail")
for n in (2, 4, 8, 12, 20, 40):
    for E in (0.05, 0.10, 0.15, 0.20, 0.30, 0.50):
        ps, fl, p = run(n, E); OUT[f"{n}|{E}"] = dict(pass_6mo=ps, fail=fl, winrate=p, ok=ps >= 0.5 and fl <= 0.10)
        print(f"{n:9d}  {E:10.2f}  {p:7.1%}  {ps:9.1%}  {fl:5.1%}  {'OK' if OUT[f'{n}|{E}']['ok'] else ''}")
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "v6_requirements.json"), "w"), indent=1)

# ---- part 2: other take-profits (1R, 2R) and half risk (0.4%/trade -> targets 20R/10R, fail 15R) ----
def run2(n_month, E, tp, scale, months=6, sims=20000):
    p = (E + 1 + COST_R) / (tp + 1); t1, t2, fl = 10 * scale, 5 * scale, 7.5 * scale; npass = nfail = 0
    for _ in range(sims):
        phase, eq = 1, 0.0
        for t in range(n_month * months):
            eq += (tp if random.random() < p else -1.0) - COST_R
            if eq <= -fl: nfail += 1; break
            if phase == 1 and eq >= t1: phase, eq = 2, 0.0
            elif phase == 2 and eq >= t2: npass += 1; break
    return round(npass / sims, 3), round(nfail / sims, 3), round(p, 3)
OUT2 = {}
print("\nrisk/trade  TP  trades/mo  E   winrate  pass<=6mo  fail")
for scale, lab in ((1, "0.8%"), (2, "0.4%")):
    for tp in (1.0, 2.0, 4.0):
        for n in (8, 20, 40):
            for E in (0.10, 0.15, 0.20, 0.30):
                ps, f, p = run2(n, E, tp, scale); ok = ps >= 0.5 and f <= 0.10
                OUT2[f"{lab}|{tp}|{n}|{E}"] = dict(pass_6mo=ps, fail=f, winrate=p, ok=ok)
                if ok or (n == 20 and E in (0.10, 0.20)): print(f"{lab:6s} {tp:4.0f}R {n:6d} {E:6.2f} {p:7.1%} {ps:9.1%} {f:6.1%} {'OK' if ok else ''}")
json.dump(dict(tp4=OUT, other=OUT2), open(os.path.join(ROOT, "outputs", "dev", "v6_requirements.json"), "w"), indent=1)

# ---- part 3 (DEVELOPMENT 2): realistic NET edges in SD per trade -> pass/fail odds within 6/12/24 months ----
# Outcome per trade: +tp R or -1 R (net of cost). Win rate p solves  E_R = p*tp - (1-p),  E_R = edge_sd * SD,  SD = (tp+1)*sqrt(p(1-p)).
import math
def p_for(edge_sd, tp):
    p = 1 / (tp + 1)
    for _ in range(200): p = (edge_sd * (tp + 1) * math.sqrt(p * (1 - p)) + 1) / (tp + 1)
    return p
def run3(n_month, p, tp, sims=10000, scale=1):
    t1, t2, fl = 10 * scale, 5 * scale, 7.5 * scale; res = {6: 0, 12: 0, 24: 0}; fails = {6: 0, 12: 0, 24: 0}
    for _ in range(sims):
        phase, eq, end, kind = 1, 0.0, None, None
        for t in range(n_month * 24):
            eq += tp if random.random() < p else -1.0
            if eq <= -fl: end, kind = t, "F"; break
            if phase == 1 and eq >= t1: phase, eq = 2, 0.0
            elif phase == 2 and eq >= t2: end, kind = t, "P"; break
        if end is not None:
            for m in (6, 12, 24):
                if end < n_month * m: (res if kind == "P" else fails)[m] += 1
    return {m: (round(res[m] / sims, 3), round(fails[m] / sims, 3)) for m in (6, 12, 24)}
OUT3 = {}
print("\nRISK  edgeSD  trades/mo  TP   winrate  pass6 fail6  pass12 fail12  pass24 fail24")
for scale, lab in ((1, "0.8%"), (2, "0.4%")):
    for e in (0.03, 0.05, 0.08, 0.10):
        for n in (4, 8, 20):
            for tp in (1.0, 2.0, 4.0):
                p = p_for(e, tp); r = run3(n, p, tp, scale=scale)
                OUT3[f"{lab}|{e}|{n}|{tp}"] = dict(winrate=round(p, 3), **{f"pass_{m}": r[m][0] for m in r}, **{f"fail_{m}": r[m][1] for m in r})
                print(f"{lab} {e:6.2f} {n:9d} {tp:4.0f}R {p:7.1%}  {r[6][0]:5.0%} {r[6][1]:5.0%}  {r[12][0]:6.0%} {r[12][1]:6.0%}  {r[24][0]:6.0%} {r[24][1]:6.0%}")
json.dump(dict(tp4=OUT, other=OUT2, realistic=OUT3), open(os.path.join(ROOT, "outputs", "dev", "v6_requirements.json"), "w"), indent=1)
