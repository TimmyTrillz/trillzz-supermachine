"""M83 USDCHF reversal after US500 moves, run ONCE on 2012-09..2017 exactly as sealed (920c970d; refuses on mismatch)."""
import hashlib
import json
import os
import random
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_h1 as h

OUT = os.path.join(h.ROOT, "outputs", "m83_chf_reversal")
STRAT = ("M83", "CHF-REVERSAL", ("daily", "US500"), ("01:00", "22:45", True), [("USDCHF", 1)], -1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sh = hashlib.sha256(open(os.path.join(OUT, "M83_PREREGISTRATION.md"), "rb").read()).hexdigest()
    if sh not in open(os.path.join(OUT, "M83_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("hash mismatch")
    data = {s: h.load(s) for s in ("US500", "USDCHF")}
    tr = [t for t in h.run_strategy(STRAT, data) if date(2012, 9, 1) <= t[0] <= date(2017, 12, 31)]
    v = h.stats(tr)
    rng = random.Random(h.SEED)
    actual = sum(t[2] - t[3] for t in tr)
    sims = [sum((t[2] if rng.random() < 0.5 else -t[2]) - t[3] for t in tr) for _ in range(1000)]
    v["twin_mc_p"] = sum(1 for x in sims if x >= actual) / 1000
    v["net_at_C14"] = h.stats([t for t in h.run_strategy(STRAT, data, "sealed") if date(2012, 9, 1) <= t[0] <= date(2017, 12, 31)])["net"]
    import challenge_math as cm

    class A:
        risk, t1, t2, daily, maxloss, months, sims = 1.0, 8, 4, 4, 8, 6, 20000
    a = A()
    a.tpm = v["trades_per_month"]
    luck, mine = cm.simulate(a, sharpe=0.0)["p_both"], cm.simulate(a, sharpe=v["annual_sharpe"])["p_both"]
    v.update({"pass6m_strategy": round(mine, 3), "pass6m_luck": round(luck, 3)})
    W = {"W1_net_pos": v["net"] > 0, "W2_twin": v["z_twin"] >= 1.645 and v["twin_mc_p"] <= 0.05,
         "W3_years_4of6": v["years_pos"] >= 4, "W4_2x_luck": mine >= 2 * luck}
    res = {"seal": sh, "test_2012_2017": v, "criteria": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
