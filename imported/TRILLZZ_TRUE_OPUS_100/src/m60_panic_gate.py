"""Gate M60-PANIC exactly as sealed (prereg 379da6d4; refuses on mismatch).
Unconditional only: RMS of 10-business-day USD P&L per yen cross, costs (two USD legs, swaps Wed x3, debits only),
mean |corr|, P(Sleeve C $50 stop) over all windows, VIX-only event count. No signal is combined with a future return.
If VIXCLS is not on disk yet, writes the FX-only part plus the event counts the gate WOULD need.
Writes outputs/m60_panic/m60_panic_gate.json."""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import date
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from m30_long_gate import load_h10  # noqa: E402  (refuses rows after 2024)
from fx_factory import swap_charges  # noqa: E402

OUT = os.path.join(ROOT, "outputs", "m60_panic")
PRE, SEAL = "M60_PANIC_PREREGISTRATION.md", "M60_PANIC_SEAL_SHA256.txt"
VIX = os.path.join(ROOT, "external_data", "raw", "fred_VIXCLS", "VIXCLS.csv")
N_TESTS, CEIL, MIN_NEFF, HOLD, STOP = 38, 0.15, 300, 10, 50.0
START, TRAIN_END, END = date(1990, 1, 2), date(2009, 12, 31), date(2024, 12, 31)
CROSSES = ["AUDJPY", "NZDJPY", "CADJPY"]
# risky leg: (pair, spread pips, swap debit points for the side we hold when SELLING the cross)
RISKY = {"AUDJPY": ("AUDUSD", 1.2, 14.8), "NZDJPY": ("NZDUSD", 1.6, 6.7), "CADJPY": ("USDCAD", 1.5, 0.8)}
JPY_SPREAD, JPY_SWAP = 1.0, 0.6


def check_seal():
    h = hashlib.sha256(open(os.path.join(OUT, PRE), "rb").read()).hexdigest()
    if h not in open(os.path.join(OUT, SEAL), encoding="utf-8").read():
        raise SystemExit("hash mismatch: preregistration changed after sealing")
    return h


def cross(c, px, d):
    j = px["USDJPY"][d]
    return {"AUDJPY": px["AUDUSD"][d] * j, "NZDJPY": px["NZDUSD"][d] * j, "CADJPY": j / px["USDCAD"][d]}[c]


def cost_usd(c, px, d0, d1):
    leg, spr, swp = RISKY[c]
    usdcad, j = px["USDCAD"][d1], px["USDJPY"][d1]
    pv_r = 0.10 if leg != "USDCAD" else 0.10 / usdcad
    pv_j = 10.0 / j
    n = swap_charges(d0, d1)
    risky = (spr + 0.6) * pv_r + 0.14 + n * swp / 10 * pv_r
    yen = (JPY_SPREAD + 0.6) * pv_j + 0.14 + n * JPY_SWAP / 10 * pv_j
    return risky + yen


def load_vix():
    if not os.path.isfile(VIX):
        return None
    out = {}
    with open(VIX, newline="") as f:
        for r in csv.reader(f):
            if not r or not r[0][:1].isdigit() or r[1] in (".", ""):
                continue
            d = date.fromisoformat(r[0])
            if d > END:
                raise SystemExit("VIX row after 2024: refusing")
            out[d] = float(r[1])
    return out


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seal = check_seal()
    px = {p: load_h10(p) for p in ("AUDUSD", "NZDUSD", "USDCAD", "USDJPY")}
    days = sorted(d for d in px["USDJPY"] if START <= d <= END and all(d in px[p] for p in px))
    K = NormalDist().inv_cdf(1 - 0.05 / N_TESTS) + 0.8416
    per, rets = {}, {}
    for c in CROSSES:
        pnl, pct, cst, stop_hit = [], [], [], 0
        for i in range(len(days) - HOLD):
            d0, d1 = days[i], days[i + HOLD]
            c0, j1 = cross(c, px, d0), px["USDJPY"][d1]
            path = [1000 * (c0 - cross(c, px, days[i + k])) / px["USDJPY"][days[i + k]] for k in range(1, HOLD + 1)]
            pnl.append(path[-1])
            pct.append(cross(c, px, d1) / c0 - 1)
            cst.append(cost_usd(c, px, d0, d1))
            # both directions: short loses when path <= -STOP, long loses when path >= +STOP
            stop_hit += (min(path) <= -STOP) + (max(path) >= STOP)
        rms = math.sqrt(sum(v * v for v in pnl) / len(pnl))
        rms_pct = math.sqrt(sum(v * v for v in pct) / len(pct))
        mc = sum(cst) / len(cst)
        per[c] = {"windows": len(pnl), "rms_usd": round(rms, 3), "rms_pct": round(100 * rms_pct, 3),
                  "cost_usd": round(mc, 3), "cost_over_rms": round(mc / rms, 4),
                  "p_stop_50": round(stop_hit / (2 * len(pnl)), 4)}
        rets[c] = pct
    pairs = [(a, b) for i, a in enumerate(CROSSES) for b in CROSSES[i + 1:]]
    rho = sum(abs(corr(rets[a], rets[b])) for a, b in pairs) / len(pairs)
    c_over = sum(v["cost_over_rms"] for v in per.values()) / 3
    p_stop = sorted(v["p_stop_50"] for v in per.values())[1]
    factor = 3 / (1 + 2 * rho)
    neff_p1 = (K / (CEIL - c_over)) ** 2
    neff_need = max(neff_p1, MIN_NEFF)
    ev_need = neff_need / factor
    years = (END - START).days / 365.25
    res = {"seal": seal, "K": round(K, 4), "n_tests": N_TESTS, "per_cross": per, "rho_bar": round(rho, 4),
           "neff_per_event": round(factor, 4), "mean_cost_over_rms": round(c_over, 4), "median_p_stop": p_stop,
           "P3": p_stop <= 0.25,
           "needed": {"neff_for_P1": round(neff_p1, 1), "neff_for_P2": MIN_NEFF, "events_needed": round(ev_need, 1),
                      "events_per_year_needed": round(ev_need / years, 2), "years": round(years, 2)}}
    vix = load_vix()
    if vix is None:
        res["vix"] = "NOT ON DISK: event count, P1, P2 and the verdict are pending"
    else:
        vd = sorted(d for d in vix if d >= date(1990, 1, 1))
        dayset = {d: i for i, d in enumerate(days)}
        events, busy_until = [], None
        for k in range(20, len(vd)):
            t = vd[k]
            avg = sum(vix[x] for x in vd[k - 20:k]) / 20
            if vix[t] >= 1.30 * avg and vix[t] >= 20:
                nxt = next((d for d in days if d > t), None)
                if nxt is None or dayset[nxt] + HOLD >= len(days):
                    continue
                if busy_until and nxt <= busy_until:
                    continue
                exitd = days[dayset[nxt] + HOLD]
                events.append((t.isoformat(), nxt.isoformat(), exitd.isoformat()))
                busy_until = exitd
        n = len(events)
        neff = n * factor
        s_req = K / math.sqrt(neff) + c_over if neff > 0 else float("inf")
        p1, p2 = s_req <= CEIL, neff >= MIN_NEFF
        res.update({"n_events": n, "n_train": sum(e[1] <= TRAIN_END.isoformat() for e in events),
                    "n_valid": sum(e[1] > TRAIN_END.isoformat() for e in events), "N_eff": round(neff, 2),
                    "S_req": round(s_req, 4), "P1": p1, "P2": p2,
                    "verdict": "PASS" if (p1 and p2 and res["P3"]) else "FAIL", "events": events})
    # dollars per week if an edge sat exactly at the bar (information only)
    rms_pct = sum(v["rms_pct"] for v in per.values()) / 300
    s_used = res.get("S_req", CEIL) - c_over          # net edge after costs at the detection limit
    epy = (res["n_events"] / years) if "n_events" in res else ev_need / years
    tbl = {}
    for acct in (25000, 100000, 200000):
        for lev in (1, 3):
            tbl[f"{acct}_x{lev}"] = round(s_used * rms_pct * acct * lev * epy / 52, 2)
    res["dollars_per_week"] = {"edge_sharpe_used": round(s_used, 4), "events_per_year_used": round(epy, 2),
                               "avg_rms_pct": round(100 * rms_pct, 3), "table": tbl}
    json.dump(res, open(os.path.join(OUT, "m60_panic_gate.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "events"}, indent=1))


if __name__ == "__main__":
    main()
