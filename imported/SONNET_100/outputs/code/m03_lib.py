"""M03 round-number event study library. Event FINDING (causal, uses bar i only + prior close) is separate from OUTCOME computation, so counts can be inspected without returns.
Levels: price = (offset + 50*k) pips * 0.0001. offset 0 = round numbers (endings 00 and 50); control grids use offsets 14/26/39 (last pip digits 4/6/9 = least 'round').
Classes for a bar i (completed) that reaches a level L (tol pips) approached from the side given by the PRIOR bar close:
  TOUCH         reached within +-tol but did not trade through (extreme within [L-tol, L+tol])      -> direction FADE (bounce), pre-assigned
  BREAK         traded through and closed beyond L by > tol (low/high on far side stays <= L+tol... i.e. not a gap-over)            -> direction CONTINUATION
  FAILED_BREAK  traded through by > tol but closed back on the approach side by > tol                  -> direction FADE of the break (toward approach side)
  GAP_THROUGH   whole bar beyond the level (open gap) -> excluded from the three classes (counted)
  AMBIGUOUS     traded through and closed within +-tol of L -> excluded (counted)
"""
import datetime as dt
from common import PIP
import engine
from engine import SCEN, spread_pips

MIN15 = dt.timedelta(minutes=15)

def cost_side(sym, side, t_f, t_x, scen):
    sm, slip, comm = SCEN[scen]
    sp = spread_pips(sym, t_f if side == 'BUY' else t_x, sm)
    return sp + 2 * slip + comm / 0.10

import math
def levels_in(lo, hi, offset, spacing=50):
    """grid levels within [lo, hi]; ALL quantities in integer price POINTS (1 pip = 10 points = 1e-4 for these 5-digit pairs). Exact integer arithmetic (phase-5 fix: the first run used float pips and mis-handled the exact +-1 pip boundary)."""
    k0 = math.ceil((lo - offset) / spacing); k1 = math.floor((hi - offset) / spacing)
    return [offset + spacing * k for k in range(k0, k1 + 1)]

def points(d):
    if '_pts' not in d: d['_pts'] = ([round(x * 1e5) for x in d['h']], [round(x * 1e5) for x in d['l']], [round(x * 1e5) for x in d['c']])
    return d['_pts']

def classify(d, i, L, tol):
    """returns (class, side_of_approach) or (None, reason). pips"""
    H, Lw, C = points(d); pc = C[i - 1]; hi = H[i]; lo = Lw[i]; cl = C[i]   # integer points; L and tol are in points
    if pc < L - tol:   # approached from below: resistance
        if hi < L - tol: return None, 'not_reached'
        if lo > L + tol: return 'GAP_THROUGH', 'up'
        if hi <= L + tol: return 'TOUCH', 'up'
        if cl > L + tol: return 'BREAK', 'up'
        if cl < L - tol: return 'FAILED_BREAK', 'up'
        return 'AMBIGUOUS', 'up'
    if pc > L + tol:   # approached from above: support
        if lo > L + tol: return None, 'not_reached'
        if hi < L - tol: return 'GAP_THROUGH', 'down'
        if lo >= L - tol: return 'TOUCH', 'down'
        if cl < L - tol: return 'BREAK', 'down'
        if cl > L + tol: return 'FAILED_BREAK', 'down'
        return 'AMBIGUOUS', 'down'
    return None, 'prior_close_at_level'

def direction(cls, approach):
    """+1 = buy, -1 = sell. TOUCH: fade; BREAK: continuation; FAILED_BREAK: toward approach side (fade of the break)"""
    up = approach == 'up'
    if cls == 'TOUCH': return -1 if up else 1
    if cls == 'BREAK': return 1 if up else -1
    if cls == 'FAILED_BREAK': return -1 if up else 1
    if cls == 'GAP_THROUGH': return 1 if up else -1   # exploratory only: continuation of the gap
    return 0

def find_events(ctx, sym, offset, tol=1.0, hours=(16, 23), spacing=50, hold=8, nonoverlap=True, start=None, include_gap_windows=False, only_class=None):
    """Chronological, one stream per (pair, grid). Returns list of events (no outcomes). hours=(h0,h1): bar OPEN hour in [h0,h1) ; None = all hours."""
    d = ctx[sym]; n = d['n']; ev = []; last_exit = -1; skipped = {'overlap': 0, 'window_gap': 0, 'ambiguous_prior': 0}
    tolp = tol * 10; offp = offset * 10; spp = spacing * 10; Hp, Lp, _ = points(d)
    for i in range(max(d['start'], 1), n - hold - 1):
        t = d['dt'][i]
        if hours is not None and not (hours[0] <= t.hour < hours[1]): continue
        if d['dt'][i] - d['dt'][i - 1] != MIN15: continue
        for L in levels_in(Lp[i] - tolp, Hp[i] + tolp, offp, spp):
            cls, ap = classify(d, i, L, tolp)
            if only_class is not None and cls != only_class: continue
            if cls is None:
                if ap == 'prior_close_at_level': skipped['ambiguous_prior'] += 1
                continue
            f = i + 1; x = f + hold - 1
            if x >= n: continue
            if not include_gap_windows and d['dt'][x] - d['dt'][f] != MIN15 * (hold - 1):
                skipped['window_gap'] += 1; continue
            if nonoverlap and f <= last_exit and (only_class is not None or cls in ('TOUCH', 'BREAK', 'FAILED_BREAK')):
                skipped['overlap'] += 1; continue
            e = {'sym': sym, 'i': i, 'f': f, 'x': x, 'class': cls, 'approach': ap, 'level_pips': L / 10.0, 'offset': offset, 'dir': direction(cls, ap), 'year': t.year, 'time': d['t'][i], 'hour': t.hour, 'date': d['date'][i]}
            if only_class is not None or cls in ('TOUCH', 'BREAK', 'FAILED_BREAK'): last_exit = x if nonoverlap else last_exit
            ev.append(e)
    return ev, skipped

def add_outcomes(ctx, ev, hold=8):
    """gross pips in the pre-assigned direction; base/stress costs by engine mechanics (BUY pays ask at entry, SELL at exit)"""
    for e in ev:
        d = ctx[e['sym']]
        if e['dir'] == 0: e['gross'] = None; continue
        side = 'BUY' if e['dir'] > 0 else 'SELL'
        e['gross'] = e['dir'] * (d['c'][e['x']] - d['o'][e['f']]) / PIP
        e['side'] = side; e['cb'] = cost_side(e['sym'], side, d['dt'][e['f']], d['dt'][e['x']], 'base'); e['cs'] = cost_side(e['sym'], side, d['dt'][e['f']], d['dt'][e['x']], 's15')
        e['net'] = e['gross'] - e['cb']; e['net_s'] = e['gross'] - e['cs']
        e['week'] = d['date'][e['i']].toordinal() // 7
    return ev
