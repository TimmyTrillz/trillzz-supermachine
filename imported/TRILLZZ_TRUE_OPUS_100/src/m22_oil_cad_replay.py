"""M22-OIL-CAD replay, run ONCE exactly as sealed (prereg 0b6cedf8; refuses on mismatch).
Every oil-signal week: 0.01 lot USDCAD, sell if oil rose Tue->Tue, buy if it fell; enter H.10 Wed, exit next Wed,
daily-noon $50 stop; costs spread 1.5 + slip 0.6 pips + C14 $0.14 + actual-direction swap debits (Wed x3).
Random twin: 1,000 random-direction replays, seed 20261127. Writes outputs/m22_oil_cad/replay_*.json/csv + lab_section.json."""
import csv
import json
import os
import random
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import m22_oil_cad_gate as g  # noqa: E402
from m30_long_gate import load_h10  # noqa: E402
from fx_factory import swap_charges  # noqa: E402

SWAP_DEBIT = {1: 0.8, -1: 0.4}           # points: long -0.8, short -0.4
SEED, TWINS = 20261127, 1000


def trade(d, e0, e1, fx, fxd):
    """d=+1 long USDCAD, -1 short. Returns (exit_date, gross, cost, why)."""
    p0 = fx[e0]
    x1, why = e1, "week end"
    for day in fxd:
        if e0 < day <= e1:
            if d * 1000 * (fx[day] - p0) / fx[day] <= -g.STOP:
                x1, why = day, "stop $50"
                break
    p1 = fx[x1]
    gross = d * 1000 * (p1 - p0) / p1
    pv = 0.10 / p1
    cost = (g.SPREAD + g.SLIP) * pv + g.COMM + swap_charges(e0, x1) * SWAP_DEBIT[d] / 10 * pv
    return x1, gross, cost, why


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seal = g.check_seal()
    oil, fx = g.load_oil(), load_h10("USDCAD")
    fxd = sorted(fx)
    weeks = []
    t = date(1986, 1, 14)
    while t + timedelta(days=8) <= g.END:
        a, b = g.on_or_before(oil, t, 6), g.on_or_before(oil, t - timedelta(days=7), 6)
        e0 = g.on_or_after(fx, t + timedelta(days=1), 4)
        e1 = g.on_or_after(fx, t + timedelta(days=8), 4)
        if a and b and e0 and e1 and e1 > e0 and e1 <= g.END and oil[a] != oil[b]:
            weeks.append((t, -1 if oil[a] > oil[b] else 1, e0, e1, oil[a] - oil[b]))
        t += timedelta(days=7)
    # both directions precomputed once (twins reuse them)
    both = {}
    for i, (_, _, e0, e1, _) in enumerate(weeks):
        for d in (1, -1):
            x1, gr, c, why = trade(d, e0, e1, fx, fxd)
            both[(i, d)] = (x1, gr, c, why)
    rows = []
    for i, (t, d, e0, e1, doil) in enumerate(weeks):
        x1, gr, c, why = both[(i, d)]
        rows.append({"signal_tue": t.isoformat(), "oil_change": round(doil, 2), "side": "BUY" if d > 0 else "SELL",
                     "entry_date": e0.isoformat(), "entry": fx[e0], "exit_date": x1.isoformat(), "exit": fx[x1],
                     "why": why, "gross_usd": round(gr, 4), "cost_usd": round(c, 4), "net_usd": round(gr - c, 4),
                     "period": "train" if e0 <= g.TRAIN_END else "valid"})

    def stats(idx):
        net = sum(rows[i]["net_usd"] for i in idx)
        yrs = {}
        for i in idx:
            y = rows[i]["exit_date"][:4]
            yrs[y] = round(yrs.get(y, 0) + rows[i]["net_usd"], 2)
        rng = random.Random(SEED)
        sims = []
        for _ in range(TWINS):
            s = 0.0
            for i in idx:
                dd = rng.choice((1, -1))
                _, gr, c, _ = both[(i, dd)]
                s += gr - c
            sims.append(s)
        p = sum(1 for v in sims if v >= net) / TWINS
        sims.sort()
        return {"trades": len(idx), "net_usd": round(net, 2), "gross_usd": round(sum(rows[i]["gross_usd"] for i in idx), 2),
                "cost_usd": round(sum(rows[i]["cost_usd"] for i in idx), 2),
                "wins": sum(1 for i in idx if rows[i]["net_usd"] > 0), "stops": sum(1 for i in idx if rows[i]["why"] != "week end"),
                "twin_p": p, "twin_median": round(sims[TWINS // 2], 2), "twin_p95": round(sims[int(0.95 * TWINS)], 2),
                "by_year": yrs, "years_pos": sum(1 for v in yrs.values() if v > 0), "years": len(yrs)}

    tr = [i for i, r in enumerate(rows) if r["period"] == "train"]
    va = [i for i, r in enumerate(rows) if r["period"] == "valid"]
    T, V = stats(tr), stats(va)
    W = {"W1_train_net_pos": T["net_usd"] > 0, "W2_train_twin_p_le_0.05": T["twin_p"] <= 0.05,
         "W3_valid_net_pos": V["net_usd"] > 0, "W4_valid_years_pos_ge_8": V["years_pos"] >= 8}
    res = {"seal": seal, "train": T, "valid": V, "criteria": W, "CANDIDATE": all(W.values()),
           "cvm_correlation": "PENDING: OPUS 1's CVM P&L file not read from this project"}
    out = g.OUT
    json.dump(res, open(os.path.join(out, "replay_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(out, "replay_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    lab = {"result": res, "trades": [{k: r[k] for k in ("entry_date", "exit_date", "side", "oil_change", "why", "net_usd", "period")} for r in rows]}
    json.dump(lab, open(os.path.join(out, "lab_section.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print(json.dumps({k: (v if k not in ("train", "valid") else {kk: vv for kk, vv in v.items() if kk != "by_year"}) for k, v in res.items()}, indent=1))
    print("valid by year", V["by_year"])
    print("train by year", T["by_year"])


if __name__ == "__main__":
    main()
