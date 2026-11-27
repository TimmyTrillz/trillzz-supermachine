"""ENGINE v2.0.0 - versioned upgrade. engine.py (v1) and ALL v1 results are left untouched.

Fixes relative to v1 (see ENGINE_V2_DELTA.md):
 D1 stop gaps: if ANY bar after entry opens beyond the stop, fill at the (worse) open, not at the stop level.
 D2 target gaps: if a bar opens beyond the target, fill at the (better) open (v1 ignored the favourable gap).
 D3 floating-equity accounting: mark-to-market uses the actual entry fill (incl. entry spread/slippage) and the
    correct side (bid for longs, ask for shorts); v1 used the bid open and omitted entry spread.
 D4 swap hook: explicit per-night swap parameter (default 0 = NOT modelled, flagged); v1 had no hook.
 D5 trade records carry entry/exit prices and timestamps for audit.
Everything else (next-bar fills, spread model, commission, stress scenario, same-bar stop-first, gap flatten) is
identical to v1 so that v1->v2 differences can be attributed to D1-D5 only.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E1
from engine import SYMS, load, Bars, PIP, PIP_USD, spread_pips, SCEN, COMMISSION, stats, Emitter, write_signals

ENGINE_VERSION = "2.0.0"
SWAP_PIPS_PER_NIGHT = {"long": 0.0, "short": 0.0}   # NOT MODELLED (no rate/swap data) - flagged in all reports


def simulate_v2(rows, scen="base", commission=None, swap=None):
    commission = COMMISSION if commission is None else commission
    swap = swap or SWAP_PIPS_PER_NIGHT
    trades = []
    for (sid, sym, sig_t, side, stop, tgt, hold) in rows:
        b = load(sym); i = b.idx[sig_t]; e = i + 1
        sp = spread_pips(sym, b.hour[e], scen) * PIP; slip = SCEN[scen][1] * PIP
        if side == "BUY":
            entry = b.o[e] + sp + slip; stop_px, tgt_px = entry - stop * PIP, entry + tgt * PIP
        else:
            entry = b.o[e] - slip; stop_px, tgt_px = entry + stop * PIP, entry - tgt * PIP
        exit_px = None; reason = None; j = e; last = min(e + hold - 1, b.n - 1)
        while True:
            spj = spread_pips(sym, b.hour[j], scen) * PIP
            if side == "BUY":                          # exits sell at bid; levels tested on bid
                o_, lo, hi = b.o[j], b.l[j], b.h[j]
                if o_ <= stop_px: exit_px, reason = o_, "stop_gap" if j > e else "stop_gap_entry"          # D1
                elif lo <= stop_px: exit_px, reason = stop_px, "stop"
                elif o_ >= tgt_px: exit_px, reason = o_, "target_gap"                                      # D2
                elif hi >= tgt_px: exit_px, reason = tgt_px, "target"
            else:                                      # exits buy at ask = bid + spread
                o_, lo, hi = b.o[j] + spj, b.l[j] + spj, b.h[j] + spj
                if o_ >= stop_px: exit_px, reason = o_, "stop_gap" if j > e else "stop_gap_entry"
                elif hi >= stop_px: exit_px, reason = stop_px, "stop"
                elif o_ <= tgt_px: exit_px, reason = o_, "target_gap"
                elif lo <= tgt_px: exit_px, reason = tgt_px, "target"
            if exit_px is not None: break
            if j >= last or b.pre_gap[j]:
                exit_px = b.c[j] if side == "BUY" else b.c[j] + spj
                reason = "time" if j >= last else "gap_flat"
                break
            j += 1
        exit_fill = exit_px - slip if side == "BUY" else exit_px + slip
        pips = ((exit_fill - entry) if side == "BUY" else (entry - exit_fill)) / PIP
        nights = sum(1 for k in range(e + 1, j + 1) if b.date[k] != b.date[k - 1])   # D4 (zero by default)
        pips -= nights * swap["long" if side == "BUY" else "short"]
        net = pips * PIP_USD - commission
        trades.append(dict(sid=sid, sym=sym, side=side, sig_t=sig_t, entry_i=e, exit_i=j, reason=reason, pips=pips, net=net,
                           year=sig_t[:4], entry_t=b.t[e], exit_t=b.t[j], stop=stop, risk=stop * PIP_USD,
                           entry_px=entry, exit_px=exit_fill, engine="2.0.0"))
    return trades


def daily_equity_v2(trades, balance=5000.0, scen="base", commission=None):
    """Closed P&L at exit date + floating mark at each date's last bar for trades still open (D3)."""
    commission = COMMISSION if commission is None else commission
    if not trades: return [], 0.0, balance
    days = sorted({d for s in SYMS for d in load(s).date if "2023.01.01" <= d <= "2024.12.31"})
    realized = {d: 0.0 for d in days}; floating = {d: 0.0 for d in days}
    for tr in trades:
        b = load(tr["sym"]); lastc = {}
        for k in range(tr["entry_i"], tr["exit_i"] + 1): lastc[b.date[k]] = k
        ed = b.date[tr["exit_i"]]
        for d, k in lastc.items():
            if d == ed or d not in floating: continue
            if tr["side"] == "BUY": mv = (b.c[k] - tr["entry_px"]) / PIP                      # mark at bid vs ask entry
            else: mv = (tr["entry_px"] - (b.c[k] + spread_pips(tr["sym"], b.hour[k], scen) * PIP)) / PIP   # mark at ask
            floating[d] += mv * PIP_USD - commission                                         # commission already owed
        if ed in realized: realized[ed] += tr["net"]
    eq = []; bal = balance
    for d in days:
        bal += realized[d]; eq.append((d, bal + floating[d]))
    peak = balance; mdd = 0.0
    for _, v in eq: peak = max(peak, v); mdd = max(mdd, peak - v)
    return eq, mdd, bal
