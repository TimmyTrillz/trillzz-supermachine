import numpy as np, pandas as pd
from engine import daily_from_hourly, atr, simulate, risk_usd_at_stop, Costs, RISK_USD

def first_bar_at_or_after(h, t):
    i = h.index.searchsorted(t)
    return h.index[i] if i < len(h.index) else None

def day_close_time(label):          # label = day; close at 21:00 UTC of label-1day? (label = floor(t+3h))
    return label - pd.Timedelta(hours=3)   # 21:00 UTC previous calendar day + 24h -> label 00:00 - 3h = 21:00 prior day
# NB: a day labelled D spans [D-3h, D+21h); its close is at D+21h.
def close_ts(label): return label + pd.Timedelta(hours=21)

def nth_close_after(dlabels, label, n):
    i = dlabels.get_loc(label)
    return close_ts(dlabels[i+n]) if i+n < len(dlabels) else None

def run_h1(h, stress=False):
    sym='XAUUSD'; c=Costs(sym,stress); d=daily_from_hourly(h); a=atr(d)
    sma=d.c.rolling(200).mean(); r3=d.c.pct_change(3); sd3=r3.rolling(250).std().shift(1)
    sig=(d.c>sma)&(r3<=-1.5*sd3)
    trades=[]; busy_until=pd.Timestamp.min.tz_localize(None)
    for lab in d.index[sig.fillna(False).values]:
        sc=close_ts(lab)
        if sc < busy_until: continue
        et=first_bar_at_or_after(h, sc+pd.Timedelta(hours=2))   # >= 23:00 UTC
        if et is None: continue
        stop=a.loc[lab]; xt=nth_close_after(d.index, lab, 5)
        if xt is None or not np.isfinite(stop): continue
        rec=dict(sym=sym, signal=lab)
        if risk_usd_at_stop(sym, h.loc[et].o, stop, c) > RISK_USD:
            rec.update(status='size_infeasible', entry_time=et); trades.append(rec); continue
        t=simulate(sym,h,et,+1,stop,1.5*stop,xt,c)
        if t: t.update(status='filled', signal=lab); trades.append(t); busy_until=t['exit_time']
    return pd.DataFrame(trades)

def run_h2(hx, hj, ha, stress=False):
    sym='AUDUSD'; c=Costs(sym,stress)
    dx,dj,da=[daily_from_hourly(z) for z in (hx,hj,ha)]
    idx=dx.index.intersection(dj.index).intersection(da.index)
    rx=dx.c.pct_change(); rj=dj.c.pct_change(); ra=da.c.pct_change()
    sx=rx.rolling(60).std().shift(1); sj=rj.rolling(60).std().shift(1)
    a=atr(da)
    sig=(rx>=sx)&(rj<=-sj)&(ra<0)
    sig=sig.reindex(idx).fillna(False)
    trades=[]; busy_until=pd.Timestamp.min
    for lab in idx[sig.values]:
        # all three daily bars must exist for lab and the previous label must be the same calendar step
        sc=close_ts(lab)
        if sc < busy_until: continue
        et=first_bar_at_or_after(ha, sc+pd.Timedelta(hours=2))
        if et is None or lab not in a.index or not np.isfinite(a.loc[lab]): continue
        stop=1.25*a.loc[lab]; xt=nth_close_after(da.index, lab, 3)
        if xt is None: continue
        rec=dict(sym=sym, signal=lab)
        if risk_usd_at_stop(sym, ha.loc[et].o, stop, c) > RISK_USD:
            rec.update(status='size_infeasible', entry_time=et); trades.append(rec); continue
        t=simulate(sym,ha,et,-1,stop,1.5*a.loc[lab],xt,c)
        if t: t.update(status='filled', signal=lab); trades.append(t); busy_until=t['exit_time']
    return pd.DataFrame(trades)

def run_h3(h, stress=False):
    sym='XAUUSD'; c=Costs(sym,stress); d=daily_from_hourly(h)
    sd=d.c.pct_change().rolling(60).std()
    trades=[]
    days=pd.Index(h.index.normalize().unique())
    for day in days:
        if day.weekday()>=5: continue
        t07=day+pd.Timedelta(hours=7); t13=day+pd.Timedelta(hours=13); t19=day+pd.Timedelta(hours=19)
        if t07 not in h.index or t13 not in h.index or t19 not in h.index: continue
        # vol known at the previous 21:00 close: day label for prior close
        prev=d.index[d.index<=day]          # label 'day' closes at day+21h -> use labels strictly before
        prev=prev[prev<day]
        if len(prev)==0 or not np.isfinite(sd.loc[prev[-1]]): continue
        r1=h.loc[t13].o/h.loc[t07].o-1
        if abs(r1) < 0.5*sd.loc[prev[-1]]: continue
        side=1 if r1>0 else -1
        rec=dict(sym=sym, signal=day)
        if risk_usd_at_stop(sym, h.loc[t13].o, 12.0, c) > RISK_USD:
            rec.update(status='size_infeasible', entry_time=t13); trades.append(rec); continue
        t=simulate(sym,h,t13,side,12.0,None,t19,c)
        if t: t.update(status='filled', signal=day); trades.append(t)
    return pd.DataFrame(trades)
