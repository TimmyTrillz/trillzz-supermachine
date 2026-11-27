"""Batch 2: candidates S011-S030 (IDs and ideas were registered in CANDIDATE_REGISTER.csv before this file was written).
Same causal conventions as batch 1. Variants are declared in CANDS before any batch-2 result was seen."""
import math
from datetime import timedelta
from collections import deque, defaultdict
import engine as E
from engine import PIP, SYMS, load, ema_series, Emitter
from strategies_batch1 import _atrp


def _side(x, mode):
    up = x > 0
    if mode == "rev": up = not up
    return "BUY" if up else "SELL"


def _common():
    B = {s: load(s) for s in SYMS}
    c = set(B[SYMS[0]].t)
    for s in SYMS[1:]: c &= set(B[s].t)
    ts = sorted(c)
    return B, ts, {s: [B[s].idx[t] for t in ts] for s in SYMS}


# S011 NY-open (broker 15:00) hour range breakout
def s011(p):
    em = Emitter("S011")
    for s in SYMS:
        b = load(s); hi = {}; lo = {}; done = set()
        for i in range(b.n - 1):
            d = b.date[i]; h = b.hour[i]
            if h == 15:
                hi[d] = max(hi.get(d, -1), b.h[i]); lo[d] = min(lo.get(d, 9), b.l[i])
            elif 16 <= h <= p["h1"] and d in hi and d not in done:
                rg = (hi[d] - lo[d]) / PIP
                if not (6 <= rg <= 60): continue
                side = "BUY" if b.c[i] > hi[d] else "SELL" if b.c[i] < lo[d] else None
                if side:
                    done.add(d); em.emit(b, i, side, max(8.0, p["sm"] * rg), p["tm"] * rg, 16)
    return em.rows


# S012 Monday weekly-open gap fade
def s012(p):
    em = Emitter("S012")
    for s in SYMS:
        b = load(s)
        for i in range(1, b.n - 1):
            if (b.dt[i] - b.dt[i - 1]).total_seconds() < 40 * 3600: continue
            gap = (b.o[i] - b.c[i - 1]) / PIP
            if abs(gap) < p["g"]: continue
            # decision on completed first bar i (its close known); fade toward Friday close
            em.emit(b, i, "SELL" if gap > 0 else "BUY", max(8.0, p["sm"] * abs(gap)), max(4.0, p["fill"] * abs(gap)), 32)
    return em.rows


# S013 Friday late-session positioning drift
def s013(p):
    em = Emitter("S013")
    for s in SYMS:
        b = load(s); a = _atrp(b); dopen = {}
        for i in range(b.n - 1):
            d = b.date[i]; dopen.setdefault(d, b.o[i])
            if b.wd[i] == 4 and b.hour[i] == 19 and b.minute[i] == 45 and a[i] == a[i]:
                r = b.c[i] - dopen[d]
                if abs(r) < p["k"] * a[i] * math.sqrt(60): continue
                em.emit(b, i, _side(r, p["mode"]), max(10.0, 6 * a[i] / PIP), max(10.0, 6 * a[i] / PIP), 12)
    return em.rows


# S014 EURUSD -> GBPUSD lead-lag
def s014(p):
    em = Emitter("S014"); B, ts, ix = _common(); L = p["L"]
    ae = _atrp(B["EURUSD"]); ag = _atrp(B["GBPUSD"])
    for k in range(L, len(ts) - 1):
        ie, ig = ix["EURUSD"][k], ix["GBPUSD"][k]
        if ae[ie] != ae[ie] or ag[ig] != ag[ig]: continue
        re_ = (B["EURUSD"].c[ie] - B["EURUSD"].c[ix["EURUSD"][k - L]]) / (ae[ie] * math.sqrt(L))
        rg = (B["GBPUSD"].c[ig] - B["GBPUSD"].c[ix["GBPUSD"][k - L]]) / (ag[ig] * math.sqrt(L))
        if abs(re_) >= p["z"] and abs(rg) < 0.5 * abs(re_) and re_ * rg >= -0.2 * abs(re_):
            stop = max(8.0, 3 * ag[ig] / PIP)
            em.emit(B["GBPUSD"], ig, "BUY" if re_ > 0 else "SELL", stop, stop, 8)
    return em.rows


# S015 AUDUSD/NZDUSD implied-cross spread reversion (two legs)
def s015(p):
    em = Emitter("S015"); B, ts, ix = _common()
    mu = None; var = None; n = 0
    for k in range(len(ts) - 1):
        ia, inz = ix["AUDUSD"][k], ix["NZDUSD"][k]
        x = math.log(B["AUDUSD"].c[ia] / B["NZDUSD"].c[inz])
        if mu is not None and var and var > 0 and n > 1500:
            z = (x - mu) / math.sqrt(var)
            if abs(z) >= p["z"]:
                aa = _atrp(B["AUDUSD"])[ia]; an = _atrp(B["NZDUSD"])[inz]
                if aa == aa and an == an:
                    # AUD rich vs NZD (z>0): SELL AUD leg, BUY NZD leg
                    sa = max(12.0, 3 * aa / PIP); sn = max(12.0, 3 * an / PIP)
                    ra = em.emit(B["AUDUSD"], ia, "SELL" if z > 0 else "BUY", sa, sa, p["hold"])
                    rn = em.emit(B["NZDUSD"], inz, "BUY" if z > 0 else "SELL", sn, sn, p["hold"])
        d = 0.0 if mu is None else x - mu
        mu = x if mu is None else mu + p["a"] * (x - mu)
        var = 0.0 if var is None else (1 - p["a"]) * (var + p["a"] * d * d)
        n += 1
    return em.rows


# S016 efficiency-ratio regime switch (trend follow vs fade of 32-bar channel breaks)
def s016(p):
    em = Emitter("S016"); N = 96; D = 32
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(N + 1, b.n - 1):
            if a[i] != a[i]: continue
            net = abs(b.c[i] - b.c[i - N]); path = sum(abs(b.c[k] - b.c[k - 1]) for k in range(i - N + 1, i + 1))
            if path == 0: continue
            er = net / path
            ph = max(b.h[i - D:i]); pl = min(b.l[i - D:i])
            brk = "BUY" if b.c[i] > ph else "SELL" if b.c[i] < pl else None
            if not brk: continue
            stop = max(12.0, 3 * a[i] / PIP)
            if er >= p["hi"]: em.emit(b, i, brk, stop, 2 * stop, 24)
            elif er <= p["lo"]: em.emit(b, i, "SELL" if brk == "BUY" else "BUY", stop, stop, 16)
    return em.rows


# S017 NR7 + inside bar breakout
def s017(p):
    em = Emitter("S017")
    for s in SYMS:
        b = load(s)
        for i in range(10, b.n - 1):
            j = i - 1; rj = b.h[j] - b.l[j]
            if rj == 0 or any(b.h[k] - b.l[k] <= rj for k in range(j - 6, j)): continue   # j narrowest of 7 (strict)
            if not (b.h[j] <= b.h[j - 1] and b.l[j] >= b.l[j - 1]): continue            # inside bar
            if p["vol"] and b.v[j] > 0.8 * (sum(b.v[j - 6:j]) / 6): continue
            side = "BUY" if b.c[i] > b.h[j] else "SELL" if b.c[i] < b.l[j] else None
            if side:
                stop = max(8.0, 1.5 * (b.h[j] - b.l[j]) / PIP + 4)
                em.emit(b, i, side, stop, stop * p["tm"], 24)
    return em.rows


# S018 RSI(2) short-horizon exhaustion reversal
def s018(p):
    em = Emitter("S018")
    for s in SYMS:
        b = load(s); a = _atrp(b); ag = al = None
        e200 = ema_series(b.c, 200)
        for i in range(1, b.n - 1):
            ch = b.c[i] - b.c[i - 1]; g = max(ch, 0); l_ = max(-ch, 0)
            if ag is None: ag, al = g, l_
            else: ag = (ag + g) / 2.0; al = (al + l_) / 2.0   # Wilder n=2
            if i < 50 or a[i] != a[i]: continue
            rsi = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
            stop = max(8.0, 3 * a[i] / PIP)
            if rsi <= p["th"] and (not p["trend"] or b.c[i] > e200[i]): em.emit(b, i, "BUY", stop, stop * p["tm"], 8)
            elif rsi >= 100 - p["th"] and (not p["trend"] or b.c[i] < e200[i]): em.emit(b, i, "SELL", stop, stop * p["tm"], 8)
    return em.rows


# S019 round-number rejection
def s019(p):
    em = Emitter("S019"); step = p["step"] * PIP
    for s in SYMS:
        b = load(s)
        for i in range(2, b.n - 1):
            lvl = round(b.c[i] / step) * step
            for L_ in (lvl - step, lvl, lvl + step):
                if b.h[i] >= L_ >= b.l[i] and abs(b.h[i] - b.l[i]) > 0:
                    if b.h[i] - L_ >= p["w"] * PIP and b.c[i] < L_ - 0.5 * PIP and b.o[i] < L_:
                        em.emit(b, i, "SELL", 12.0, 12.0 * p["tm"], 16); break
                    if L_ - b.l[i] >= p["w"] * PIP and b.c[i] > L_ + 0.5 * PIP and b.o[i] > L_:
                        em.emit(b, i, "BUY", 12.0, 12.0 * p["tm"], 16); break
    return em.rows


# S020 first London hour predicts the next two hours
def s020(p):
    em = Emitter("S020")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(8, b.n - 1):
            if not (b.hour[i] == 10 and b.minute[i] == 45): continue
            j = b.idx.get(b.date[i] + " 10:00:00")
            if j is None or a[i] != a[i]: continue
            r = b.c[i] - b.o[j]
            if abs(r) < p["k"] * a[i] * 2: continue
            em.emit(b, i, _side(r, p["mode"]), max(10.0, 5 * a[i] / PIP), max(10.0, 5 * a[i] / PIP), 8)
    return em.rows


# S021 US-afternoon -> Asian-session overnight drift
def s021(p):
    em = Emitter("S021")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(8, b.n - 1):
            if not (b.hour[i] == 1 and b.minute[i] == 0): continue
            pd_ = b.idx.get(b.t[i][:10] + " 00:00:00")
            if pd_ is None or pd_ < 40 or a[i] != a[i]: continue
            j = pd_ - 1
            # previous trading day's 15:00 bar
            k = j
            while k > 0 and not (b.hour[k] == 15 and b.minute[k] == 0): k -= 1
            if pd_ - k > 120: continue
            r = b.c[pd_ - 1] - b.o[k]
            if abs(r) < p["k"] * a[i] * 4: continue
            em.emit(b, i, _side(r, p["mode"]), max(8.0, 3 * a[i] / PIP), max(8.0, 3 * a[i] / PIP), 16)
    return em.rows


# S022 tick-volume surge breakout (slot-normalised)
def s022(p):
    em = Emitter("S022")
    for s in SYMS:
        b = load(s); a = _atrp(b); obs = defaultdict(lambda: deque(maxlen=20))
        for i in range(10, b.n - 1):
            sl = b.hour[i] * 4 + b.minute[i] // 15; dq = obs[sl]
            if len(dq) >= 15 and a[i] == a[i]:
                med = sorted(dq)[len(dq) // 2]
                if med > 0 and b.v[i] >= p["k"] * med:
                    ph = max(b.h[i - 8:i]); pl = min(b.l[i - 8:i])
                    if b.c[i] > ph: side = "BUY"
                    elif b.c[i] < pl: side = "SELL"
                    else: side = None
                    if side: em.emit(b, i, side, max(10.0, 3 * a[i] / PIP), max(10.0, p["tm"] * 3 * a[i] / PIP), 16)
            dq.append(b.v[i])    # appended after use
    return em.rows


# S023 Donchian multi-day channel breakout
def s023(p):
    em = Emitter("S023"); N = p["N"]
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(N + 1, b.n - 1):
            if b.minute[i] != 45 or a[i] != a[i]: continue          # evaluate once per hour to limit churn
            ph = max(b.h[i - N:i]); pl = min(b.l[i - N:i])
            side = "BUY" if b.c[i] > ph else "SELL" if b.c[i] < pl else None
            if side:
                stop = max(30.0, 12 * a[i] / PIP)
                em.emit(b, i, side, stop, 2 * stop, p["hold"])
    return em.rows


# S024 Bollinger-inside-Keltner squeeze release
def s024(p):
    em = Emitter("S024"); N = 20
    for s in SYMS:
        b = load(s); a = _atrp(b); e20 = ema_series(b.c, N); sq = False
        for i in range(N + 1, b.n - 1):
            if a[i] != a[i]: continue
            w = b.c[i - N + 1:i + 1]; m = sum(w) / N; sd = math.sqrt(sum((x - m) ** 2 for x in w) / N)
            now_sq = 2 * sd < p["kc"] * a[i]
            if sq and not now_sq:                                    # release at completed bar i
                side = "BUY" if b.c[i] > e20[i] else "SELL"
                stop = max(10.0, 3 * a[i] / PIP); em.emit(b, i, side, stop, stop * p["tm"], 24)
            sq = now_sq
    return em.rows


# S025 realized-skewness reversal
def s025(p):
    em = Emitter("S025"); N = p["N"]
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(N + 1, b.n - 1):
            if not (b.hour[i] == 10 and b.minute[i] == 0) or a[i] != a[i]: continue
            r = [b.c[k] - b.c[k - 1] for k in range(i - N + 1, i + 1)]
            m = sum(r) / N; v = sum((x - m) ** 2 for x in r) / N
            if v == 0: continue
            sk = sum((x - m) ** 3 for x in r) / N / v ** 1.5
            if abs(sk) < p["k"]: continue
            stop = max(15.0, 8 * a[i] / PIP)
            em.emit(b, i, "SELL" if sk > 0 else "BUY", stop, stop, 96)
    return em.rows


# S026 variance-ratio autocorrelation regime switch
def s026(p):
    em = Emitter("S026"); W = 960; q = 4
    for s in SYMS:
        b = load(s); a = _atrp(b); r1 = deque(); r4 = deque(); s1 = s4 = 0.0
        for i in range(q, b.n - 1):
            x1 = b.c[i] - b.c[i - 1]; x4 = b.c[i] - b.c[i - q]
            r1.append(x1 * x1); s1 += x1 * x1; r4.append(x4 * x4); s4 += x4 * x4
            if len(r1) > W:
                s1 -= r1.popleft(); s4 -= r4.popleft()
            if len(r1) < W or b.minute[i] != 45 or a[i] != a[i] or s1 == 0: continue
            vr = (s4 / W) / (q * s1 / W)
            if abs(x4) < 1.0 * a[i] * 2: continue
            stop = max(8.0, 3 * a[i] / PIP)
            if vr >= 1 + p["d"]: em.emit(b, i, "BUY" if x4 > 0 else "SELL", stop, stop * 1.5, 8)
            elif vr <= 1 - p["d"]: em.emit(b, i, "SELL" if x4 > 0 else "BUY", stop, stop, 8)
    return em.rows


# S027 New-York-open (broker 15:00) reversal of the London-session move
def s027(p):
    em = Emitter("S027")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(8, b.n - 1):
            if not (b.hour[i] == 14 and b.minute[i] == 45): continue
            j = b.idx.get(b.date[i] + " 10:00:00")
            if j is None or a[i] != a[i]: continue
            r = b.c[i] - b.o[j]
            if abs(r) < p["k"] * a[i] * math.sqrt(20): continue
            stop = max(10.0, 4 * a[i] / PIP)
            em.emit(b, i, "SELL" if r > 0 else "BUY", stop, stop, p["hold"])
    return em.rows


# S028 Asian-session AUD/NZD move leads EUR/GBP in the London morning
def s028(p):
    em = Emitter("S028"); B = {s: load(s) for s in SYMS}
    for tgt in ("EURUSD", "GBPUSD"):
        b = B[tgt]; a = _atrp(b)
        for i in range(8, b.n - 1):
            if not (b.hour[i] == 8 and b.minute[i] == 45) or a[i] != a[i]: continue
            tot = 0.0; ok = True
            for lead in ("AUDUSD", "NZDUSD"):
                bl = B[lead]; j0 = bl.idx.get(b.date[i] + " 02:00:00"); j1 = bl.idx.get(b.date[i] + " 08:45:00")
                if j0 is None or j1 is None: ok = False; break
                tot += math.log(bl.c[j1] / bl.o[j0])
            if not ok: continue
            thr = p["k"] * a[i] / b.c[i] * math.sqrt(26)
            if abs(tot / 2) < thr: continue
            em.emit(b, i, _side(tot, p["mode"]), max(10.0, 4 * a[i] / PIP), max(10.0, 4 * a[i] / PIP), 16)
    return em.rows


# S029 prior-week high/low breakout continuation
def s029(p):
    em = Emitter("S029")
    for s in SYMS:
        b = load(s); a = _atrp(b); wk = {}; order = []
        for i in range(b.n - 1):
            key = b.dt[i].isocalendar()[:2]
            if key not in wk: wk[key] = [b.h[i], b.l[i]]; order.append(key)
            else: wk[key][0] = max(wk[key][0], b.h[i]); wk[key][1] = min(wk[key][1], b.l[i])
            if len(order) < 2 or order[-1] != key or a[i] != a[i] or b.dt[i].weekday() == 0: continue
            pH, pL = wk[order[-2]]
            stop = max(20.0, 8 * a[i] / PIP)
            if b.c[i - 1] <= pH + p["x"] * PIP < b.c[i]: em.emit(b, i, "BUY", stop, stop * p["tm"], 96)
            elif b.c[i - 1] >= pL - p["x"] * PIP > b.c[i]: em.emit(b, i, "SELL", stop, stop * p["tm"], 96)
    return em.rows


# S030 month-end rebalancing window
def s030(p):
    em = Emitter("S030")
    for s in SYMS:
        b = load(s); a = _atrp(b)
        for i in range(8, b.n - 1):
            if not (b.hour[i] == 17 and b.minute[i] == 15) or a[i] != a[i]: continue
            m = b.t[i][:7]
            d0 = b.dt[i].date(); nd = d0 + timedelta(days=1)
            while nd.weekday() >= 5: nd += timedelta(days=1)     # calendar-only rule: last Mon-Fri day of month
            if nd.strftime("%Y.%m") == m: continue
            j0 = next((k for k in range(i, -1, -1) if b.t[k][:7] != m), None)
            if j0 is None: continue
            r = b.c[i] - b.c[j0]
            if abs(r) < p["k"] * a[i] * math.sqrt(1000): continue
            em.emit(b, i, _side(r, p["mode"]), max(15.0, 8 * a[i] / PIP), max(15.0, 8 * a[i] / PIP), 16)
    return em.rows


CANDS = {
 "S011": dict(fn=s011, family="NY-open hour range breakout", variants=[dict(h1=17, sm=0.75, tm=1.0), dict(h1=18, sm=1.0, tm=1.5), dict(h1=17, sm=1.0, tm=1.0)]),
 "S012": dict(fn=s012, family="Weekend-gap fade (Monday open)", variants=[dict(g=3, sm=2.0, fill=0.8), dict(g=6, sm=2.0, fill=0.8), dict(g=3, sm=3.0, fill=1.0)]),
 "S013": dict(fn=s013, family="Friday late-session position-squaring drift", variants=[dict(mode="mom", k=0.5), dict(mode="rev", k=0.5), dict(mode="rev", k=1.0)]),
 "S014": dict(fn=s014, family="EURUSD->GBPUSD lead-lag catch-up", variants=[dict(L=2, z=1.5), dict(L=4, z=1.5), dict(L=4, z=2.0)]),
 "S015": dict(fn=s015, family="AUD/NZD implied-cross spread reversion (2 legs)", variants=[dict(a=0.002, z=2.0, hold=48), dict(a=0.002, z=2.5, hold=48), dict(a=0.0005, z=2.0, hold=96)]),
 "S016": dict(fn=s016, family="Efficiency-ratio regime switch (trend vs fade channel breaks)", variants=[dict(hi=0.30, lo=0.10), dict(hi=0.35, lo=0.15), dict(hi=0.25, lo=0.10)]),
 "S017": dict(fn=s017, family="NR7 inside-bar breakout", variants=[dict(vol=False, tm=1.5), dict(vol=True, tm=1.5), dict(vol=False, tm=2.0)]),
 "S018": dict(fn=s018, family="RSI(2) exhaustion reversal", variants=[dict(th=5, trend=False, tm=1.0), dict(th=10, trend=False, tm=1.0), dict(th=5, trend=True, tm=1.0)]),
 "S019": dict(fn=s019, family="Round-number level rejection", variants=[dict(step=50, w=2, tm=1.0), dict(step=100, w=2, tm=1.0), dict(step=50, w=4, tm=1.0)]),
 "S020": dict(fn=s020, family="First-London-hour direction predicts next hours", variants=[dict(mode="mom", k=0.5), dict(mode="rev", k=0.5), dict(mode="mom", k=1.0)]),
 "S021": dict(fn=s021, family="US-afternoon -> Asian-session overnight drift", variants=[dict(mode="mom", k=0.5), dict(mode="rev", k=0.5), dict(mode="mom", k=1.0)]),
 "S022": dict(fn=s022, family="Tick-volume surge confirmed breakout", variants=[dict(k=2.0, tm=1.5), dict(k=3.0, tm=1.5), dict(k=2.0, tm=2.0)]),
 "S023": dict(fn=s023, family="Donchian multi-day channel trend", variants=[dict(N=1920, hold=384), dict(N=960, hold=192), dict(N=1920, hold=768)]),
 "S024": dict(fn=s024, family="Bollinger-inside-Keltner squeeze release (overlaps S004 family)", variants=[dict(kc=1.5, tm=1.5), dict(kc=1.2, tm=1.5), dict(kc=1.5, tm=2.0)]),
 "S025": dict(fn=s025, family="Realized-skewness reversal", variants=[dict(N=96, k=0.5), dict(N=192, k=0.5), dict(N=96, k=1.0)]),
 "S026": dict(fn=s026, family="Variance-ratio autocorrelation regime switch", variants=[dict(d=0.10), dict(d=0.15), dict(d=0.05)]),
 "S027": dict(fn=s027, family="NY-open reversal of London-session move", variants=[dict(k=1.0, hold=16), dict(k=1.5, hold=16), dict(k=1.0, hold=32)]),
 "S028": dict(fn=s028, family="Asian AUD/NZD move leads EUR/GBP London morning", variants=[dict(mode="mom", k=0.5), dict(mode="rev", k=0.5), dict(mode="mom", k=1.0)]),
 "S029": dict(fn=s029, family="Prior-week high/low breakout continuation", variants=[dict(x=2, tm=1.5), dict(x=5, tm=1.5), dict(x=2, tm=2.5)]),
 "S030": dict(fn=s030, family="Month-end rebalancing window drift", variants=[dict(mode="rev", k=0.5), dict(mode="mom", k=0.5), dict(mode="rev", k=1.0)]),
}
