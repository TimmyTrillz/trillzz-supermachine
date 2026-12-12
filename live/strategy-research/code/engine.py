"""Pre-registered backtest engine for PREREG_FX_GOLD_20261212.md (sha256 8c68f50b...).
Input per symbol: hourly UTC DataFrame indexed by bar open time with columns o,h,l,c (mid) and spr (actual spread in
price units, may be NaN). Fills = mid +/- half of max(actual, table) spread. Stops checked on bid (long) / ask (short).
"""
import numpy as np, pandas as pd

PIP = {'EURUSD':1e-4,'GBPUSD':1e-4,'AUDUSD':1e-4,'NZDUSD':1e-4,'USDCAD':1e-4,'USDCHF':1e-4,'USDJPY':1e-2}
TABLE_SPREAD_PIPS = {'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDJPY':1.0,'USDCAD':1.6,'USDCHF':1.6}
SWAP_PTS = {'AUDUSD':(6.3,-14.8),'EURUSD':(-0.7,-1.0),'GBPUSD':(-0.2,-2.2),'NZDUSD':(2.8,-6.7)}
RISK_USD = 25.0

def daily_from_hourly(h):
    """Daily bars ending 21:00 UTC: a bar with open time t belongs to day label floor((t+3h)/1d)."""
    lab = (h.index + pd.Timedelta(hours=3)).floor('D')
    d = h.groupby(lab).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),n=('c','size'))
    d = d[d.n >= 12]                       # drop thin (weekend/holiday stub) days
    return d

def atr(d, n=14):
    pc = d.c.shift(1)
    tr = pd.concat([d.h-d.l, (d.h-pc).abs(), (d.l-pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

def usd_per_unit(sym, price):
    """USD P&L per 1.0 price unit for 0.01 lot."""
    if sym == 'XAUUSD': return 1.0                  # 1 oz
    if sym.endswith('USD'): return 1000.0           # 1,000 units base
    return 1000.0 / price                           # USDxxx: P&L in quote ccy / price

class Costs:
    def __init__(self, sym, stress=False):
        self.sym, self.stress = sym, stress
    def half_spread(self, mid, actual):
        if self.sym == 'XAUUSD':
            return 0.0                                  # gold spread handled in round-trip $ below
        tab = TABLE_SPREAD_PIPS[self.sym]*PIP[self.sym]
        s = max(tab, actual if np.isfinite(actual) else 0.0)
        return s*(1.5 if self.stress else 1.0)/2
    def slip(self, stop_exit):
        if self.sym == 'XAUUSD':
            return 0.10 if stop_exit else 0.0
        p = PIP[self.sym]
        base = 0.5 if self.stress else 0.3
        extra = (2.0 if self.stress else 1.0) if stop_exit else 0.0
        return (base+extra)*p
    def fixed_usd(self, entry, actual_spread_entry):
        """Round-trip $ not in prices: FX commission; gold all-in."""
        if self.sym == 'XAUUSD':
            if self.stress: return 0.69
            sp = actual_spread_entry if np.isfinite(actual_spread_entry) else 0.0
            return max(sp + 0.000036*entry, 0.35)
        return 0.14
    def swap_usd(self, side, price, nights_weighted):
        if self.sym == 'XAUUSD':
            rate = 0.065 if side > 0 else 0.020
            return -price*rate/360*nights_weighted*(1.0)  # 1 oz
        lo, sh = SWAP_PTS.get(self.sym, (-5.0,-5.0))
        pts = lo if side > 0 else sh
        if self.stress and pts < 0: pts *= 1.5
        pips = pts/10.0
        return pips*PIP[self.sym]*usd_per_unit(self.sym, price)*nights_weighted

def nights(t0, t1):
    """Count 21:00 UTC crossings between t0 and t1 with Wednesday counted 3x (weekend handled by triple)."""
    n = 0
    t = (t0 - pd.Timedelta(hours=21)).floor('D') + pd.Timedelta(hours=21)
    if t <= t0: t += pd.Timedelta(days=1)
    while t <= t1:
        wd = t.weekday()
        if wd < 5: n += 3 if wd == 2 else 1
        t += pd.Timedelta(days=1)
    return n

def simulate(sym, h, entry_time, side, stop_dist, target_dist, exit_time, costs):
    """Simulate one trade on hourly bars. Returns dict or None if data missing."""
    bars = h.loc[entry_time:exit_time]
    if len(bars) == 0 or bars.index[0] != entry_time: return None
    b0 = bars.iloc[0]
    hs = costs.half_spread(b0.o, b0.spr)
    entry = b0.o + side*hs + side*costs.slip(False)
    stop = entry - side*stop_dist
    tgt = entry + side*target_dist if target_dist else None
    exit_px, ex_t, how = None, None, 'time'
    for t, b in bars.iterrows():
        if t >= exit_time:
            exit_px = b.o - side*costs.half_spread(b.o, b.spr) - side*costs.slip(False); ex_t = t; break
        hsb = costs.half_spread(b.o, b.spr)
        lo, hi = (b.l - hsb, b.h - hsb) if side > 0 else (b.l + hsb, b.h + hsb)   # bid for long, ask for short
        # gap through stop at the open
        if side > 0 and lo <= stop:
            px = min(stop, b.o - hsb); exit_px = px - costs.slip(True); ex_t = t; how='stop'; break
        if side < 0 and hi >= stop:
            px = max(stop, b.o + hsb); exit_px = px + costs.slip(True); ex_t = t; how='stop'; break
        if tgt is not None and ((side > 0 and hi >= tgt) or (side < 0 and lo <= tgt)):
            exit_px = tgt; ex_t = t; how='target'; break
    if exit_px is None:
        b = bars.iloc[-1]; exit_px = b.c - side*costs.half_spread(b.c, b.spr); ex_t = bars.index[-1] + pd.Timedelta(hours=1); how='eod_data'
    upu = usd_per_unit(sym, exit_px)
    gross_px = side*(exit_px - entry)
    fixed = costs.fixed_usd(entry, b0.spr)
    sw = costs.swap_usd(side, entry, nights(entry_time, ex_t))
    pnl = gross_px*upu - fixed + sw
    # mid-to-mid gross for the cost breakdown
    mid_exit = (exit_px + side*costs.half_spread(exit_px, np.nan)) if sym != 'XAUUSD' else exit_px
    return dict(sym=sym, entry_time=entry_time, exit_time=ex_t, side=side, entry=entry, exit=exit_px, how=how,
                stop_dist=stop_dist, pnl_usd=pnl, fixed_usd=fixed, swap_usd=sw, R=pnl/RISK_USD)

def risk_usd_at_stop(sym, entry, stop_dist, costs):
    upu = usd_per_unit(sym, entry)
    extra = costs.fixed_usd(entry, np.nan)
    if sym != 'XAUUSD': extra += (2*costs.half_spread(entry, np.nan) + costs.slip(True))*upu
    else: extra += costs.slip(True)
    return stop_dist*upu + extra
