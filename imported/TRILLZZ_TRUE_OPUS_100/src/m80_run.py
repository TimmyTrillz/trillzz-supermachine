"""M80 risk-currency reversal after US500 moves, run ONCE on 2018-2024 exactly as sealed (ed9539d8; refuses on mismatch).
Reuses the H1 loader/engine (hunt_h1.py). Writes outputs/m80_riskfx_reversal/{result.json,trades.csv}."""
import csv
import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_h1 as h

OUT = os.path.join(h.ROOT, "outputs", "m80_riskfx_reversal")
STRAT = ("M80", "RISKFX-REVERSAL", ("daily", "US500"), ("01:00", "22:45", True),
         [("AUDUSD", 1), ("NZDUSD", 1), ("USDJPY", 1), ("USDCHF", 1)], -1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sh = hashlib.sha256(open(os.path.join(OUT, "M80_PREREGISTRATION.md"), "rb").read()).hexdigest()
    if sh not in open(os.path.join(OUT, "M80_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("hash mismatch")
    data = {s: h.load(s) for s in ("US500", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF")}
    tr = [t for t in h.run_strategy(STRAT, data) if t[0].year >= 2018]
    v = h.stats(tr)
    rng = random.Random(h.SEED)
    actual = sum(t[2] - t[3] for t in tr)
    sims = [sum((t[2] if rng.random() < 0.5 else -t[2]) - t[3] for t in tr) for _ in range(1000)]
    v["twin_mc_p"] = sum(1 for x in sims if x >= actual) / 1000
    sealed = h.stats([t for t in h.run_strategy(STRAT, data, "sealed") if t[0].year >= 2018])
    v["net_at_C14"] = sealed["net"]
    import challenge_math as cm

    class A:
        risk, t1, t2, daily, maxloss, months, sims = 1.0, 8, 4, 4, 8, 6, 20000
    a = A()
    a.tpm = v["trades_per_month"]
    luck = cm.simulate(a, sharpe=0.0)["p_both"]
    mine = cm.simulate(a, sharpe=v["annual_sharpe"])["p_both"]
    v.update({"pass6m_strategy": round(mine, 3), "pass6m_luck": round(luck, 3)})
    W = {"V1_net_pos": v["net"] > 0, "V2_twin_z": v["z_twin"] >= 1.645 and v["twin_mc_p"] <= 0.05,
         "V3_years_4of7": v["years_pos"] >= 4, "V4_2x_luck": mine >= 2 * luck}
    res = {"seal": sh, "valid_2018_2024": v, "criteria": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "dir", "gross_usd", "cost_usd", "net_usd"])
        w.writerows([[str(t[0]), t[1], round(t[2], 3), round(t[3], 3), round(t[2] - t[3], 3)] for t in tr])
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
