"""FX strategy factory F1 exactly as sealed in outputs/fx_factory/FX_FACTORY_PREREGISTRATION.md (seal 8f6427d3; settings
sha c288fe2c). Refuses on any hash mismatch or any 2025+ row.
Signal on day t's H.10 rate, fill at day t+1's rate. 0.01 lot per pair. Costs: E-table spread + 0.6 pip slippage +
C14 commission + direction-specific demo swap debits per night (Wed x3; credits 0). Random twin = analytic
sign-randomisation z. Training 1985-2009 (all 177), survival rule T1-T4, max 5 survivors validated once on 2010-2024."""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import date, timedelta
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m30_long_gate as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "fx_factory")
PRE, SEAL = os.path.join(OUT, "FX_FACTORY_PREREGISTRATION.md"), os.path.join(OUT, "FX_FACTORY_SEAL_SHA256.txt")
SETTINGS = os.path.join(OUT, "FACTORY_SETTINGS.csv")
SETTINGS_SHA = "c288fe2cef2202798098fff340858f40a4a040ff9f0970ca716018030c419df9"
PAIRS = ["AUDUSD", "NZDUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "EURUSD"]
TRAIN = (date(1985, 1, 1), date(2009, 12, 31))
VALID = (date(2010, 1, 1), date(2024, 12, 31))
N_SETTINGS = 177
Z_TRAIN = NormalDist().inv_cdf(1 - 0.05 / N_SETTINGS)
MAX_SURV = 5


def check_seals():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    if hashlib.sha256(open(SETTINGS, "rb").read()).hexdigest() != SETTINGS_SHA:
        raise SystemExit("settings file hash mismatch")
    return h


def load_settings():
    return list(csv.DictReader(open(SETTINGS, encoding="utf-8")))


def load_prices():
    out = {}
    for p in PAIRS:
        px = g.load_h10(p)
        out[p] = sorted(px.items())
    return out


def pip_of(p):
    return 0.01 if p.endswith("JPY") else 0.0001


def pv_of(p, price):
    return 1000 * pip_of(p) / price if p in g.USD_BASE else 1000 * pip_of(p)


def swap_charges(d0, d1):
    n, x = 0, d0
    while x < d1:
        if x.weekday() < 5:
            n += 3 if x.weekday() == 2 else 1
        x += timedelta(days=1)
    return n


def trade_cost_usd(p, d, d_in, d_out, px_out):
    pv = pv_of(p, px_out)
    lo, sh = g.SWAP_PTS[p]
    swap_pips = swap_charges(d_in, d_out) * max(0.0, -(lo if d > 0 else sh)) / 10
    return (g.SPREAD[p] + 0.6 + 0.14 / pv + swap_pips) * pv


class Ind:
    """Per-pair precomputed indicators on closes (index-aligned)."""
    def __init__(self, series):
        self.d = [x[0] for x in series]
        self.c = [x[1] for x in series]
        n = len(self.c)
        self.ma, self.sd, self.hi, self.lo = {}, {}, {}, {}
        for w in (5, 10, 20, 50, 100, 200):
            self.ma[w] = self._roll_mean(w)
        for w in (5, 10, 20, 50):
            self.sd[w] = self._roll_sd(w)
        for w in (10, 20, 55, 100):          # extremes of the PREVIOUS w closes (excluding today)
            hi, lo = [None] * n, [None] * n
            for i in range(w, n):
                win = self.c[i - w:i]
                hi[i], lo[i] = max(win), min(win)
            self.hi[w], self.lo[w] = hi, lo
        self.d20 = [None] * n                # mean absolute daily change over the previous 20 days
        for i in range(21, n):
            self.d20[i] = sum(abs(self.c[k] - self.c[k - 1]) for k in range(i - 19, i + 1)) / 20

    def _roll_mean(self, w):
        out, s = [None] * len(self.c), 0.0
        for i, x in enumerate(self.c):
            s += x
            if i >= w:
                s -= self.c[i - w]
            if i >= w - 1:
                out[i] = s / w
        return out

    def _roll_sd(self, w):
        out = [None] * len(self.c)
        for i in range(w - 1, len(self.c)):
            win = self.c[i - w + 1:i + 1]
            m = sum(win) / w
            out[i] = math.sqrt(sum((v - m) ** 2 for v in win) / (w - 1))
        return out


def desired(s, ind, i, pos, held, k_in_period, blocked):
    """Target position after observing close i (filled at i+1). pos = current position."""
    fam, c = s["family"], ind.c
    if fam == "A1_MA_CROSS":
        f, sl = int(s["fast"]), int(s["slow"])
        if ind.ma[sl][i] is None:
            return 0
        if s["rebalance"] == "weekly" and i > 0 and ind.d[i].isocalendar()[:2] == ind.d[i - 1].isocalendar()[:2] and pos != 0:
            return pos
        t = 1 if ind.ma[f][i] > ind.ma[sl][i] else -1 if ind.ma[f][i] < ind.ma[sl][i] else 0
    elif fam == "A2_DONCHIAN":
        n, m = int(s["entry_n"]), int(s["exit_n"])
        if ind.hi[n][i] is None:
            return 0
        t = pos
        if pos > 0 and c[i] < ind.lo[m][i]:
            t = 0
        elif pos < 0 and c[i] > ind.hi[m][i]:
            t = 0
        if t == 0:
            t = 1 if c[i] > ind.hi[n][i] else -1 if c[i] < ind.lo[n][i] else 0
    elif fam == "A3_TSMOM":
        L, H = int(s["lookback"]), int(s["hold"])
        if i < L:
            return 0
        if k_in_period % H != 0 and pos != 0:
            return pos
        r = c[i] / c[i - L] - 1
        t = 1 if r > 0 else -1 if r < 0 else 0
    else:                                    # B1_ZSCORE_MR
        n, e, h = int(s["ma_n"]), float(s["z_entry"]), int(s["max_hold"])
        if ind.sd[n][i] is None or ind.sd[n][i] == 0:
            return 0
        z = (c[i] - ind.ma[n][i]) / ind.sd[n][i]
        if pos != 0:
            if (pos < 0 and z <= 0) or (pos > 0 and z >= 0) or held >= h:
                t = 0
            else:
                t = pos
        else:
            t = -1 if z >= e else 1 if z <= -e else 0
    if blocked and t == blocked:
        return 0
    return t


def run_setting(s, ind, pair, start, end):
    """Trades with entry fill date in [start, end]; open position force-closed at the last date <= end."""
    d, c = ind.d, ind.c
    idx = [i for i in range(len(d)) if d[i] <= end]
    if not idx:
        return []
    last = idx[-1]
    first = next((i for i in range(len(d)) if d[i] >= start), None)
    if first is None or first > last:
        return []
    trades, pos, entry_i, held, blocked, stop_level = [], 0, None, 0, 0, None
    stop_mult = None if s["stop_mult"] == "none" else float(s["stop_mult"])
    k = 0
    for i in range(max(first - 1, 0), last):
        # observe close i, decide, fill at i+1 (fill date must be >= start)
        if blocked and desired(s, ind, i, 0, 0, k, 0) != blocked:
            blocked = 0
        stopped = False
        if pos != 0 and stop_level is not None and ((pos > 0 and c[i] <= stop_level) or (pos < 0 and c[i] >= stop_level)):
            t, stopped = 0, True
        else:
            t = desired(s, ind, i, pos, held, k, blocked)
        if d[i + 1] < start:
            continue
        k += 1
        if t != pos:
            if pos != 0:
                trades.append((pair, pos, d[entry_i], c[entry_i], d[i + 1], c[i + 1], "STOP" if stopped else "RULE"))
                if stopped:
                    blocked = pos
            pos = t
            if pos != 0:
                entry_i, held = i + 1, 0
                stop_level = None
                if stop_mult is not None and ind.d20[i] is not None:
                    stop_level = c[i + 1] - pos * stop_mult * ind.d20[i]
        if pos != 0:
            held += 1
    if pos != 0:
        trades.append((pair, pos, d[entry_i], c[entry_i], d[last], c[last], "END"))
    return trades


def evaluate(trades):
    net = gsum = adj = g2 = 0.0
    by_year, rows = {}, []
    for pair, dr, d0, p0, d1, p1, why in trades:
        pv = pv_of(pair, p1)
        gross = (p1 - p0) / pip_of(pair) * dr * pv
        cost = trade_cost_usd(pair, dr, d0, d1, p1)
        cost_opp = trade_cost_usd(pair, -dr, d0, d1, p1)
        nu = gross - cost
        net += nu
        gsum += gross
        adj += (cost_opp - cost) / 2
        g2 += gross * gross
        by_year[d1.year] = by_year.get(d1.year, 0.0) + nu
        rows.append({"pair": pair, "side": "BUY" if dr > 0 else "SELL", "entry_date": str(d0), "entry": p0,
                     "exit_date": str(d1), "exit": p1, "why": why, "gross_usd": round(gross, 3), "net_usd": round(nu, 3)})
    z = (gsum + adj) / math.sqrt(g2) if g2 > 0 else 0.0
    yrs = [v for v in by_year.values()]
    return {"trades": len(trades), "net_usd": net, "gross_usd": gsum, "twin_z": z, "twin_p": 1 - NormalDist().cdf(z),
            "years": len(yrs), "years_pos": sum(1 for v in yrs if v > 0), "by_year": by_year}, rows


def run_all(settings, inds, period):
    out = []
    for s in settings:
        tr = []
        for p in PAIRS:
            tr += run_setting(s, inds[p], p, *period)
        m, rows = evaluate(tr)
        out.append((s, m, rows))
    return out


def main():
    seal = check_seals()
    settings = load_settings()
    assert len(settings) == N_SETTINGS
    inds = {p: Ind(v) for p, v in load_prices().items()}
    train = run_all(settings, inds, TRAIN)
    surv = []
    with open(os.path.join(OUT, "factory_training.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "params", "trades", "net_usd", "gross_usd", "twin_z", "twin_p", "years_pos", "years",
                    "T1", "T2", "T3", "T4", "survives"])
        for s, m, _ in train:
            t1, t2, t3 = m["net_usd"] > 0, m["twin_z"] >= Z_TRAIN, m["trades"] >= 100
            t4 = m["years"] > 0 and m["years_pos"] / m["years"] >= 0.6
            ok = t1 and t2 and t3 and t4
            params = ";".join(f"{k}={v}" for k, v in s.items() if v and k not in ("id", "family"))
            w.writerow([s["id"], s["family"], params, m["trades"], round(m["net_usd"], 2), round(m["gross_usd"], 2),
                        round(m["twin_z"], 3), f"{m['twin_p']:.3g}", m["years_pos"], m["years"], t1, t2, t3, t4, ok])
            if ok:
                surv.append((m["twin_z"], s["id"], s, m))
    surv.sort(key=lambda q: (-q[0], q[1]))
    surv = surv[:MAX_SURV]
    valid = []
    if surv:
        res = run_all([q[2] for q in surv], inds, VALID)
        k = len(res)
        for s, m, rows in res:
            v1, v2 = m["net_usd"] > 0, m["twin_p"] <= 0.05 / k
            v3 = sum(1 for y in range(2010, 2025) if m["by_year"].get(y, 0) > 0) >= 9
            v4 = sum(v for y, v in m["by_year"].items() if y >= 2018) > 0
            valid.append({"setting": s, "metrics": m, "rows": rows, "V": {"V1": v1, "V2": v2, "V3": v3, "V4": v4},
                          "CANDIDATE": v1 and v2 and v3 and v4})
    with open(os.path.join(OUT, "factory_validation.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "family", "trades", "net_usd", "twin_z", "twin_p", "years_pos_2010_2024", "net_2018_2024", "V1", "V2", "V3", "V4", "CANDIDATE"])
        for v in valid:
            m = v["metrics"]
            w.writerow([v["setting"]["id"], v["setting"]["family"], m["trades"], round(m["net_usd"], 2), round(m["twin_z"], 3),
                        f"{m['twin_p']:.3g}", sum(1 for y in range(2010, 2025) if m["by_year"].get(y, 0) > 0),
                        round(sum(x for y, x in m["by_year"].items() if y >= 2018), 2), *v["V"].values(), v["CANDIDATE"]])
    summary = {"seal": seal[:8], "settings": len(settings), "z_threshold_training": Z_TRAIN,
               "training_positive_net": sum(1 for _, m, _ in train if m["net_usd"] > 0),
               "training_survivors_all_rules": None, "survivors_validated": [v["setting"]["id"] for v in valid],
               "candidates": [v["setting"]["id"] for v in valid if v["CANDIDATE"]],
               "best_training_z": max(m["twin_z"] for _, m, _ in train)}
    summary["training_survivors_all_rules"] = len(surv)
    by_fam = {}
    for s, m, _ in train:
        f = by_fam.setdefault(s["family"], {"n": 0, "net_pos": 0, "z_max": -99, "z_ge_threshold": 0})
        f["n"] += 1
        f["net_pos"] += m["net_usd"] > 0
        f["z_max"] = max(f["z_max"], round(m["twin_z"], 3))
        f["z_ge_threshold"] += m["twin_z"] >= Z_TRAIN
    summary["by_family"] = by_fam
    json.dump(summary, open(os.path.join(OUT, "factory_summary.json"), "w", encoding="utf-8"), indent=1)
    lab = {"summary": summary,
           "train_points": [{"id": s["id"], "family": s["family"], "z": round(m["twin_z"], 3), "net": round(m["net_usd"], 1),
                             "trades": m["trades"]} for s, m, _ in train],
           "valid": [{"id": v["setting"]["id"], "family": v["setting"]["family"],
                      "params": {k: x for k, x in v["setting"].items() if x and k not in ("id", "family")},
                      "net": round(v["metrics"]["net_usd"], 2), "z": round(v["metrics"]["twin_z"], 3),
                      "by_year": {str(y): round(x, 2) for y, x in sorted(v["metrics"]["by_year"].items())},
                      "V": v["V"], "CANDIDATE": v["CANDIDATE"], "trades_list": v["rows"]} for v in valid]}
    json.dump(lab, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
