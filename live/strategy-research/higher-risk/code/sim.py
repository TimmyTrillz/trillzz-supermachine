"""Trade simulation on M15 bid bars + cost model. All money per 0.01 lot ("unit"); sized later.
Conventions (pre-registered): long fills at ask(open)+slip, stops on bid low, targets on bid high; short mirrored on ask.
Stop and target touched in the same bar -> stop first. Gap through stop -> fill at open. Spread used in the path =
max(actual, table) (x1.5 stress) for FX; metals use spread 0 in the path and pay spread inside the round-trip $ cost
(inherited from code/engine.py)."""
import numpy as np, pandas as pd
from numba import njit
from data import *

IDX_MED = {}
class CostModel:
    def __init__(self, sym, stress=False, gbpusd=None, conv=None, med_spr=None):
        self.sym, self.stress = sym, stress
        self.gbpusd = gbpusd; self.conv = conv; self.med = med_spr  # array aligned to the symbol's bars, for EURGBP $ conversion
    def path_spread(self, m):
        s = self.sym
        if s in METALS: return np.zeros(len(m))
        if s in INDICES: return np.full(len(m), IDX_SPREAD[s]*(1.5 if self.stress else 1.0))
        if s in IDX4: return np.full(len(m), self.med*(1.5 if self.stress else 1.0))
        if s in US13: return m.o.values*STK['spr']*(2.0 if self.stress else 1.0)
        tab = TABLE_PIPS[s]*pip(s)
        a = np.where(np.isfinite(m.spr.values), m.spr.values, 0.0)
        return np.maximum(a, tab)*(1.5 if self.stress else 1.0)
    def slip(self, stop):
        s = self.sym
        if s == 'XAUUSD': return 0.10 if stop else 0.0
        if s == 'XAGUSD': return 0.005*(2 if self.stress else 1)
        if s in IDX4:
            return (0.3 + (self.med if stop else 0.0))*(2 if self.stress else 1)
        if s in US13:
            return 0.0      # stock slippage is proportional; charged in fixed_usd
        if s in INDICES:
            sp = IDX_SPREAD[s]
            return (0.25*sp + (sp if stop else 0.0))*(2 if self.stress else 1)
        base = 0.5 if self.stress else 0.3
        return (base + ((2.0 if self.stress else 1.0) if stop else 0.0))*pip(s)
    def usd_per_px(self, price, idx=None):
        s = self.sym
        if s == 'XAUUSD': return np.ones_like(price)
        if s == 'XAGUSD': return np.full_like(price, 50.0)
        if s == 'EURGBP': return 1000.0*self.gbpusd[idx]
        if s == 'DE40': return 0.1*self.gbpusd[idx]          # here gbpusd holds EURUSD
        if s in US13: return np.ones_like(price)
        if s in IDX4: return 0.1*self.conv[idx]
        if s in XFX10: return 1000.0*self.conv[idx]
        if s in INDICES: return np.full_like(price, 0.1)
        if s.endswith('USD'): return np.full_like(price, 1000.0)
        return 1000.0/price
    def fixed_usd(self, price, spr_entry):
        """Round-trip $ per unit not in fill prices."""
        s = self.sym
        if s == 'XAUUSD':
            if self.stress: return np.full_like(price, 0.69)
            sp = np.where(np.isfinite(spr_entry), spr_entry, 0.0)
            return np.maximum(sp + 0.000036*price, 0.35)
        if s == 'XAGUSD':
            sp = np.where(np.isfinite(spr_entry), spr_entry, 0.0)
            return 50.0*np.maximum(sp, 0.03)*(2 if self.stress else 1)
        if s in INDICES or s in IDX4: return np.zeros_like(price)
        if s in US13: return price*(2*0.00004 + 2*0.0003*(2 if self.stress else 1))
        return np.full_like(price, 0.14)
    def swap_usd(self, side, price, nights, upu):
        s = self.sym
        if s in INDICES or s in IDX4:
            return -price*0.05/360*nights*upu*(1.5 if self.stress else 1.0)
        if s in US13:
            rate = np.where(side > 0, 0.08, 0.03)
            return -price*rate/360*nights*(1.5 if self.stress else 1.0)
        if s in METALS:
            rate = np.where(side > 0, 0.065, 0.020)
            oz = 1.0 if s == 'XAUUSD' else 50.0
            return -price*rate/360*nights*oz*(1.5 if self.stress else 1.0)
        lo, sh = SWAP_PTS.get(s, (-5.0, -5.0))
        pts = np.where(side > 0, lo, sh).astype(float)
        if self.stress: pts = np.where(pts < 0, pts*1.5, pts)
        return pts/10.0*pip(s)*upu*nights

@njit(cache=True)
def run_trades(o, h, l, spr, ei, eprice_given, side, stop_d, tgt_d, xi, slip_n, slip_s):
    """ei: entry bar index; eprice_given: NaN -> market at bar open, else stop-order trigger level (bid-equivalent
    level for long is computed by caller as an ASK level); xi: time-exit bar index (exit at its open).
    Returns entry px, exit px, exit idx, how (0 time,1 stop,2 target,3 data end), mae (price, >=0), same_bar flag."""
    n = len(ei); N = len(o)
    ep = np.empty(n); xp = np.empty(n); xx = np.empty(n, np.int64); how = np.empty(n, np.int64)
    mae = np.empty(n); same = np.zeros(n, np.bool_)
    for k in range(n):
        i = ei[k]; sd = side[k]
        if np.isnan(eprice_given[k]):
            e = o[i] + (spr[i] + slip_n if sd > 0 else -slip_n)
        else:
            e = eprice_given[k] + sd*slip_n
        stop = e - sd*stop_d[k]
        tgt = e + sd*tgt_d[k] if tgt_d[k] > 0 else np.nan
        worst = 0.0; done = False
        j = i
        while j < N:
            if j >= xi[k] and j > i:
                xp[k] = o[j] - slip_n if sd > 0 else o[j] + spr[j] + slip_n
                worst = max(worst, sd*(e - xp[k])); xx[k] = j; how[k] = 0; done = True; break
            if sd > 0:
                lo = l[j]; hi = h[j]; op = o[j] if j > i else e
                if j > i and o[j] <= stop:
                    xp[k] = o[j] - slip_s; xx[k] = j; how[k] = 1; done = True
                elif lo <= stop:
                    xp[k] = stop - slip_s; xx[k] = j; how[k] = 1; done = True
                elif not np.isnan(tgt) and hi >= tgt:
                    xp[k] = tgt; xx[k] = j; how[k] = 2; done = True
                worst = max(worst, e - lo)
            else:
                lo = l[j] + spr[j]; hi = h[j] + spr[j]
                if j > i and o[j] + spr[j] >= stop:
                    xp[k] = o[j] + spr[j] + slip_s; xx[k] = j; how[k] = 1; done = True
                elif hi >= stop:
                    xp[k] = stop + slip_s; xx[k] = j; how[k] = 1; done = True
                elif not np.isnan(tgt) and lo <= tgt:
                    xp[k] = tgt; xx[k] = j; how[k] = 2; done = True
                worst = max(worst, hi - e)
            if done:
                if how[k] == 1: worst = max(worst, sd*(e - xp[k]))
                else: worst = min(worst, stop_d[k] + slip_s)
                break
            j += 1
        if not done:
            xp[k] = o[N-1] if sd > 0 else o[N-1] + spr[N-1]; xx[k] = N-1; how[k] = 3
        ep[k] = e; mae[k] = worst; same[k] = xx[k] == i
    return ep, xp, xx, how, mae, same

def nights_21utc(t0, t1, triple=2):
    """21:00 UTC rollovers crossed in (t0, t1], Wednesday counted 3x, weekend days 0."""
    t0 = pd.DatetimeIndex(t0); t1 = pd.DatetimeIndex(t1)
    out = np.zeros(len(t0))
    d0 = (t0 - pd.Timedelta(hours=21)).floor('D')   # last rollover at or before t0 is d0+21h
    d1 = (t1 - pd.Timedelta(hours=21)).floor('D')
    nd = ((d1 - d0)/pd.Timedelta(days=1)).astype(int)
    for k in np.nonzero(nd > 0)[0]:
        days = pd.date_range(d0[k]+pd.Timedelta(days=1), d1[k], freq='D')
        wd = days.weekday
        out[k] = np.sum(np.where(wd == triple, 3, np.where(wd < 5, 1, 0)))
    return out

def simulate(sym, m, cm, ei, side, stop_d, tgt_d, xi, eprice=None):
    """Vector simulate; returns DataFrame of per-unit results."""
    sp = cm.path_spread(m)
    n = len(ei)
    if n == 0: return pd.DataFrame()
    ei = np.asarray(ei, np.int64); xi = np.asarray(xi, np.int64); side = np.asarray(side, np.int64)
    stop_d = np.asarray(stop_d, float); tgt_d = np.asarray(tgt_d, float)
    eg = np.full(n, np.nan) if eprice is None else np.asarray(eprice, float)
    ep, xp, xx, how, mae, same = run_trades(m.o.values, m.h.values, m.l.values, sp, ei, eg, side, stop_d, tgt_d, xi,
                                            cm.slip(False), cm.slip(True))
    t = m.index.values
    upu = cm.usd_per_px(ep, ei)
    fixed = cm.fixed_usd(ep, m.spr.values[ei])
    nts = nights_21utc(t[ei], t[xx], triple=4 if (sym in INDICES or sym in IDX4 or sym in US13) else 2)
    sw = cm.swap_usd(side, ep, nts, upu)
    pnl = side*(xp - ep)*upu - fixed + sw
    # risk at stop per unit: stop distance (from the actual fill, spread already inside) + stop slip + RT fixed
    risk = (stop_d + cm.slip(True))*upu + fixed
    return pd.DataFrame({'entry_t':t[ei],'exit_t':t[xx],'side':side,'entry':ep,'exit':xp,'how':how,'stop_d':stop_d,
                         'pnl_u':pnl,'risk_u':risk,'mae_u':mae*upu + fixed,'fixed_u':fixed,'swap_u':sw,'same_bar':same,
                         'ei':ei,'xx':xx})

def size(df, B):
    units = np.floor(B/df.risk_u.values + 1e-9)
    return units
