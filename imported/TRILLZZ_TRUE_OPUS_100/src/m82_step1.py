"""M82 step 1 (information, seen data 2018-2024) exactly as sealed (59b73697; refuses on mismatch).
Synthetic AUDJPY = AUDUSD x USDJPY at 01:00 / 22:45 server; direction against prior US500 day; one FundedNext trade.
Writes outputs/m82_audjpy/step1_result.json and step1_trades.csv. Never touches 2025+."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_h1 as h

OUT = os.path.join(h.ROOT, "outputs", "m82_audjpy")


def run(data, spread):
    us, au, uj = data["US500"], data["AUDUSD"], data["USDJPY"]
    days = sorted(d for d in au if d in uj)
    us_days = sorted(us)
    prev = {us_days[i]: us_days[i - 1] for i in range(1, len(us_days))}
    out = []
    for i in range(1, len(days)):
        d, sd = days[i], days[i - 1]
        if d.year < 2018 or sd not in prev or "_close" not in us.get(sd, {}) or "_close" not in us.get(prev[sd], {}):
            continue
        r = us[sd]["_close"] / us[prev[sd]]["_close"] - 1
        if r == 0:
            continue
        a, b = au[d], uj[d]
        if not all(k in a and k in b for k in ("01:00", "22:45")):
            continue
        e, x = a["01:00"] * b["01:00"], a["22:45"] * b["22:45"]
        dr = -1 if r > 0 else 1
        g = 1000 * dr * (x - e) / b["22:45"]
        c = (spread + 0.4) * (10.0 / b["22:45"]) + 0.14
        out.append((d, dr, g, c))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sh = hashlib.sha256(open(os.path.join(OUT, "M82_PLAN.md"), "rb").read()).hexdigest()
    if sh not in open(os.path.join(OUT, "M82_PLAN_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("hash mismatch")
    data = {s: h.load(s) for s in ("US500", "AUDUSD", "USDJPY")}
    tr = run(data, 0.8)
    v = h.stats(tr)
    rng = random.Random(h.SEED)
    actual = sum(t[2] - t[3] for t in tr)
    sims = [sum((t[2] if rng.random() < 0.5 else -t[2]) - t[3] for t in tr) for _ in range(1000)]
    v["twin_mc_p"] = sum(1 for s in sims if s >= actual) / 1000
    v["cost_total"] = round(sum(t[3] for t in tr), 2)
    v["info_net_spread_0.35"] = round(sum(t[2] - t[3] for t in run(data, 0.35)), 2)
    G = {"net_pos": v["net"] > 0, "twin": v["z_twin"] >= 1.645 and v["twin_mc_p"] <= 0.05, "years_4of7": v["years_pos"] >= 4}
    res = {"seal": sh, "step1_2018_2024": v, "gate": G, "GO_TO_STEP2": all(G.values())}
    json.dump(res, open(os.path.join(OUT, "step1_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "step1_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "dir", "gross_usd", "cost_usd", "net_usd"])
        w.writerows([[str(t[0]), t[1], round(t[2], 3), round(t[3], 3), round(t[2] - t[3], 3)] for t in tr])
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
