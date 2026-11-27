"""One-shot descriptive replay of S-M01A (12-month TSMOM, top-3 by |r12|/vol12, monthly) under SLEEVE_C, exactly as frozen in
outputs/m01_tsmom/M01_TSMOM_REPLAY_PREREGISTRATION.md (refuses on hash mismatch). NOT evidence of an edge: the M01 gate
FAILED on power. Writes outputs/m01_tsmom/replay_result.json and replay_trades.csv.
"""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import risk_controller as rc
from fxlab import risk_policies as rp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m01_tsmom")
PRE = os.path.join(OUT, "M01_TSMOM_REPLAY_PREREGISTRATION.md")
SEAL = os.path.join(OUT, "M01_TSMOM_REPLAY_SEAL_SHA256.txt")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")

PAIRS = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD"]
USD_BASE = {"USDJPY", "USDCHF", "USDCAD"}
SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}
SWAP_PTS = {"AUDUSD": (6.3, -14.8), "NZDUSD": (2.8, -6.7), "EURUSD": (-0.7, -1.0), "GBPUSD": (-0.2, -2.2),
            "USDJPY": (-0.1, -0.6), "USDCHF": (0.1, -1.0), "USDCAD": (-0.8, -0.4)}
SLIP, COMM_RT, LOTS, UNITS, TOP_N, TR_MULT, ENTRY_HOUR = 0.3, 0.14, 0.01, 1000, 3, 4.0, 10


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("replay preregistration hash mismatch")
    return h


def pip(p):
    return 0.01 if p.endswith("JPY") else 0.0001


def pip_value(p, price):
    return UNITS * pip(p) / price if p in USD_BASE else UNITS * pip(p)


def rt_cost_usd(p, price):
    return (SPREAD[p] + 2 * SLIP) * pip_value(p, price) + COMM_RT


def swap_charges_between(d0, d1):
    """Rollovers when crossing server midnight from date d0 to later date d1: weekday nights only, Wednesday x3."""
    n, x = 0, d0
    while x < d1:
        if x.weekday() < 5:
            n += 3 if x.weekday() == 2 else 1
        x += timedelta(days=1)
    return n


def parse_t(s):
    return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]))


def load_bars(p):
    bars = []
    for y in range(2010, 2025):
        with open(os.path.join(HIST, f"{p}_M15_{y}.csv"), newline="") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                if r[0][:4] > "2024":
                    raise SystemExit("2025+ row found: refusing")
                bars.append((parse_t(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
    return bars


def monthly_signals(bars_by_pair):
    """For each month M with a prior 13 month-ends: {M: [(pair, dir, score)]} top-N, using month-end closes up to M-1."""
    me = {}
    for p, bars in bars_by_pair.items():
        last = {}
        for t, o, h, l, c in bars:
            last[(t.year, t.month)] = c
        me[p] = last
    months = sorted(set.intersection(*(set(v) for v in me.values())))
    sig = {}
    for i in range(13, len(months) + 1):
        nxt = months[i - 1]
        y, m = nxt
        target = (y + (m == 12), 1 if m == 12 else m + 1)  # month traded = month after month-end nxt
        cand = []
        for p in bars_by_pair:
            c = [me[p][months[j]] for j in range(i - 13, i)]
            rets = [math.log(c[k + 1] / c[k]) for k in range(12)]
            r12 = math.log(c[-1] / c[0])
            mu = sum(rets) / 12
            vol = math.sqrt(sum((x - mu) ** 2 for x in rets) / 11)
            if r12 != 0 and vol > 0:
                cand.append((abs(r12) / vol, PAIRS.index(p) if p in PAIRS else 0, p, 1 if r12 > 0 else -1))
        cand.sort(key=lambda z: (-z[0], z[1]))
        sig[target] = [(p, d, s) for s, _, p, d in cand[:TOP_N]]
    return sig


def entry_times(bars_by_pair):
    """Per pair per month: first bar at/after ENTRY_HOUR on the first trading day of the month."""
    out = {}
    for p, bars in bars_by_pair.items():
        first_day, chosen = {}, {}
        for t, *_ in bars:
            k = (t.year, t.month)
            if k not in first_day:
                first_day[k] = t.date()
            if t.date() == first_day[k] and t.hour >= ENTRY_HOUR and k not in chosen:
                chosen[k] = t
        out[p] = chosen
    return out


def simulate(bars_by_pair, policy, first_month=(2011, 1), last_month=(2024, 12)):
    sig = monthly_signals(bars_by_pair)
    ent = entry_times(bars_by_pair)
    idx = {}
    for p, bars in bars_by_pair.items():
        for b in bars:
            idx.setdefault(b[0], {})[p] = b
    times = sorted(idx)
    open_pos, trades, events = {}, [], []
    realised, shutdown, blocked_day, day, day_start_eq = 0.0, None, None, None, 0.0
    last_bar = {}

    def floating(worst):
        tot = 0.0
        for p, ps in open_pos.items():
            b = last_bar[p]
            px = (b[3] if ps["dir"] > 0 else b[2]) if worst else b[4]
            tot += pnl_usd(ps, px, gross=False, mark=True)
        return tot

    def pnl_usd(ps, px, gross, mark=False):
        p = ps["pair"]
        pips = (px - ps["entry"]) / pip(p) * ps["dir"]
        if not gross:
            pips -= SPREAD[p] + 2 * SLIP + COMM_RT / pip_value(p, px) + ps["swap_pips"]
        return pips * pip_value(p, px)

    def close(p, px, t, why):
        nonlocal realised
        ps = open_pos.pop(p)
        net, gross = pnl_usd(ps, px, False), pnl_usd(ps, px, True)
        realised += net
        trades.append({"pair": p, "dir": "BUY" if ps["dir"] > 0 else "SELL", "entry_time": ps["t"].strftime("%Y.%m.%d %H:%M"),
                       "entry": ps["entry"], "stop": ps["stop"], "target": ps["target"], "exit_time": t.strftime("%Y.%m.%d %H:%M"),
                       "exit": px, "reason": why, "swap_pips": round(ps["swap_pips"], 2), "gross_usd": round(gross, 2),
                       "net_usd": round(net, 2), "planned_risk_usd": round(ps["risk"], 2)})

    for t in times:
        bars_now = idx[t]
        if day != t.date():
            day = t.date()
            day_start_eq = realised + (floating(False) if open_pos else 0.0)
        for p, b in bars_now.items():           # swaps on date change per pair
            if p in open_pos and p in last_bar and last_bar[p][0].date() < t.date():
                n = swap_charges_between(last_bar[p][0].date(), t.date())
                lo, sh = SWAP_PTS[p]
                pts = lo if open_pos[p]["dir"] > 0 else sh
                open_pos[p]["swap_pips"] += n * max(0.0, -pts) / 10
        mk = (t.year, t.month)
        for p, b in bars_now.items():           # 1. time exits at open
            if p in open_pos and t >= open_pos[p]["exit_time"]:
                close(p, b[1], t, "TIME")
        for p, b in bars_now.items():           # 2. entries
            if shutdown or blocked_day == t.date() or not (first_month <= mk <= last_month):
                continue
            if ent[p].get(mk) != t or p in open_pos:
                continue
            pick = [s for s in sig.get(mk, []) if s[0] == p]
            if not pick:
                continue
            _, d, _ = pick[0]
            px = b[1]
            pv = pip_value(p, px)
            stop_pips = (policy["per_trade"] - 0.01 - rt_cost_usd(p, px)) / pv
            nm = mk[0] + (mk[1] == 12), 1 if mk[1] == 12 else mk[1] + 1
            nxt = ent[p].get(nm, datetime(2100, 1, 1))
            contract_eff = pv / LOTS / 0.0001
            notional = UNITS if p in USD_BASE else UNITS * px
            spec = dict(contract=contract_eff, vol_min=0.01, vol_max=100, vol_step=0.01, stops_level_pips=0,
                        spread_pips=SPREAD[p], slip_pips=SLIP, commission_usd=7.0, basis_code=1, leverage=100, trade_enabled=True)
            eq = realised + floating(False)
            state = dict(open_planned_risk=sum(x["risk"] for x in open_pos.values()),
                         open_notional=sum(x["notional"] for x in open_pos.values()),
                         day_pnl=eq - day_start_eq, total_pnl=eq, free_margin=5000 + eq, open_positions=len(open_pos))
            code, risk = rp.check_policy_order(LOTS, stop_pips, TR_MULT * stop_pips, 10 ** 6, notional / (contract_eff * LOTS),
                                               spec, state, policy)
            if code != rc.OK:
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "ENTRY_REJECTED", "pair": p, "reason": rp.REASONS[code]})
                continue
            open_pos[p] = {"pair": p, "dir": d, "t": t, "entry": px, "stop": px - d * stop_pips * pip(p),
                           "target": px + d * TR_MULT * stop_pips * pip(p), "exit_time": nxt, "swap_pips": 0.0,
                           "risk": risk, "notional": notional}
        for p, b in bars_now.items():           # 3. stop / target (stop first if both)
            if p not in open_pos:
                continue
            ps = open_pos[p]
            hit_stop = b[3] <= ps["stop"] if ps["dir"] > 0 else b[2] >= ps["stop"]
            hit_tgt = b[2] >= ps["target"] if ps["dir"] > 0 else b[3] <= ps["target"]
            if hit_stop:
                close(p, ps["stop"], t, "STOP")
            elif hit_tgt:
                close(p, ps["target"], t, "TARGET")
        for p, b in bars_now.items():
            last_bar[p] = b
        if open_pos:                             # 4. risk marks at worst extremes
            eq_w = realised + floating(True)
            if eq_w <= -policy["overall"]:
                for p in list(open_pos):
                    b = last_bar[p]
                    close(p, b[3] if open_pos[p]["dir"] > 0 else b[2], t, "OVERALL_SHUTDOWN")
                shutdown = t
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "OVERALL_SHUTDOWN", "equity": round(realised, 2)})
            elif eq_w - day_start_eq <= -policy["daily"]:
                for p in list(open_pos):
                    b = last_bar[p]
                    close(p, b[3] if open_pos[p]["dir"] > 0 else b[2], t, "DAILY_LIMIT")
                blocked_day = t.date()
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "DAILY_LIMIT", "equity": round(realised, 2)})
        if shutdown and not open_pos:
            break
    if open_pos:
        t = times[-1]
        for p in list(open_pos):
            close(p, last_bar[p][4], t, "END_OF_DATA")
    return trades, events, shutdown


def summarise(trades, events, shutdown):
    net = [x["net_usd"] for x in trades]
    by_year, by_pair, by_month = {}, {}, {}
    for x in trades:
        y = x["exit_time"][:4]
        by_year[y] = by_year.get(y, 0) + x["net_usd"]
        by_pair[x["pair"]] = by_pair.get(x["pair"], 0) + x["net_usd"]
        by_month[x["exit_time"][:7]] = by_month.get(x["exit_time"][:7], 0) + x["net_usd"]
    eq, peak, mdd = 0.0, 0.0, 0.0
    for x in sorted(trades, key=lambda z: z["exit_time"]):
        eq += x["net_usd"]
        peak = max(peak, eq)
        mdd = min(mdd, eq - peak)
    months = sorted(by_month.values())
    mvals = list(by_month.values())
    mu = sum(mvals) / len(mvals) if mvals else 0
    sd = math.sqrt(sum((v - mu) ** 2 for v in mvals) / (len(mvals) - 1)) if len(mvals) > 1 else 0
    reasons = {}
    for x in trades:
        reasons[x["reason"]] = reasons.get(x["reason"], 0) + 1
    return {"trades": len(trades), "wins": sum(1 for v in net if v > 0), "win_rate": sum(1 for v in net if v > 0) / len(net) if net else 0,
            "net_usd_total": round(sum(net), 2), "gross_usd_total": round(sum(x["gross_usd"] for x in trades), 2),
            "costs_usd_total": round(sum(x["gross_usd"] - x["net_usd"] for x in trades), 2),
            "net_usd_per_year": round(sum(net) / 14, 2), "max_drawdown_usd_closed": round(mdd, 2),
            "worst_month_usd": round(months[0], 2) if months else 0, "best_month_usd": round(months[-1], 2) if months else 0,
            "exit_reasons": reasons, "by_year": {k: round(v, 2) for k, v in sorted(by_year.items())},
            "by_pair": {k: round(v, 2) for k, v in sorted(by_pair.items())},
            "descriptive_annual_sharpe_NOT_EVIDENCE": round(mu / sd * math.sqrt(12), 3) if sd else None,
            "descriptive_t_months_NOT_EVIDENCE": round(mu / sd * math.sqrt(len(mvals)), 2) if sd else None,
            "limit_events": [e for e in events if e["event"] != "ENTRY_REJECTED"],
            "entries_rejected": len([e for e in events if e["event"] == "ENTRY_REJECTED"]),
            "shutdown": shutdown.strftime("%Y.%m.%d %H:%M") if shutdown else None, "benchmark_do_nothing_usd": 0.0}


def main():
    seal = check_seal()
    policy = rp.get_policy("SLEEVE_C")
    bars = {p: load_bars(p) for p in PAIRS}
    trades, events, shutdown = simulate(bars, policy)
    res = {"preregistration_sha256": seal, "NOT_EVIDENCE": "M01 gate FAILED on power (72554366); descriptive mechanics check only",
           **summarise(trades, events, shutdown)}
    with open(os.path.join(OUT, "replay_result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(OUT, "replay_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0]))
        w.writeheader()
        w.writerows(trades)
    print(json.dumps({k: v for k, v in res.items() if k != "limit_events"}, indent=1))
    print("limit events:", len(res["limit_events"]), res["limit_events"][:10])


if __name__ == "__main__":
    main()
