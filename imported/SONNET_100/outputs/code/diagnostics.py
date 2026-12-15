"""Pre-registered unconditional event studies / predictive diagnostics for H1-H5 (see NEXT_BATCH_REGISTER.csv + ERRATA).
No strategy is back-tested here. Output: NEXT_BATCH_RESULTS.csv (diagnostic rows), audit/h2_range_cost_by_hour.csv.
Run: python -I diagnostics.py"""
import sys, os, csv, json, math, random, bisect, hashlib, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, engine
from engine import SPREAD, SCEN, spread_pips

OUT = os.path.join(ROOT, 'outputs')
# guard: register must be unchanged since pre-registration
reg_hash = hashlib.sha256(open(os.path.join(OUT, 'NEXT_BATCH_REGISTER.csv'), 'rb').read()).hexdigest()
assert reg_hash == open(os.path.join(OUT, 'NEXT_BATCH_REGISTER.sha256')).read().split()[0], 'register changed after registration!'
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
T0 = dt.datetime(2023, 1, 1)
B = 2000; SEED = 20261119
EXCL = [(dt.date(2023, 3, 12), dt.date(2023, 3, 25)), (dt.date(2023, 10, 29), dt.date(2023, 11, 4)), (dt.date(2024, 3, 10), dt.date(2024, 3, 30)), (dt.date(2024, 10, 27), dt.date(2024, 11, 2))]
def excluded(d): return any(a <= d <= b for a, b in EXCL)

def cost(sym, side, t_f, t_x, scen):
    sm, slip, comm = SCEN[scen]
    sp = spread_pips(sym, t_f if side == 'BUY' else t_x, sm)
    return sp + 2 * slip + comm / 0.10

def wk(d): return d.toordinal() // 7

def boot(ev, key, w=None):
    """ev: list of dict with 'week' and numeric field key (optionally weight). Returns CI90/CI99 of the (weighted) mean over calendar-week blocks."""
    blocks = {}
    for e in ev:
        x = e[key]; ww = e.get('w', 1.0); b = blocks.setdefault(e['week'], [0.0, 0.0]); b[0] += x * ww; b[1] += ww
    arr = list(blocks.values()); rnd = random.Random(SEED); m = []
    for _ in range(B):
        s = c = 0.0
        for _j in range(len(arr)):
            b = arr[rnd.randrange(len(arr))]; s += b[0]; c += b[1]
        m.append(s / c if c else 0.0)
    m.sort(); q = lambda p: m[min(B - 1, max(0, int(p * B)))]
    return q(0.05), q(0.95), q(0.005), q(0.995), sum(1 for x in m if x <= 0) / B

def wmean(ev, key):
    c = sum(e.get('w', 1.0) for e in ev)
    return sum(e[key] * e.get('w', 1.0) for e in ev) / c if c else float('nan')

RES = []
def summarize(h, test, subset, ev, note='', implement_eligible=True):
    """ev entries: year, week, gross (pips, in the direction of the hypothesis), cb (base cost pips), cs (stress cost pips), optional w"""
    for e in ev: e['post'] = e['gross'] - e['cb']; e['post_s'] = e['gross'] - e['cs']
    n = len(ev); r = {'hypothesis': h, 'test': test, 'subset': subset, 'n_total': n}
    for y in (2023, 2024): r[f'n_{y}'] = sum(1 for e in ev if e['year'] == y)
    if n < 10:
        r.update({'note': 'too few events ' + note}); RES.append(r); return r
    r['mean_gross_pips'] = round(wmean(ev, 'gross'), 3); r['mean_cost_base_pips'] = round(wmean(ev, 'cb'), 3)
    r['mean_post_cost_pips'] = round(wmean(ev, 'post'), 3); r['mean_post_cost_stress_pips'] = round(wmean(ev, 'post_s'), 3)
    for y in (2023, 2024):
        sub = [e for e in ev if e['year'] == y]
        r[f'gross_{y}'] = round(wmean(sub, 'gross'), 3) if sub else ''; r[f'post_{y}'] = round(wmean(sub, 'post'), 3) if sub else ''
    lo90, hi90, lo99, hi99, pb = boot(ev, 'post')
    glo, ghi, g99lo, g99hi, _ = boot(ev, 'gross')
    r.update({'post_ci90_low': round(lo90, 3), 'post_ci90_high': round(hi90, 3), 'post_ci99_low': round(lo99, 3), 'post_ci99_high': round(hi99, 3), 'p_boot_post_le_0': round(pb, 4),
              'gross_ci99_low': round(g99lo, 3), 'gross_ci99_high': round(g99hi, 3), 'breakeven_gross_needed_pips': r['mean_cost_base_pips'],
              'trades_per_year_est': round(n / 2.0, 0)})
    ok = (lo99 > 0 and isinstance(r.get('post_2023'), float) and r['post_2023'] > 0 and isinstance(r.get('post_2024'), float) and r['post_2024'] > 0 and n / 2.0 >= 100)
    r['meets_implement_rule'] = 'YES' if (ok and implement_eligible) else 'NO'
    r['note'] = note; RES.append(r); return r

def bar_at(sym, d, h, m):
    return ctx[sym]['tindex'].get(f"{d.year:04d}.{d.month:02d}.{d.day:02d} {h:02d}:{m:02d}:00")

# ------------------------------------------------------------------ H1 W-pattern windows
def h1():
    days = sorted({x.date() for x in ctx['EURUSD']['dt'] if x >= T0})
    def window(sym, hs, ms, he, me, nb, side, label, elig=True, subset=None):
        d_ = ctx[sym]; ev = []
        for day in days:
            if day.weekday() > 4 or excluded(day): continue
            f = bar_at(sym, day, hs, ms)
            if f is None or f + nb - 1 >= d_['n']: continue
            x = f + nb - 1
            if d_['dt'][x] != dt.datetime(day.year, day.month, day.day, he, me): continue
            g = (d_['o'][f] - d_['c'][x]) / PIP if side == 'SELL' else (d_['c'][x] - d_['o'][f]) / PIP
            ev.append({'year': day.year, 'week': wk(day), 'gross': g, 'cb': cost(sym, side, d_['dt'][f], d_['dt'][x], 'base'), 'cs': cost(sym, side, d_['dt'][f], d_['dt'][x], 's15')})
        return ev
    E = {s: window(s, 9, 0, 15, 0, 25, 'SELL', 'E') for s in ('EURUSD', 'GBPUSD')}
    L = {s: window(s, 18, 0, 23, 45, 24, 'BUY', 'L') for s in SYMS}
    for s, ev in E.items(): summarize('H1', 'LegE short 09:00-15:15 (25 bars)', s, ev, 'per pair, registered window')
    summarize('H1', 'LegE short 09:00-15:15 (25 bars)', 'EURUSD+GBPUSD pooled', E['EURUSD'] + E['GBPUSD'], 'REGISTERED primary test for leg E')
    for s, ev in L.items(): summarize('H1', 'LegL long 18:00-24:00 (24 bars)', s, ev, 'per pair, registered window')
    summarize('H1', 'LegL long 18:00-24:00 (24 bars)', 'all 4 pooled', sum(L.values(), []), 'REGISTERED primary test for leg L')
    # context only (non-registered end times) - NOT used for decisions
    for (he, me, nb) in ((20, 45, 12), (21, 45, 16), (22, 45, 20)):
        ev = sum((window(s, 18, 0, he, me, nb, 'BUY', 'Lctx') for s in SYMS), [])
        summarize('H1', f'CONTEXT leg L long 18:00 to {he:02d}:{me+15 if me<45 else 0:02d}'.replace('00:00', '24:00') if False else f'CONTEXT leg L long 18:00, {nb} bars', 'all 4 pooled', ev, 'non-registered context; not used for implement decision', implement_eligible=False)
    # unconditional mean 15-min return profile by broker hour for EURUSD (context for timezone calibration): where is the fix-hour volatility spike?
    prof = {}
    for s in SYMS:
        d_ = ctx[s]
        for i in range(d_['start'], d_['n']):
            prof.setdefault((s, d_['slot'][i]), []).append(d_['rng'][i])
    with open(os.path.join(OUT, 'audit', 'h1_slot_range_profile.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['slot', 'broker_time'] + SYMS)
        for sl in range(96): w.writerow([sl, f'{sl//4:02d}:{(sl%4)*15:02d}'] + [round(sum(prof[(s, sl)]) / len(prof[(s, sl)]), 2) for s in SYMS])

# ------------------------------------------------------------------ H2 cost-aware timing
def h2():
    rows = []
    for sl_h in range(24):
        r = {'broker_hour': sl_h}
        for s in SYMS:
            d_ = ctx[s]; xs = [d_['rng'][i] for i in range(d_['start'], d_['n']) if d_['dt'][i].hour == sl_h]
            c = SPREAD[s] * (2 if sl_h in (23, 0) else 1) + 0.2
            r[s + '_mean_range_pips'] = round(sum(xs) / len(xs), 2); r[s + '_range_over_cost'] = round(sum(xs) / len(xs) / c, 2)
        rows.append(r)
    with open(os.path.join(OUT, 'audit', 'h2_range_cost_by_hour.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # overlay test on selected-config trade sets (engine v1 originals)
    A = []; Bg = []
    for fn in sorted(os.listdir(OUT)):
        if fn.startswith('trades_S') and fn.endswith('_selected_base.csv'):
            for r in csv.DictReader(open(os.path.join(OUT, fn))):
                t = dt.datetime.strptime(r['fill_time'], FMT); e = {'year': t.year, 'week': wk(t.date()), 'x': float(r['pips_net']), 'id': fn[7:11]}
                (A if 15 <= t.hour <= 18 else Bg).append(e)
    def diff_boot(a, b):
        blocks = {}
        for e in a: blocks.setdefault(e['week'], [0, 0, 0, 0])[0:2] = [blocks.get(e['week'], [0, 0, 0, 0])[0] + e['x'], blocks.get(e['week'], [0, 0, 0, 0])[1] + 1]
        for e in b:
            bl = blocks.setdefault(e['week'], [0, 0, 0, 0]); bl[2] += e['x']; bl[3] += 1
        arr = list(blocks.values()); rnd = random.Random(SEED); ds = []
        for _ in range(B):
            sa = ca = sb = cb = 0.0
            for _j in range(len(arr)):
                x = arr[rnd.randrange(len(arr))]; sa += x[0]; ca += x[1]; sb += x[2]; cb += x[3]
            if ca and cb: ds.append(sa / ca - sb / cb)
        ds.sort(); return ds[int(.005 * len(ds))], ds[int(.995 * len(ds))], ds[int(.05 * len(ds))], ds[int(.95 * len(ds))]
    for lab, yrs in (('pooled', (2023, 2024)), ('2023', (2023,)), ('2024', (2024,))):
        a = [e for e in A if e['year'] in yrs]; b = [e for e in Bg if e['year'] in yrs]
        ma = sum(e['x'] for e in a) / len(a); mb = sum(e['x'] for e in b) / len(b); lo99, hi99, lo90, hi90 = diff_boot(a, b)
        RES.append({'hypothesis': 'H2', 'test': 'overlay: mean net pips/trade, fills 15:00-18:59 minus other hours (20 selected v1 configs pooled)', 'subset': lab, 'n_total': len(a) + len(b),
                    'n_2023': sum(1 for e in a + b if e['year'] == 2023), 'n_2024': sum(1 for e in a + b if e['year'] == 2024), 'mean_gross_pips': round(ma - mb, 3),
                    'post_ci90_low': round(lo90, 3), 'post_ci90_high': round(hi90, 3), 'post_ci99_low': round(lo99, 3), 'post_ci99_high': round(hi99, 3),
                    'meets_implement_rule': 'NO (overlay: never a strategy)', 'note': f'overlap-hours mean {ma:.3f} (n={len(a)}) vs other {mb:.3f} (n={len(b)}); trades are net of cost; both are negative-expectancy sets'})

# ------------------------------------------------------------------ H3 variance ratio regime
def h3():
    ev_all = []; byday = {}
    for s in SYMS:
        d_ = ctx[s]; hr = {}
        for i in range(d_['n']):
            if d_['dt'][i].minute == 45: hr[d_['dt'][i].replace(minute=0)] = (d_['c'][i], d_['dt'][i].date(), i)
        hrs = sorted(hr); r = {}  # r[h] = close_h - close_{h-1} if consecutive
        for a, b in zip(hrs, hrs[1:]):
            if b - a == dt.timedelta(hours=1): r[b] = (hr[b][0] - hr[a][0]) / PIP
        days = sorted({h.date() for h in hrs}); dayhours = {}
        for h in r: dayhours.setdefault(h.date(), []).append(h)
        for di, day in enumerate(days):
            if dt.datetime(day.year, day.month, day.day) < T0 or day.weekday() > 4: continue
            prev = days[max(0, di - 20):di]
            r1 = []; r4 = []
            for pd_ in prev:
                for h in sorted(dayhours.get(pd_, [])):
                    r1.append(r[h]); hs = [h - dt.timedelta(hours=k) for k in range(4)]
                    if all(x in r for x in hs): r4.append(sum(r[x] for x in hs))
            if len(r1) < 300 or len(r4) < 300: continue
            m1 = sum(r1) / len(r1); v1_ = sum((x - m1) ** 2 for x in r1) / (len(r1) - 1)
            m4 = sum(r4) / len(r4); v4 = sum((x - m4) ** 2 for x in r4) / (len(r4) - 1)
            vr = v4 / (4 * v1_)
            pl = []; trades = []
            for h in sorted(dayhours.get(day, [])):
                hs = [h - dt.timedelta(hours=k) for k in range(1, 5)]
                if not all(x in r for x in hs): continue
                R4 = sum(r[x] for x in hs)
                if R4 == 0: continue
                sgn = 1 if R4 > 0 else -1; pl.append(sgn * r[h])
                trades.append((h, sgn, r[h]))
            if not pl: continue
            byday[(s, day)] = (vr, sum(pl) / len(pl), len(pl), trades)
    # group analysis
    for grp, cond in (('VR>1', lambda v: v > 1), ('VR<1', lambda v: v < 1)):
        ev = []
        for (s, day), (vr, P, nh, tr_) in byday.items():
            if cond(vr): ev.append({'year': day.year, 'week': wk(day), 'x': P, 'w': nh, 'vr': vr})
        yrs = {y: [e for e in ev if e['year'] == y] for y in (2023, 2024)}
        RES.append({'hypothesis': 'H3', 'test': 'mean P (pips/trade of 4h-momentum rule next day) by regime', 'subset': grp, 'n_total': sum(e['w'] for e in ev), 'n_2023': sum(e['w'] for e in yrs[2023]), 'n_2024': sum(e['w'] for e in yrs[2024]),
                    'mean_gross_pips': round(wmean(ev, 'x'), 3), 'gross_2023': round(wmean(yrs[2023], 'x'), 3), 'gross_2024': round(wmean(yrs[2024], 'x'), 3), 'meets_implement_rule': 'n/a (component)', 'note': f'pair-days={len(ev)}'})
    # difference with block bootstrap (weekly blocks, weights = hourly trades)
    blocks = {}
    for (s, day), (vr, P, nh, tr_) in byday.items():
        b = blocks.setdefault(wk(day), [0.0, 0.0, 0.0, 0.0])
        if vr > 1: b[0] += P * nh; b[1] += nh
        elif vr < 1: b[2] += P * nh; b[3] += nh
    arr = list(blocks.values()); rnd = random.Random(SEED); ds = []
    for _ in range(B):
        sa = ca = sb = cb = 0.0
        for _j in range(len(arr)):
            x = arr[rnd.randrange(len(arr))]; sa += x[0]; ca += x[1]; sb += x[2]; cb += x[3]
        if ca and cb: ds.append(sa / ca - sb / cb)
    ds.sort(); tot = [sum(b[i] for b in arr) for i in range(4)]
    def ydiff(y):
        t = [0.0] * 4
        for (s, day), (vr, P, nh, _) in byday.items():
            if day.year != y: continue
            if vr > 1: t[0] += P * nh; t[1] += nh
            elif vr < 1: t[2] += P * nh; t[3] += nh
        return t[0] / t[1] - t[2] / t[3]
    RES.append({'hypothesis': 'H3', 'test': 'PREDICTIVE: mean P(VR>1) - mean P(VR<1) (pips/trade, gross)', 'subset': 'pooled 4 pairs', 'n_total': sum(b[1] + b[3] for b in arr),
                'mean_gross_pips': round(tot[0] / tot[1] - tot[2] / tot[3], 3), 'gross_2023': round(ydiff(2023), 3), 'gross_2024': round(ydiff(2024), 3),
                'post_ci90_low': round(ds[int(.05 * len(ds))], 3), 'post_ci90_high': round(ds[int(.95 * len(ds))], 3), 'post_ci99_low': round(ds[int(.005 * len(ds))], 3), 'post_ci99_high': round(ds[int(.995 * len(ds))], 3),
                'meets_implement_rule': 'see regime-matched post-cost row', 'note': 'registered predicted sign: positive; CI columns here are for the DIFFERENCE (gross)'})
    # regime-matched rule post cost, per hourly trade
    ev = []
    for (s, day), (vr, P, nh, tr_) in byday.items():
        if vr == 1: continue
        for (h, sgn, rr) in tr_:
            dirn = sgn if vr > 1 else -sgn; side = 'BUY' if dirn > 0 else 'SELL'
            t_f = h.replace(minute=0); t_x = h.replace(minute=45)
            ev.append({'year': day.year, 'week': wk(day), 'gross': dirn * rr, 'cb': cost(s, side, t_f, t_x, 'base'), 'cs': cost(s, side, t_f, t_x, 's15')})
    summarize('H3', 'regime-matched hourly rule (momentum if VR>1, fade if VR<1), post-cost', 'pooled 4 pairs', ev, 'REGISTERED strategy-level test', True)

# ------------------------------------------------------------------ H4 volume spike exhaustion
def h4():
    ev_s = []; ev_c = []; ev_s_ov = []
    for s in SYMS:
        d_ = ctx[s]; v = d_['v']; win = sorted(v[:2000]); busy_s = -1; busy_c = -1
        for i in range(2000, d_['n'] - 5):
            # window = bars i-2000..i-1  (strictly prior)
            if i > 2000:
                old = v[i - 2001]; win.pop(bisect.bisect_left(win, old)); bisect.insort(win, v[i - 1])
            if d_['dt'][i] < T0: continue
            ap = d_['atr96'][i - 1]
            if ap is None or d_['rng'][i] < 1.5 * ap or d_['c'][i] == d_['o'][i]: continue
            q99 = win[int(0.99 * 2000)]; med = win[1000]
            f = i + 1; x = f + 3
            if d_['dt'][f] - d_['dt'][i] != engine.MIN15 or d_['dt'][x] - d_['dt'][f] != dt.timedelta(minutes=45): continue
            dirn = 1 if d_['c'][i] > d_['o'][i] else -1; fade = -dirn; side = 'BUY' if fade > 0 else 'SELL'
            g = fade * (d_['c'][x] - d_['o'][f]) / PIP
            e = {'year': d_['dt'][i].year, 'week': wk(d_['date'][i]), 'gross': g, 'cb': cost(s, side, d_['dt'][f], d_['dt'][x], 'base'), 'cs': cost(s, side, d_['dt'][f], d_['dt'][x], 's15')}
            if v[i] >= q99:
                ev_s_ov.append(dict(e))
                if i > busy_s: ev_s.append(e); busy_s = i + 4
            elif v[i] <= med:
                if i > busy_c: ev_c.append(e); busy_c = i + 4
    summarize('H4', 'volume-spike (>=p99 of prior 2000 bars) & range>=1.5 ATR: fade, 4-bar hold', 'pooled 4 pairs, non-overlapping (PRIMARY)', ev_s, 'REGISTERED primary test')
    summarize('H4', 'same, overlapping events (robustness)', 'pooled 4 pairs', ev_s_ov, 'robustness', False)
    summarize('H4', 'CONTROL: low-volume (<=median) & range>=1.5 ATR: fade, 4-bar hold', 'pooled 4 pairs, non-overlapping', ev_c, 'control group; not a strategy', False)
    # difference spike minus control (gross), block bootstrap
    ds = {'a': ev_s, 'b': ev_c}
    blocks = {}
    for k, lst in ds.items():
        for e in lst:
            b = blocks.setdefault(e['week'], [0.0, 0, 0.0, 0]);
            if k == 'a': b[0] += e['gross']; b[1] += 1
            else: b[2] += e['gross']; b[3] += 1
    arr = list(blocks.values()); rnd = random.Random(SEED); dd = []
    for _ in range(B):
        sa = ca = sb = cb = 0.0
        for _j in range(len(arr)):
            x = arr[rnd.randrange(len(arr))]; sa += x[0]; ca += x[1]; sb += x[2]; cb += x[3]
        if ca and cb: dd.append(sa / ca - sb / cb)
    dd.sort(); ma = sum(e['gross'] for e in ev_s) / len(ev_s); mb = sum(e['gross'] for e in ev_c) / len(ev_c)
    RES.append({'hypothesis': 'H4', 'test': 'incremental information of volume: mean gross spike minus control (pips)', 'subset': 'pooled', 'n_total': len(ev_s) + len(ev_c), 'mean_gross_pips': round(ma - mb, 3),
                'gross_2023': round(sum(e['gross'] for e in ev_s if e['year'] == 2023) / max(1, sum(1 for e in ev_s if e['year'] == 2023)) - sum(e['gross'] for e in ev_c if e['year'] == 2023) / max(1, sum(1 for e in ev_c if e['year'] == 2023)), 3),
                'gross_2024': round(sum(e['gross'] for e in ev_s if e['year'] == 2024) / max(1, sum(1 for e in ev_s if e['year'] == 2024)) - sum(e['gross'] for e in ev_c if e['year'] == 2024) / max(1, sum(1 for e in ev_c if e['year'] == 2024)), 3),
                'post_ci90_low': round(dd[int(.05 * len(dd))], 3), 'post_ci90_high': round(dd[int(.95 * len(dd))], 3), 'post_ci99_low': round(dd[int(.005 * len(dd))], 3), 'post_ci99_high': round(dd[int(.995 * len(dd))], 3),
                'meets_implement_rule': 'component', 'note': f'spike mean {ma:.3f} (n={len(ev_s)}), control {mb:.3f} (n={len(ev_c)}); CI columns for the gross difference'})

# ------------------------------------------------------------------ H5 failed break of prior-day extreme
def h5():
    fail = []; acc = []; fail_ov = []
    for s in SYMS:
        d_ = ctx[s]; busy = -1; seen = set()
        for i in range(d_['start'], d_['n'] - 9):
            k = d_['dayidx'][i]
            if k < 2: continue
            pdh = d_['dhigh'][k - 1]; pdl = d_['dlow'][k - 1]; one = PIP
            f = i + 1; x = f + 7
            if d_['dt'][f] - d_['dt'][i] != engine.MIN15 or d_['dt'][x] - d_['dt'][f] != dt.timedelta(minutes=105): continue
            for side_break, fade in (('up', -1), ('dn', 1)):
                if side_break == 'up':
                    failed = d_['h'][i] >= pdh + one and d_['c'][i] < pdh; accepted = d_['c'][i] >= pdh + one
                else:
                    failed = d_['l'][i] <= pdl - one and d_['c'][i] > pdl; accepted = d_['c'][i] <= pdl - one
                side = 'BUY' if fade > 0 else 'SELL'
                g = fade * (d_['c'][x] - d_['o'][f]) / PIP
                e = {'year': d_['dt'][i].year, 'week': wk(d_['date'][i]), 'gross': g, 'cb': cost(s, side, d_['dt'][f], d_['dt'][x], 'base'), 'cs': cost(s, side, d_['dt'][f], d_['dt'][x], 's15')}
                if failed and (k, side_break, 'f') not in seen:
                    seen.add((k, side_break, 'f')); fail_ov.append(dict(e))
                    if i > busy: fail.append(e); busy = i + 8
                if accepted and (k, side_break, 'a') not in seen:
                    seen.add((k, side_break, 'a')); acc.append(e)
    summarize('H5', 'failed break of prior-day extreme: fade, 8-bar hold', 'pooled 4 pairs, non-overlapping (PRIMARY)', fail, 'REGISTERED primary test')
    summarize('H5', 'same, all first-per-day events incl. overlapping (robustness)', 'pooled 4 pairs', fail_ov, 'robustness', False)
    summarize('H5', 'CONTROL: accepted break (close beyond extreme): FADE would-be sign, 8-bar hold', 'pooled 4 pairs', acc, 'control; positive mean here would mean accepted breaks also revert', False)

if __name__ == '__main__':
    for fn in (h1, h2, h3, h4, h5):
        fn(); print('done', fn.__name__, flush=True)
    keys = ['hypothesis', 'test', 'subset', 'n_total', 'n_2023', 'n_2024', 'mean_gross_pips', 'gross_2023', 'gross_2024', 'gross_ci99_low', 'gross_ci99_high', 'mean_cost_base_pips', 'mean_post_cost_pips', 'post_2023', 'post_2024',
            'mean_post_cost_stress_pips', 'post_ci90_low', 'post_ci90_high', 'post_ci99_low', 'post_ci99_high', 'p_boot_post_le_0', 'breakeven_gross_needed_pips', 'trades_per_year_est', 'meets_implement_rule', 'note']
    with open(os.path.join(OUT, 'NEXT_BATCH_RESULTS.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore'); w.writeheader(); w.writerows(RES)
    for r in RES: print(r['hypothesis'], '|', r['test'][:60], '|', r['subset'][:30], '| n', r.get('n_total'), '| gross', r.get('mean_gross_pips'), 'cost', r.get('mean_cost_base_pips'), 'post', r.get('mean_post_cost_pips'), '| y23', r.get('post_2023', r.get('gross_2023')), 'y24', r.get('post_2024', r.get('gross_2024')), '| ci99', r.get('post_ci99_low'), r.get('post_ci99_high'), '|', r.get('meets_implement_rule'))
