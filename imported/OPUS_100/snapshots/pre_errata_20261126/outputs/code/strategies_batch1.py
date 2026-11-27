"""Batch 1: candidates S001-S010. Each function generate(params) -> list of signal rows. Causal: decision at bar i uses
only bars <= i; fill is next-bar open (engine). Variants are declared in VARIANTS BEFORE any result is seen."""
import math, bisect
from collections import deque, defaultdict
import engine as E
from engine import PIP, SYMS, load, atr_series, ema_series, Emitter


def _atrp(b, cache={}):
    if b.sym not in cache: cache[b.sym] = atr_series(b, 14)
    return cache[b.sym]


# ---------------- S001 time-series momentum (daily decision) ----------------
def s001(p):
    em = Emitter("S001")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(p["L"], b.n - 1):
            if not (b.hour[i] == 10 and b.minute[i] == 0): continue
            ai = a[i]
            if ai != ai: continue
            r = b.c[i] - b.c[i - p["L"]]
            z = r / (ai * math.sqrt(p["L"]))
            if abs(z) < 0.5: continue
            stop = max(20.0, 12 * ai / PIP)
            em.emit(b, i, "BUY" if r > 0 else "SELL", stop, stop * 1.5, p["hold"])
    return em.rows


# ---------------- S002 range-regime mean reversion ----------------
def s002(p):
    em = Emitter("S002"); N = 48
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(N + 1, b.n - 1):
            ai = a[i]
            if ai != ai: continue
            w = b.c[i - N + 1:i + 1]
            net = abs(w[-1] - w[0]); path = sum(abs(w[k] - w[k - 1]) for k in range(1, N))
            if path == 0 or net / path > p["er"]: continue
            m = sum(w) / N; sd = math.sqrt(sum((x - m) ** 2 for x in w) / N)
            if sd == 0: continue
            z = (b.c[i] - m) / sd
            if abs(z) < p["z"]: continue
            tgt = max(5.0, abs(b.c[i] - m) / PIP)
            stop = max(12.0, 3 * ai / PIP)
            em.emit(b, i, "SELL" if z > 0 else "BUY", stop, tgt, 16)
    return em.rows


# ---------------- S003 Asian-range breakout at London open ----------------
def s003(p):
    em = Emitter("S003")
    for s in SYMS:
        b = load(s); hi = {}; lo = {}; done = set()
        for i in range(b.n - 1):
            d = b.date[i]; h = b.hour[i]
            if h <= 6:
                hi[d] = max(hi.get(d, -1), b.h[i]); lo[d] = min(lo.get(d, 9), b.l[i])
            elif p["h0"] <= h <= p["h1"] and d in hi and d not in done:
                rng = (hi[d] - lo[d]) / PIP
                if not (15 <= rng <= 60): continue
                if b.c[i] > hi[d]: side = "BUY"
                elif b.c[i] < lo[d]: side = "SELL"
                else: continue
                done.add(d)
                em.emit(b, i, side, max(10.0, p["sm"] * rng), p["tm"] * rng, 32)
    return em.rows


# ---------------- S004 compression -> expansion breakout ----------------
def s004(p):
    em = Emitter("S004"); R = 16; W = 480
    for s in SYMS:
        b = load(s); win = deque(); srt = []
        rng_prev = [None] * b.n
        for i in range(R, b.n - 1):
            hh = max(b.h[i - R + 1:i + 1]); ll = min(b.l[i - R + 1:i + 1]); rg = hh - ll
            # decision at i uses range of bars i-R..i-1 (prior window) as the squeeze test
            ph = max(b.h[i - R:i]); pl = min(b.l[i - R:i]); prg = ph - pl
            if len(srt) >= W // 2:
                thr = srt[int(p["pct"] * len(srt))]
                if prg <= thr:
                    if b.c[i] > ph: side = "BUY"
                    elif b.c[i] < pl: side = "SELL"
                    else: side = None
                    if side:
                        stop = max(8.0, 1.5 * prg / PIP)
                        em.emit(b, i, side, stop, stop * p["tm"], 32)
            # add prior-window range (known at i) after use
            win.append(prg); bisect.insort(srt, prg)
            if len(win) > W:
                old = win.popleft(); srt.pop(bisect.bisect_left(srt, old))
    return em.rows


# ---------------- S005 cross-pair relative value (USD-basket residual) ----------------
def s005(p):
    em = Emitter("S005"); L = p["L"]
    B = {s: load(s) for s in SYMS}
    common = set(B[SYMS[0]].t)
    for s in SYMS[1:]: common &= set(B[s].t)
    ts = sorted(common)
    ix = {s: [B[s].idx[t] for t in ts] for s in SYMS}
    var = {s: None for s in SYMS}
    for k in range(L, len(ts) - 1):
        ret = {s: math.log(B[s].c[ix[s][k]] / B[s].c[ix[s][k - L]]) for s in SYMS}
        m = sum(ret.values()) / 4
        for s in SYMS:
            res = ret[s] - m
            v = var[s]
            if v is not None and v > 0:
                z = res / math.sqrt(v)
                if abs(z) >= p["z"] and k > 1000:
                    b = B[s]; i = ix[s][k]; a = _atrp(b)[i]
                    if a == a:
                        stop = max(15.0, 4 * a / PIP)
                        em.emit(b, i, "SELL" if z > 0 else "BUY", stop, stop * 0.8, 32)
            var[s] = res * res if v is None else 0.995 * v + 0.005 * res * res   # updated AFTER use
    return em.rows


# ---------------- S006 rolling time-of-day drift ----------------
def s006(p):
    em = Emitter("S006")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        obs = defaultdict(deque)
        for i in range(b.n - 1):
            # decide for slot of bar i+1 using observations from bars completed before/at i
            if (b.dt[i + 1] - b.dt[i]).total_seconds() == 900:
                slot = b.hour[i + 1] * 4 + b.minute[i + 1] // 15
                dq = obs[slot]
                if len(dq) >= 40 and a[i] == a[i]:
                    n = len(dq); m = sum(dq) / n
                    sd = math.sqrt(sum((x - m) ** 2 for x in dq) / (n - 1))
                    if sd > 0 and abs(m / (sd / math.sqrt(n))) >= p["t"]:
                        stop = max(8.0, 2.5 * a[i] / PIP)
                        em.emit(b, i, "BUY" if m > 0 else "SELL", stop, stop * 1.0, 4)
            # now bar i is complete: record its return under its own slot
            sl = b.hour[i] * 4 + b.minute[i] // 15
            dq = obs[sl]; dq.append((b.c[i] - b.o[i]) / PIP)
            if len(dq) > p["days"]: dq.popleft()
    return em.rows


# ---------------- S007 volatility-shock fade ----------------
def s007(p):
    em = Emitter("S007")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(30, b.n - 1):
            ap = a[i - 1]
            if ap != ap: continue
            rg = b.h[i] - b.l[i]
            if rg < p["k"] * ap: continue
            body = b.c[i] - b.o[i]
            if abs(body) < 0.6 * rg: continue
            rp = rg / PIP
            em.emit(b, i, "SELL" if body > 0 else "BUY", max(8.0, 0.8 * rp), max(4.0, p["tm"] * rp), 8)
    return em.rows


# ---------------- S008 pre-fix window drift (London 16:00 fix ~ 18:00 broker, DST-mismatch caveat) ----------------
def s008(p):
    em = Emitter("S008")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(30, b.n - 1):
            if not (b.hour[i] == 17 and b.minute[i] == 15): continue
            j = b.idx.get(b.date[i] + " 15:30:00")
            if j is None or a[i] != a[i]: continue
            r = b.c[i] - b.o[j]
            if abs(r) < 1.0 * a[i]: continue
            side = ("BUY" if r > 0 else "SELL") if p["mode"] == "mom" else ("SELL" if r > 0 else "BUY")
            stop = max(10.0, 3 * a[i] / PIP)
            em.emit(b, i, side, stop, stop, p["hold"])
    return em.rows


# ---------------- S009 failed breakout of prior-day extreme ----------------
def s009(p):
    em = Emitter("S009")
    for s in SYMS:
        b = load(s)
        dh = {}; dl = {}; days = []
        cur = None
        for i in range(b.n - 1):
            d = b.date[i]
            if d not in dh: dh[d] = b.h[i]; dl[d] = b.l[i]; days.append(d)
            else: dh[d] = max(dh[d], b.h[i]); dl[d] = min(dl[d], b.l[i])
            if len(days) < 2 or days[-1] != d: continue
            pd_ = days[-2]; pH, pL = dh[pd_], dl[pd_]
            W = p["w"]; x = p["x"] * PIP
            seg_h = max(b.h[i - W:i]); seg_l = min(b.l[i - W:i])
            if seg_h > pH + x and b.c[i - 1] >= pH and b.c[i] < pH:
                stop = (seg_h - b.c[i]) / PIP + 3
                em.emit(b, i, "SELL", max(8.0, stop), max(8.0, stop), 24)
            elif seg_l < pL - x and b.c[i - 1] <= pL and b.c[i] > pL:
                stop = (b.c[i] - seg_l) / PIP + 3
                em.emit(b, i, "BUY", max(8.0, stop), max(8.0, stop), 24)
    return em.rows


# ---------------- S010 trend pullback to EMA ----------------
def s010(p):
    em = Emitter("S010")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        e_f = ema_series(b.c, p["pb"]); e_m = ema_series(b.c, 96); e_s = ema_series(b.c, 384)
        for i in range(400, b.n - 1):
            ai = a[i]
            if ai != ai: continue
            up = e_m[i] > e_s[i] and e_m[i] > e_m[i - 16]
            dn = e_m[i] < e_s[i] and e_m[i] < e_m[i - 16]
            if up and b.l[i] <= e_f[i] and b.c[i] > e_f[i] and b.c[i] > b.o[i]:
                em.emit(b, i, "BUY", max(10.0, 2.5 * ai / PIP), max(10.0, p["tm"] * ai / PIP), 48)
            elif dn and b.h[i] >= e_f[i] and b.c[i] < e_f[i] and b.c[i] < b.o[i]:
                em.emit(b, i, "SELL", max(10.0, 2.5 * ai / PIP), max(10.0, p["tm"] * ai / PIP), 48)
    return em.rows


CANDS = {
 "S001": dict(fn=s001, family="Time-series momentum (multi-day trend persistence)", variants=[dict(L=480, hold=96), dict(L=960, hold=96), dict(L=480, hold=192)]),
 "S002": dict(fn=s002, family="Range-regime mean reversion (z-score fade when efficiency ratio low)", variants=[dict(z=2.0, er=0.25), dict(z=2.5, er=0.25), dict(z=2.0, er=0.35)]),
 "S003": dict(fn=s003, family="Session-open liquidity breakout of Asian range", variants=[dict(h0=10, h1=12, sm=0.5, tm=1.0), dict(h0=10, h1=12, sm=0.75, tm=1.5), dict(h0=8, h1=11, sm=0.5, tm=1.0)]),
 "S004": dict(fn=s004, family="Volatility compression -> expansion breakout", variants=[dict(pct=0.10, tm=1.5), dict(pct=0.20, tm=1.5), dict(pct=0.10, tm=2.0)]),
 "S005": dict(fn=s005, family="Cross-pair relative value (USD-basket residual convergence)", variants=[dict(L=32, z=2.0), dict(L=96, z=2.0), dict(L=32, z=2.5)]),
 "S006": dict(fn=s006, family="Rolling time-of-day seasonality (causal t-stat gate)", variants=[dict(days=60, t=2.5), dict(days=120, t=2.5), dict(days=60, t=3.0)]),
 "S007": dict(fn=s007, family="Volatility-shock overreaction fade", variants=[dict(k=2.5, tm=0.5), dict(k=3.5, tm=0.5), dict(k=2.5, tm=0.8)]),
 "S008": dict(fn=s008, family="Fixing-window (London 16:00 fix) pre-fix drift", variants=[dict(mode="mom", hold=4), dict(mode="rev", hold=4), dict(mode="mom", hold=8)]),
 "S009": dict(fn=s009, family="Failed breakout / liquidity-sweep of prior-day extreme", variants=[dict(x=2, w=4), dict(x=4, w=4), dict(x=2, w=8)]),
 "S010": dict(fn=s010, family="Trend-pullback continuation (EMA stack)", variants=[dict(pb=32, tm=3.0), dict(pb=48, tm=3.0), dict(pb=32, tm=4.0)]),
}
