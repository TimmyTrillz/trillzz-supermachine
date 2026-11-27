"""Multi-asset weekly time-series trend (S-MT1) engine: gate quantities + one-shot replay under SLEEVE_C.

Signal (frozen in outputs/multi_trend/MT1_PREREGISTRATION.md): at each week's last bar close (server time), per symbol
r52 = ln(C_w / C_{w-52}), vol = sd of the last 52 weekly log returns, score = |r52| / (vol * sqrt(52)).
Hold the 3 highest-score symbols in direction sign(r52) from the first bar at/after Monday 10:00 server of the next
week; a held position that is re-selected in the same direction is kept (no new cost). Stop = 3 weekly vol from entry,
target 4R. Lots sized so planned risk (stop + round-trip cost) <= $50 at the symbol's min-lot grid; if the minimum lot
already exceeds $50 the entry is rejected (and counted). Equity marked every M15 bar at worst extremes; $100 daily and
$300 overall Sleeve C limits as in the M01 replay.
"""
import csv
import math
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import risk_controller as rc
from fxlab import risk_policies as rp
from m01_tsmom_replay import load_bars as _load_fx, swap_charges_between

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
SYMLIST = os.path.join(ROOT, "external_data", "mt5_demo", "terminal_runs", "symbol_list.csv")

# Conservative cost assumptions (price units). FX in pips via SPREAD_PIPS; others in price.
FX = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD"]
SPREAD_PIPS = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}
SWAP_PTS = {"AUDUSD": (6.3, -14.8), "NZDUSD": (2.8, -6.7), "EURUSD": (-0.7, -1.0), "GBPUSD": (-0.2, -2.2),
            "USDJPY": (-0.1, -0.6), "USDCHF": (0.1, -1.0), "USDCAD": (-0.8, -0.4)}
SPREAD_PRICE = {"XAUUSD": 0.35, "XAGUSD": 0.035, "XPTUSD": 3.0, "COPPER": 0.006, "US500": 0.8, "USTEC": 2.0, "US30": 3.0,
                "DE40": 2.0, "UK100": 2.0, "JPN225": 12.0, "AUS200": 2.5, "EUSTX50": 2.5, "HK50": 12.0}
COMM_SIDE_PER_LOT_USD = {"metal": 7.0, "fx": 7.0, "index": 0.0}
CFD_FINANCING_YR = 0.06          # charged on notional per calendar night, both directions (conservative)
SLIP_FRAC = 0.25                 # slippage per side as a fraction of the assumed spread
HKD_PER_USD = 7.8                # HKD peg
RISK, STOP_VOLS, TR_MULT, TOP_N = 50.0, 3.0, 4.0, 3


def kind(sym):
    return "fx" if sym in FX else ("metal" if sym in ("XAUUSD", "XAGUSD", "XPTUSD", "COPPER") else "index")


def specs():
    out = {}
    with open(SYMLIST, encoding="latin-1") as f:
        next(f)
        for r in csv.DictReader(f):
            out[r["symbol"]] = {"contract": float(r["contract_size"]), "profit_ccy": r["currency_profit"],
                                "vol_min": float(r["volume_min"]), "vol_step": float(r["volume_step"]) or 0.01}
    return out


def fx_to_usd(ccy, t, closes):
    """USD per 1 unit of ccy at time t (latest FX close at or before t)."""
    if ccy == "USD":
        return 1.0
    if ccy == "HKD":
        return 1 / HKD_PER_USD
    pair, inv = {"EUR": ("EURUSD", False), "GBP": ("GBPUSD", False), "AUD": ("AUDUSD", False), "NZD": ("NZDUSD", False),
                 "JPY": ("USDJPY", True), "CHF": ("USDCHF", True), "CAD": ("USDCAD", True)}[ccy]
    px = closes[pair](t)
    return 1 / px if inv else px


def load_bars(sym):
    """Like the FX loader, but tolerates missing early-year files (indices start 2012-08). Refuses 2025+ rows."""
    from m01_tsmom_replay import parse_t
    bars = []
    for y in range(2010, 2025):
        p = os.path.join(HIST, f"{sym}_M15_{y}.csv")
        if not os.path.isfile(p):
            continue
        with open(p, newline="") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                if r[0][:4] > "2024":
                    raise SystemExit("2025+ row found: refusing")
                bars.append((parse_t(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
    return bars


def spread_price(sym, price):
    if sym in FX:
        return SPREAD_PIPS[sym] * (0.01 if sym.endswith("JPY") else 0.0001)
    return SPREAD_PRICE[sym]


class CloseLookup:
    """Fast 'latest close at or before t' per FX pair for currency conversion."""
    def __init__(self, bars):
        self.t = [b[0] for b in bars]
        self.c = [b[4] for b in bars]
        self.i = 0

    def __call__(self, t):
        while self.i + 1 < len(self.t) and self.t[self.i + 1] <= t:
            self.i += 1
        while self.i > 0 and self.t[self.i] > t:
            self.i -= 1
        return self.c[self.i]


def weekly_closes(bars):
    """[(week_key, last_bar_time, close)] in order; week_key = ISO (year, week)."""
    out, key = [], None
    for t, o, h, l, c in bars:
        k = t.isocalendar()[:2]
        if k != key:
            out.append([k, t, c])
            key = k
        else:
            out[-1][1], out[-1][2] = t, c
    return out


def weekly_signals(wc_by_sym):
    """{monday_date_of_next_week: [(sym, dir, score, weekly_vol)]} top-N."""
    per = {}
    for s, wc in wc_by_sym.items():
        for i in range(52, len(wc)):
            closes = [x[2] for x in wc[i - 52:i + 1]]
            rets = [math.log(closes[k + 1] / closes[k]) for k in range(52)]
            mu = sum(rets) / 52
            vol = math.sqrt(sum((r - mu) ** 2 for r in rets) / 51)
            r52 = math.log(closes[-1] / closes[0])
            if vol > 0 and r52 != 0:
                d = wc[i][1].date()
                monday = d + timedelta(days=(7 - d.weekday()) % 7 or 7)
                per.setdefault(monday, []).append((abs(r52) / (vol * math.sqrt(52)), s, 1 if r52 > 0 else -1, vol))
    sig = {}
    for m, cand in per.items():
        cand.sort(key=lambda z: (-z[0], z[1]))
        sig[m] = [(s, d, sc, v) for sc, s, d, v in cand]          # full ranking; affordability filter applied in simulate
    return sig


def simulate(bars_by_sym, sp, policy, start=datetime(2011, 1, 3), end=datetime(2025, 1, 1),
             risk=None, top_n=None, balance=5000.0, carry_fn=None, spread_fn=None,
             mode="topn", entry_score=0.0, carry_ok=None):
    """mode 'topn' = S-MT1/S-MT2 weekly top-N reshuffle (unchanged). mode 'flip' = S-MT3: hold until sign(r52) flips;
    enter only score >= entry_score and carry_ok(s, d, vol, price, t) is True; at most TOP_N open."""
    RISK = risk if risk is not None else globals()["RISK"]
    TOP_N = top_n if top_n is not None else globals()["TOP_N"]
    spread_price = spread_fn or globals()["spread_price"]
    fxl = {p: CloseLookup(bars_by_sym[p]) for p in FX if p in bars_by_sym}
    sig = weekly_signals({s: weekly_closes(b) for s, b in bars_by_sym.items()})
    idx = {}
    for s, bars in bars_by_sym.items():
        for b in bars:
            idx.setdefault(b[0], {})[s] = b
    times = sorted(t for t in idx if start <= t < end)
    open_pos, trades, events = {}, [], []
    realised, shutdown, blocked_day, day, day_start_eq = 0.0, None, None, None, 0.0
    last_bar, done_week, chosen, exits = {}, {}, {}, {}

    def usd_per_price_unit(s, lots, t):
        return sp[s]["contract"] * lots * fx_to_usd(sp[s]["profit_ccy"], t, fxl)

    def rt_cost_usd(s, lots, price, t):
        spr = spread_price(s, price)
        c = (spr + 2 * SLIP_FRAC * spr) * usd_per_price_unit(s, lots, t)
        return c + 2 * COMM_SIDE_PER_LOT_USD[kind(s)] * lots

    def pnl(ps, px, t, gross=False):
        g = (px - ps["entry"]) * ps["dir"] * usd_per_price_unit(ps["sym"], ps["lots"], t)
        return g if gross else g - rt_cost_usd(ps["sym"], ps["lots"], px, t) - ps["carry_usd"]

    def floating(worst, t):
        tot = 0.0
        for s, ps in open_pos.items():
            b = last_bar[s]
            px = (b[3] if ps["dir"] > 0 else b[2]) if worst else b[4]
            tot += pnl(ps, px, t)
        return tot

    def close(s, px, t, why):
        nonlocal realised
        ps = open_pos.pop(s)
        net, g = pnl(ps, px, t), pnl(ps, px, t, True)
        realised += net
        trades.append({"symbol": s, "dir": "BUY" if ps["dir"] > 0 else "SELL", "lots": ps["lots"],
                       "entry_time": ps["t"].strftime("%Y.%m.%d %H:%M"), "entry": ps["entry"], "stop": ps["stop"],
                       "target": ps["target"], "exit_time": t.strftime("%Y.%m.%d %H:%M"), "exit": px, "reason": why,
                       "carry_usd": round(ps["carry_usd"], 2), "gross_usd": round(g, 2), "net_usd": round(net, 2),
                       "planned_risk_usd": round(ps["risk"], 2)})

    for t in times:
        now = idx[t]
        if day != t.date():
            day = t.date()
            day_start_eq = realised + (floating(False, t) if open_pos else 0.0)
        for s, b in now.items():                         # carry on date change
            if s in open_pos and s in last_bar and last_bar[s][0].date() < t.date():
                ps, d0 = open_pos[s], last_bar[s][0].date()
                if s in FX:
                    lo, sh = SWAP_PTS[s]
                    pts = lo if ps["dir"] > 0 else sh
                    pipv = 0.01 if s.endswith("JPY") else 0.0001
                    ps["carry_usd"] += swap_charges_between(d0, t.date()) * max(0.0, -pts) / 10 * pipv * usd_per_price_unit(s, ps["lots"], t)
                elif carry_fn is not None:
                    ps["carry_usd"] += carry_fn(s, ps, d0, t, b, usd_per_price_unit, fxl)
                else:
                    nights = (t.date() - d0).days
                    ps["carry_usd"] += nights * CFD_FINANCING_YR / 365 * b[1] * usd_per_price_unit(s, ps["lots"], t)
        monday = t.date() - timedelta(days=t.date().weekday())
        if mode == "flip" and monday not in chosen and (t.date() > monday or t.hour >= 10):
            ranked = sig.get(monday, [])
            now_dir = {s: d for s, d, sc, v in ranked}
            ex = {s for s, ps in open_pos.items() if s in now_dir and now_dir[s] != ps["dir"]}
            slots = TOP_N - (len(open_pos) - len(ex))
            sel = []
            for s, d, sc, vol in ranked:
                if len(sel) >= slots:
                    break
                if (s in open_pos and s not in ex) or s not in last_bar or sc < entry_score:
                    continue
                pxk = last_bar[s][4]
                upu = usd_per_price_unit(s, 1.0, t)
                per_lot = STOP_VOLS * vol * pxk * upu + rt_cost_usd(s, 1.0, pxk, t)
                if sp[s]["vol_min"] * per_lot > RISK - 0.01:
                    events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "UNAFFORDABLE_SKIPPED", "sym": s})
                    continue
                if carry_ok is not None and not carry_ok(s, d, vol, pxk, t):
                    events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "CARRY_FILTER_SKIPPED", "sym": s})
                    continue
                sel.append((s, d, sc, vol))
            chosen[monday], exits[monday] = sel, ex
        if monday not in chosen and (t.date() > monday or t.hour >= 10):
            ranked, sel = sig.get(monday, []), []
            for s, d, sc, vol in ranked:                  # affordability at last known close (causal)
                if s not in last_bar:
                    continue
                pxk = last_bar[s][4]
                upu = usd_per_price_unit(s, 1.0, t)
                per_lot = STOP_VOLS * vol * pxk * upu + rt_cost_usd(s, 1.0, pxk, t)
                if sp[s]["vol_min"] * per_lot <= RISK - 0.01:
                    sel.append((s, d, sc, vol))
                else:
                    events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "UNAFFORDABLE_SKIPPED", "sym": s})
                if len(sel) == TOP_N:
                    break
            chosen[monday] = sel
        picks = chosen.get(monday, [])
        for s, b in now.items():                         # weekly rebalance at first bar >= Monday 10:00 per symbol
            if done_week.get(s) == monday or t.hour < 10 and t.date() == monday:
                continue
            if t.date() < monday or (t.date() - monday).days > 4:
                continue
            done_week[s] = monday
            pick = [p for p in picks if p[0] == s]
            if mode == "flip":
                if s in open_pos and s in exits.get(monday, ()):
                    close(s, b[1], t, "TREND_FLIP")
            elif s in open_pos and (not pick or pick[0][1] != open_pos[s]["dir"]):
                close(s, b[1], t, "REBALANCE")
            if not pick or s in open_pos or shutdown or blocked_day == t.date():
                continue
            _, d, _, vol = pick[0]
            px = b[1]
            stop_dist = STOP_VOLS * vol * px
            per_lot_risk = stop_dist * usd_per_price_unit(s, 1.0, t) + rt_cost_usd(s, 1.0, px, t)
            step, vmin = sp[s]["vol_step"], sp[s]["vol_min"]
            notional_per_lot = sp[s]["contract"] * px * fx_to_usd(sp[s]["profit_ccy"], t, fxl)
            room = policy["notional_cap"] - sum(x["notional"] for x in open_pos.values()) - 0.01
            lots = math.floor(min((RISK - 0.01) / per_lot_risk, room / notional_per_lot) / step + 1e-9) * step
            lots = round(lots, 8)
            if lots + 1e-12 < vmin:
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "ENTRY_REJECTED", "sym": s, "reason": "MIN_LOT_DOES_NOT_FIT_RISK_OR_NOTIONAL"})
                continue
            upu = usd_per_price_unit(s, 1.0, t)
            contract_eff = upu / 0.0001
            notional = sp[s]["contract"] * lots * px * fx_to_usd(sp[s]["profit_ccy"], t, fxl)
            spr = spread_price(s, px)
            spec = dict(contract=contract_eff, vol_min=vmin, vol_max=1000, vol_step=step, stops_level_pips=0,
                        spread_pips=spr, slip_pips=SLIP_FRAC * spr, commission_usd=COMM_SIDE_PER_LOT_USD[kind(s)],
                        basis_code=1, leverage=100, trade_enabled=True)
            eq = realised + floating(False, t)
            state = dict(open_planned_risk=sum(x["risk"] for x in open_pos.values()),
                         open_notional=sum(x["notional"] for x in open_pos.values()),
                         day_pnl=eq - day_start_eq, total_pnl=eq, free_margin=balance + eq, open_positions=len(open_pos))
            code, risk = rp.check_policy_order(lots, stop_dist, TR_MULT * stop_dist, 10 ** 6,
                                               notional / (contract_eff * lots), spec, state, policy)
            if code != rc.OK:
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "ENTRY_REJECTED", "sym": s, "reason": rp.REASONS[code]})
                continue
            open_pos[s] = {"sym": s, "dir": d, "t": t, "entry": px, "lots": lots, "stop": px - d * stop_dist,
                           "target": px + d * TR_MULT * stop_dist, "carry_usd": 0.0, "risk": risk, "notional": notional}
        for s, b in now.items():                         # stop / target, stop first
            if s not in open_pos:
                continue
            ps = open_pos[s]
            if (b[3] <= ps["stop"]) if ps["dir"] > 0 else (b[2] >= ps["stop"]):
                close(s, ps["stop"], t, "STOP")
            elif (b[2] >= ps["target"]) if ps["dir"] > 0 else (b[3] <= ps["target"]):
                close(s, ps["target"], t, "TARGET")
        for s, b in now.items():
            last_bar[s] = b
        if open_pos:
            eq_w = realised + floating(True, t)
            if eq_w <= -policy["overall"]:
                for s in list(open_pos):
                    b = last_bar[s]
                    close(s, b[3] if open_pos[s]["dir"] > 0 else b[2], t, "OVERALL_SHUTDOWN")
                shutdown = t
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "OVERALL_SHUTDOWN", "equity": round(realised, 2)})
            elif eq_w - day_start_eq <= -policy["daily"]:
                for s in list(open_pos):
                    b = last_bar[s]
                    close(s, b[3] if open_pos[s]["dir"] > 0 else b[2], t, "DAILY_LIMIT")
                blocked_day = t.date()
                events.append({"t": t.strftime("%Y.%m.%d %H:%M"), "event": "DAILY_LIMIT", "equity": round(realised, 2)})
        if shutdown and not open_pos:
            break
    for s in list(open_pos):
        close(s, last_bar[s][4], times[-1], "END_OF_DATA")
    return trades, events, shutdown
