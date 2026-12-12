"""Forward shadow runner for M15-based FX observations (AMENDMENT_6 appendix C: FWD-C12, FWD-C20, FWD-C22). NO ORDERS.
Input dir: SYMBOL_M15_FWD.csv (TRZ_FwdBarsExport.mq5) + CALENDAR_HIGH.csv. Bars before --start only build indicator state;
no trade with an entry before --start is produced. Costs: shared fx_costs base (spread at entry hour, commission, slippage, stop
extra on stop exits, signed swap). Usage: python forward_m15.py DIR [--start 2026-12-14] [--out DIR]"""
import numpy as np, pandas as pd, os, sys, argparse
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','costs')); import fx_costs as F
RISK=37.5; FX7=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']; C22L=['AUDUSD','NZDUSD','USDJPY','AUDJPY','CADJPY','EURJPY']
def last_sunday(y,m):
    d=pd.Timestamp(y,m,31); return d-pd.Timedelta(days=(d.weekday()+1)%7)
def to_utc(st):
    u3=st-pd.Timedelta(hours=3); summer=pd.Series(False,index=st.index)
    for y in range(st.dt.year.min(),st.dt.year.max()+1):
        a=last_sunday(y,3)+pd.Timedelta(hours=1); b=last_sunday(y,10)+pd.Timedelta(hours=1); summer|=(u3>=a)&(u3<b)
    return st-pd.to_timedelta(np.where(summer,3,2),unit='h')
def load(dirp,s):
    f=os.path.join(dirp,f'{s}_M15_FWD.csv')
    if not os.path.exists(f): return None
    d=pd.read_csv(f); st=pd.to_datetime(d.server_time,format='%Y.%m.%d %H:%M'); d.index=pd.DatetimeIndex(to_utc(st).values)
    return d[~d.index.duplicated()].sort_index()[['open','high','low','close']]
def daily(m):
    g=m.groupby(m.index.normalize()); d=pd.DataFrame({'o':g.open.first(),'h':g.high.max(),'l':g.low.min(),'c':g.close.last()})
    d=d[d.index.weekday<5]; pc=d.c.shift(1); tr=pd.concat([d.h-d.l,(d.h-pc).abs(),(d.l-pc).abs()],axis=1).max(axis=1)
    d['tr']=tr; d['atr_prior']=tr.shift(1).rolling(20).mean(); d['atr_incl']=tr.rolling(20).mean(); return d
def upu(s,px,ts=None):     # USD per price unit per 0.01 lot; crosses converted at the timestamp rate (fx_costs v3)
    q=s[3:]; return 1000.0 if q=='USD' else (1000.0/px if s.startswith('USD') else 1000.0*F.usd_per_quote(q,ts)[0])
BLOCKED=[]
def trade(s,m,t_in,t_out,side,stop_d,start):
    if t_in<start: return None
    bars=m[(m.index>=t_in)&(m.index<=t_out)]
    if len(bars)<2: return None if t_out<=m.index.max() else dict(sym=s,entry=t_in,exit=None,side=side,status='open',R=np.nan)
    if bars.index[0]!=t_in: return None                          # no bar at the exact entry time (holiday/thin session): no trade
    e=bars.open.iloc[0]; u=upu(s,e,t_in); p=F.pip(s)
    if (stop_d+F.round_trip_pips(s,t_in,t_in)*p)*u>RISK: BLOCKED.append(dict(sym=s,signal=t_in,reason='size: 0.01-lot stop risk > $37.50')); return None
    stop=e-side*stop_d; ex=None; how='time'; tx=bars.index[-1]
    for t,r in bars.iloc[:-1].iterrows():
        if (side>0 and r.low<=stop) or (side<0 and r.high>=stop): ex=stop; how='stop'; tx=t; break
    if ex is None:
        if t_out>m.index.max(): return dict(sym=s,entry=t_in,exit=None,side=side,status='open',R=np.nan)   # data ends before exit
        ex=bars.open.iloc[-1]                                  # exit bar missing (holiday): last bar at or before the exit time
    c=F.round_trip_pips(s,t_in,tx,stop_exit=(how=='stop'),side=side,price=e)*p
    return dict(sym=s,entry=t_in,exit=tx,side=side,status=how,R=(side*(ex-e)-c)/stop_d,entry_px=e,exit_px=ex,stop_d=stop_d,cost_px=c)
def nth_weekday(d,k):
    x=d
    for _ in range(k): 
        x=x+pd.Timedelta(days=1)
        while x.weekday()>=5: x=x+pd.Timedelta(days=1)
    return x
def one_per_pair(trs):
    trs=sorted([t for t in trs if t],key=lambda t:(t['entry'],t['sym'])); busy={}; out=[]
    for t in trs:
        if t['sym'] in busy and (busy[t['sym']] is None or busy[t['sym']]>=t['entry']): continue
        busy[t['sym']]=t['exit']; out.append(t)
    return out
def c12_c20(M,cal,start,news):
    trs=[]
    for s in FX7:
        if M.get(s) is None: continue
        m=M[s]; d=daily(m)
        for day,r in d.iterrows():
            if not np.isfinite(r.atr_prior): continue
            if news:
                if abs(r.c-r.o)<1.5*r.atr_prior: continue
                ev=cal[(cal.utc>=day)&(cal.utc<day+pd.Timedelta(hours=20))&cal.currency.isin([s[:3],s[3:]])]
                if not len(ev): continue
            elif r.tr<2.5*r.atr_prior: continue
            side=int(np.sign(r.c-r.o))
            if side==0: continue
            d1=nth_weekday(day,1); d3=nth_weekday(day,3)
            trs.append(trade(s,m,d1+pd.Timedelta(hours=7),d3+pd.Timedelta(hours=19,minutes=45),side,(r.atr_prior if news else r.atr_incl),start))
    return one_per_pair(trs)
def c22(M,start):
    if M.get('US500') is None: return []
    u=M['US500']; dc=u.close.groupby(u.index.normalize()).last(); dc=dc[dc.index.weekday<5]
    mom=np.log(dc/dc.shift(60)); sd=mom.rolling(260).std(); trs=[]
    for mon in pd.date_range(start.normalize()-pd.Timedelta(days=7),u.index.max(),freq='W-MON'):
        prior=mom[mom.index<mon]; 
        if not len(prior) or not np.isfinite(sd[sd.index<mon].iloc[-1]): continue
        mo=prior.iloc[-1]; 
        if abs(mo)<sd[sd.index<mon].iloc[-1]: continue
        side=-1 if mo>0 else 1
        for s in C22L:
            if M.get(s) is None: continue
            atr=daily(M[s]).atr_prior; a=atr[atr.index<=mon]
            if not len(a) or not np.isfinite(a.iloc[-1]): continue
            trs.append(trade(s,M[s],mon+pd.Timedelta(hours=7),mon+pd.Timedelta(days=4,hours=19,minutes=45),side,1.5*a.iloc[-1],start))
    return one_per_pair(trs)
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('--start',default='2026-12-14'); ap.add_argument('--out',default=H); ap.add_argument('--parity-to',default=None,help='PARITY CHECK ONLY on pre-2025 history: allow --start before 2026-12-14, data must end before 2025-01-01')
    a=ap.parse_args(); start=pd.Timestamp(a.start)
    syms=sorted(set(FX7+C22L+['US500'])); M={s:load(a.data,s) for s in syms}
    if a.parity_to is None: assert start>=pd.Timestamp('2026-12-14'), 'scoring before 2026-12-14 is the sealed holdout'
    else:
        assert pd.Timestamp(a.parity_to)<=pd.Timestamp('2025-01-01'); M={k:(v[v.index<a.parity_to] if v is not None else None) for k,v in M.items()}
        assert all(v is None or v.index.max()<pd.Timestamp('2025-01-01') for v in M.values()), 'parity mode is for pre-2025 history only'
    if a.parity_to is None: F.build_usdq_forward({k:v.close for k,v in M.items() if v is not None and k in F.PAIRS})   # v3 timestamp conversion, 2025+
    cf=os.path.join(a.data,'CALENDAR_HIGH.csv'); cal=pd.read_csv(cf) if os.path.exists(cf) else pd.DataFrame(columns=['server_time','currency'])
    if len(cal): cal['utc']=to_utc(pd.to_datetime(cal.server_time,format='%Y.%m.%d %H:%M'))
    else: cal['utc']=pd.Series(dtype='datetime64[ns]')
    rows=[]; BK=[]
    for k,f in (('FWD-C12',lambda: c12_c20(M,cal,start,False)),('FWD-C20',lambda: c12_c20(M,cal,start,True)),('FWD-C22',lambda: c22(M,start))):
        BLOCKED.clear(); rows+=[dict(candidate=k,**t) for t in f()]; BK+=[dict(candidate=k,**b) for b in BLOCKED]
    pd.DataFrame(BK,columns=['candidate','sym','signal','reason']).to_csv(os.path.join(a.out,'FORWARD_M15_BLOCKED.csv'),index=False)
    L=pd.DataFrame(rows,columns=['candidate','sym','entry','exit','side','status','R','entry_px','exit_px','stop_d','cost_px']); L.to_csv(os.path.join(a.out,'FORWARD_M15_LEDGER.csv'),index=False)
    lines=[f'# Forward M15 shadow report (no orders), start {start.date()}, cost source {F.SOURCE}','']
    for k in ('FWD-C12','FWD-C20','FWD-C22'):
        x=L[(L.candidate==k)&(L.status!='open')]; n=len(x); mu=x.R.mean() if n else float('nan'); t=mu/x.R.std()*np.sqrt(n) if n>1 and x.R.std()>0 else float('nan')
        lines.append(f'- {k} (shadow observation, failed gate): closed {n}, open {int(((L.candidate==k)&(L.status=="open")).sum())}, mean R {mu:.3f}, t {t:.2f}')
    open(os.path.join(a.out,'FORWARD_M15_REPORT.md'),'w').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
