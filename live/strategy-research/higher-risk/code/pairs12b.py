"""Batch 5: pairs / relative value (PREREG_HR_BATCH5_PAIRS_20261212.md)."""
import numpy as np, pandas as pd, itertools, pickle, sys, time
from numba import njit
from data import *
from families import prep
from sim import nights_21utc
import run_search
from run_search import evaluate

PAIRS0 = [('AUDUSD','NZDUSD',False), ('EURUSD','GBPUSD',False), ('EURUSD','USDCHF',True), ('AUDUSD','USDCAD',True),
         ('XAUUSD','XAGUSD',False), ('US500','US30',False), ('US500','DE40',False)]

PAIRS = [(a,b,False) for a,b in [('AMD','NVDA'),('AMD','INTC'),('NVDA','INTC'),('MSFT','AAPL'),('GOOG','MSFT'),('AMZN','GOOG'),('AAPL','GOOG'),('KO','NKE')]]
import data; data.STK['spr']=0.0005
HPD = 7
def notional(sym, px, eur):
    if sym in US13: return px
    if sym == 'XAUUSD': return px
    if sym == 'XAGUSD': return 50*px
    if sym in ('US500', 'US30'): return 0.1*px
    if sym == 'DE40': return 0.1*px*eur
    if sym.startswith('USD'): return 1000.0
    return 1000.0*px

@njit(cache=True)
def state_machine(z, allowed, z0, zexit, maxbars, zstop):
    n = len(z); ent = []; ext = []; why = []
    pos = 0; ei = -1
    for i in range(n):
        if not allowed[i] or np.isnan(z[i]): continue
        if pos == 0:
            if abs(z[i]) >= z0 and abs(z[i]) < zstop:
                pos = -1 if z[i] > 0 else 1; ei = i
        else:
            r = -1
            if abs(z[i]) >= zstop and np.sign(z[i]) == -pos: r = 1
            elif (pos == -1 and z[i] <= zexit) or (pos == 1 and z[i] >= -zexit): r = 0
            elif i - ei >= maxbars: r = 2
            if r >= 0:
                ent.append(ei*pos); ext.append(i); why.append(r); pos = 0
    return ent, ext, why

def build(a, b, inv, stress):
    ma, ca, _, atra = prep(a, stress); mb, cb, _, atrb = prep(b, stress)
    eur = load_m15('EURUSD').o
    ha = ma.index[ma.index.minute == 0]; hb = mb.index[mb.index.minute == 0]
    H = ha.intersection(hb)
    ia = ma.index.get_indexer(H); ib = mb.index.get_indexer(H)
    # next bar (entry/exit fill) must be exactly +15 min on both
    ok = (ia + 1 < len(ma)) & (ib + 1 < len(mb))
    H, ia, ib = H[ok], ia[ok], ib[ok]
    ok = (ma.index[ia+1] - H == pd.Timedelta(minutes=15)) & (mb.index[ib+1] - H == pd.Timedelta(minutes=15))
    H, ia, ib = H[ok], ia[ok], ib[ok]
    la = np.log(ma.o.values[ia]); lb = np.log(mb.o.values[ib]); lx = -lb if inv else lb
    wo = np.zeros(len(H), bool)
    # week-open guard per leg A
    wopen = pd.Series(np.where(np.r_[True, np.diff(ma.index.values) > np.timedelta64(24, 'h')], ma.index.values, np.datetime64('NaT')), index=ma.index).ffill().values[ia]
    allowed = (H.weekday < 5) & (H.hour >= 15) & (H.hour <= 19) & ((H.values - wopen) >= np.timedelta64(4, 'h'))
    eurx = eur.reindex(H, method='ffill').bfill().values
    return dict(ma=ma, mb=mb, ca=ca, cb=cb, H=H, ia=ia, ib=ib, la=la, lx=lx, allowed=allowed, eur=eurx)

def leg_pnl(m, cm, i_in, i_out, side, units):
    sp = cm.path_spread(m); sn = cm.slip(False)
    o = m.o.values
    e = np.where(side > 0, o[i_in] + sp[i_in] + sn, o[i_in] - sn)
    x = np.where(side > 0, o[i_out] - sn, o[i_out] + sp[i_out] + sn)
    upu = cm.usd_per_px(e, i_in)
    fixed = cm.fixed_usd(e, m.spr.values[i_in])
    nts = nights_21utc(m.index.values[i_in], m.index.values[i_out], triple=4 if (cm.sym in INDICES or cm.sym in US13) else 2)
    sw = cm.swap_usd(side, e, nts, upu)
    pnl = (side*(x - e)*upu - fixed + sw)*units
    cost = (fixed + (sp[i_in] + 2*sn)*upu)*units
    return pnl, cost

def variants(stress=False):
    for a, b, inv in PAIRS:
        P = build(a, b, inv, stress)
        idx = a in INDICES
        H = P['H']; la, lx = pd.Series(P['la']), pd.Series(P['lx'])
        for L in (5, 20):
            w = HPD*L
            cov = la.rolling(w).cov(lx); var = lx.rolling(w).var()
            beta = np.ones(len(la))
            s = P['la'] - beta*P['lx']
            ss = pd.Series(s); mu = ss.rolling(w).mean().values; sd = ss.rolling(w).std().values
            z = (s - mu)/sd
            for z0, ze, hold in itertools.product((2.0, 2.5, 3.0), (0.0, 0.5), (1, 5)):
                zs = z0 + 1.5
                ent, ext, why = state_machine(z, P['allowed'], z0, ze, HPD*hold, zs)
                ent = np.array(ent, np.int64); ext = np.array(ext, np.int64); why = np.array(why)
                vid = f'P|{a}-{b}|L{L}|z{z0}|x{ze}|h{hold}'
                if len(ent) == 0:
                    yield vid, 'P', f'{a}-{b}', dict(L=L, z0=z0, zx=ze, hold=hold), pd.DataFrame(); continue
                k = np.abs(ent); side = np.sign(ent).astype(int); side[side == 0] = 1   # ent=0 edge: index 0 never allowed
                ia_in = P['ia'][k] + 1; ib_in = P['ib'][k] + 1; ia_out = P['ia'][ext] + 1; ib_out = P['ib'][ext] + 1
                pa = P['ma'].o.values[ia_in]; pb = P['mb'].o.values[ib_in]
                na = notional(a, pa, P['eur'][k]); nb = notional(b, pb, P['eur'][k])
                r = na/nb*np.abs(beta[k])
                kb = np.where(r >= 1, np.round(r), 1).astype(int); ka = np.where(r >= 1, 1, np.round(1/np.maximum(r, 1e-9))).astype(int)
                sideB = -side*(-1 if inv else 1)
                pnlA1, costA1 = leg_pnl(P['ma'], P['ca'], ia_in, ia_out, side, ka)
                pnlB1, costB1 = leg_pnl(P['mb'], P['cb'], ib_in, ib_out, sideB, kb)
                dist = np.maximum(zs - np.abs(z[k]), 0.1)
                risk1 = dist*sd[k]*na*ka + costA1 + costB1
                pnl1 = pnlA1 + pnlB1
                # worst floating approx: loss at stop distance when stopped, else max(0, -pnl)
                mae1 = np.where(why == 1, np.maximum(-pnl1, 0), np.maximum(-pnl1, 0))
                df = pd.DataFrame({'entry_t': P['H'][k] + pd.Timedelta(minutes=15), 'exit_t': P['H'][ext] + pd.Timedelta(minutes=15),
                                   'side': side, 'pnl_u': pnl1, 'risk_u': risk1, 'mae_u': mae1, 'how': why,
                                   'same_bar': False, 'fixed_u': costA1 + costB1, 'swap_u': 0.0})
                yield vid, 'P', f'{a}-{b}', dict(L=L, z0=z0, zx=ze, hold=hold), df

if __name__ == '__main__':
    stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'
    only = set(open(sys.argv[2]).read().split()) if len(sys.argv) > 2 else None
    rows, trades = [], {}; t0 = time.time()
    for vid, fam, unit, p, df in variants(stress):
        if only is not None and vid not in only: continue
        run_search.DSTART['P'] = '2015-01-01'; run_search.VS = pd.Timestamp('2022-01-01')
        if len(df): df = df[df.entry_t >= pd.Timestamp(run_search.DSTART['P'])]
        r, keep = evaluate('P', df, B=37.5)
        rows.append(dict(vid=vid, fam='P', sym=unit, **{f'p_{k}': v for k, v in p.items()}, **r)); trades[vid] = keep
        if len(rows) % 24 == 0: print(len(rows), round(time.time()-t0), flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(f'out/ledger_SPb1_{tag}.csv', index=False)
    pickle.dump(trades, open(f'out/trades_SPb1_{tag}.pkl', 'wb'))
