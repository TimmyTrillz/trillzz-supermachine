"""Forward shadow harness (NO ORDERS). Frozen rules: ../../PREREG_FORWARD_SHADOW_20261212.md
Input: a folder of daily CSVs named SYMBOL.csv with columns date,open,high,low,close,volume (UTC/exchange dates).
Usage: python forward.py DATA_DIR [--start 2026-12-14] [--out DIR]
Writes FORWARD_LEDGER.csv (closed + open hypothetical trades) and FORWARD_REPORT.md. Bars before --start are warm-up only:
no trade with a signal before --start is ever produced or reported.
"""
import numpy as np, pandas as pd, argparse, os, sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import challenge_sim as CS
RISK=37.5
US13=['AAPL','MSFT','NVDA','AMZN','GOOG','META','TSLA','AMD','NFLX','INTC','NKE','KO','BABA']
CR4=['BTCUSDT','ETHUSDT','XRPUSDT','LTCUSDT']
CSPR={'BTCUSDT':0.0006,'ETHUSDT':0.0010,'XRPUSDT':0.0020,'LTCUSDT':0.0020}
def atr(d,n=20):
    pc=d.close.shift(1); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    return tr.rolling(n).mean()
def costs(sym,d):
    px=d.close.values
    if sym in CR4: return px*(CSPR[sym]+2*0.0004+2*0.0003), px*0.0010, -px*0.25/365, -px*0.25/365, np.ones(len(px)), 0.01, 1250.0
    nights=np.where(pd.to_datetime(d.index).weekday==4,3.0,1.0)
    return px*(0.0005+2*0.00004+2*0.0003), px*0.0005, -px*0.08/360, -px*0.03/360, nights, 1.0, 'stk'
def simulate(sym,d,sig,k,trail,maxhold,start):
    """One position at a time per symbol; entry next open; initial stop k*ATR; optional chandelier trail; time cap maxhold."""
    A=atr(d).values; o,h,l,c=[d[x].values for x in ('open','high','low','close')]; idx=d.index
    cost,sxa,swl,sws,nt,upu,cap=costs(sym,d); out=[]; i=0; n=len(d)
    while i<n-1:
        s=sig[i]
        if s==0 or idx[i]<start or not A[i]==A[i]: i+=1; continue
        sd=k*A[i]; u_=upu[i] if np.ndim(upu) else upu; feas=(sd+cost[i]+sxa[i])*u_<=RISK
        if cap=='stk': feas&=(RISK/sd)*c[i]<=2500
        elif cap is not None: feas&=c[i]*0.01<=cap
        if not feas: BLOCKED.append(dict(sym=sym,signal=idx[i],reason='size: 0.01-lot stop risk > $37.50' if cap is None else 'size/notional cap')); i+=1; continue
        e=o[i+1]; stop=e-s*sd; best=e; j=i+1; swp=0.0; status='open'; ex=np.nan
        while j<n:
            if s>0 and o[j]<=stop and j>i+1: ex=o[j]-sxa[i]; status='stop'; break
            if s>0 and l[j]<=stop: ex=stop-sxa[i]; status='stop'; break
            if s<0 and o[j]>=stop and j>i+1: ex=o[j]+sxa[i]; status='stop'; break
            if s<0 and h[j]>=stop: ex=stop+sxa[i]; status='stop'; break
            if j-i>=maxhold: ex=c[j]; status='time'; break
            swp+=nt[j]*(swl[j] if s>0 else sws[j])
            if trail:
                if s>0: best=max(best,c[j]); stop=max(stop,best-trail*A[i])
                else: best=min(best,c[j]); stop=min(stop,best+trail*A[i])
            j+=1
        if status=='open': j=n-1; ex=c[j]
        out.append(dict(sym=sym,signal=idx[i],entry=idx[i+1],exit=idx[j],side=int(s),status=status,R=(s*(ex-e)-cost[i]+swp)/sd,entry_px=e,exit_px=ex,stop_d=sd,cost_px=cost[i],swap_px=swp))
        if status=='open': break
        i=j
    return out
BLOCKED=[]
def portfolio(trs,maxopen=2):
    trs=sorted(trs,key=lambda t:(t['entry'],t['sym'])); acc=[]; busy={}
    for t in trs:
        busy={k:v for k,v in busy.items() if v>=t['entry']}
        if t['sym'] in busy or len(busy)>=maxopen: BLOCKED.append(dict(sym=t['sym'],signal=t.get('signal'),reason='max open / same pair')); continue
        busy[t['sym']]=t['exit'] if t['status']!='open' else pd.Timestamp('2100-01-01'); acc.append(t)
    return acc
def cand_A1(D,start):
    trs=[]
    for s in US13:
        if s not in D: continue
        d=D[s]; hi=d.close.rolling(100).max().shift(1); sig=(d.close>hi).astype(int).values
        trs+=simulate(s,d,sig,3,3,250,start)
    return portfolio(trs)
def cand_A2(D,start):
    trs=[]
    for s in CR4:
        if s not in D: continue
        d=D[s]; hi=d.close.rolling(100).max().shift(1); sig=(d.close>hi).astype(int).values
        trs+=simulate(s,d,sig,3,3,250,start)
    return portfolio(trs)
def cand_B1(D,start):
    trs=[]
    for s in US13:
        if s not in D: continue
        d=D[s]; A=atr(d); gap=d.open-d.close.shift(1); vm=d.volume.rolling(50).median().shift(1)
        ev=(gap.abs()>1.5*A.shift(1))&(d.volume>3*vm); sig=(np.sign(gap)*ev).fillna(0).astype(int).values
        trs+=simulate(s,d,sig,2,None,10,start)
    return portfolio(trs)

# ---- FX (AMENDMENT_6_FORWARD_FX_ONLY): owner rule 2026-12-12 13:41 "forex only" ----
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','costs')); import fx_costs as FXC
FX18=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','EURJPY','GBPJPY','AUDJPY','EURAUD','EURCHF','CADJPY','AUDNZD','GBPAUD','GBPCAD','GBPNZD']
def fx_costs(sym,d,tier='base'):
    """Price-unit arrays for simulate(): round-trip cost (spread at 22:00 UTC rollover-hour key both legs = conservative for daily
    opens, commission, slippage), stop extra, signed daily swap (fx_costs rates; Wednesday triple), 0.01-lot USD per price unit."""
    p=FXC.pip(sym); px=d.close.values; idx=pd.to_datetime(d.index)
    rt=np.array([FXC.round_trip_pips(sym,t+pd.Timedelta(hours=22),t+pd.Timedelta(hours=22),tier=tier) for t in idx])*p
    sx=np.full(len(px),FXC.STOP_EXTRA[tier]*p)
    sw=lambda side: np.array([-FXC.swap_pips(sym,t-pd.Timedelta(hours=3),t+pd.Timedelta(hours=21,minutes=30),side,tier,price=c) for t,c in zip(idx,px)])*p
    q=sym[3:]; upu=(1000.0 if q=='USD' else (1000.0/px if sym.startswith('USD') else 1000.0*np.array([FXC.usd_per_quote(q,t+pd.Timedelta(hours=22))[0] for t in idx])))
    return rt, sx, sw(1), sw(-1), np.ones(len(px)), upu, None
_costs_orig=costs
def costs(sym,d):
    if sym in FX18: return fx_costs(sym,d)
    return _costs_orig(sym,d)
def cand_AFX1(D,start):
    """Lane A batch 12 X3 trend pullback, FX18 pooled, long only, N250 z1.0 k3 T20 (D 2010-17 +0.051 R n254, V 2018-24 +0.069 R n78), max 2 open."""
    trs=[]
    for s in FX18:
        if s not in D: continue
        d=D[s]; c=d.close; r=lambda n: c.pct_change(n,fill_method=None); sd=r(1).rolling(20).std()
        tr=np.sign(r(250)); pb=(r(5)*tr< -1.0*sd*np.sqrt(5)); sig=(tr*pb).fillna(0).clip(lower=0).astype(int).values
        trs+=simulate(s,d,sig,3,None,20,start)
    return portfolio(trs)

CANDS={'FWD-AFX1':cand_AFX1}  # AMENDMENT_6: FX only. FWD-A1 (US13) and FWD-B1 (PEAD) retired; FWD-A2 (crypto) dropped by AMENDMENT_5. B/C FX candidates added when frozen.
def load(folder):
    D={}
    for f in os.listdir(folder):
        if not f.endswith('.csv'): continue
        d=pd.read_csv(os.path.join(folder,f)); d.columns=[c.lower() for c in d.columns]
        if 'date' not in d.columns or 'close' not in d.columns: continue  # e.g. MANIFEST.csv
        d['date']=pd.to_datetime(d['date']).dt.tz_localize(None).dt.normalize(); d=d.drop_duplicates('date').set_index('date').sort_index()
        D[f[:-4]]=d[['open','high','low','close','volume']].astype(float).dropna()
    return D
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('--start',default='2026-12-14'); ap.add_argument('--out',default=os.path.dirname(os.path.abspath(__file__)))
    a=ap.parse_args(); start=pd.Timestamp(a.start); D=load(a.data); rows=[]
    if not os.path.exists(os.environ.get('FX_USDQ_FWD_CSV',os.path.join(os.path.dirname(FXC.__file__),'data','USD_PER_QUOTE_DAILY_FORWARD.csv'))):
        # fx_costs v3: timestamp pip-value conversion for 2025+ (forward_m15 writes this from MT5 M15 when it runs first; else Yahoo daily)
        FXC.build_usdq_forward({s:D[s].close.set_axis(D[s].index+pd.Timedelta(hours=20)) for s in D if s in FXC.PAIRS})
    for name,f in CANDS.items():
        for t in f(D,start): rows.append(dict(candidate=name,**t))
    L=pd.DataFrame(rows,columns=['candidate','sym','signal','entry','exit','side','status','R','entry_px','exit_px','stop_d','cost_px','swap_px'])
    Bk=pd.DataFrame(BLOCKED,columns=['sym','signal','reason']); Bk.insert(0,'candidate','FWD-AFX1'); Bk=Bk[pd.to_datetime(Bk.signal)>=start] if len(Bk) else Bk
    Bk.to_csv(os.path.join(a.out,'FORWARD_BLOCKED.csv'),index=False)
    L.to_csv(os.path.join(a.out,'FORWARD_LEDGER.csv'),index=False)
    lines=[f'# Forward shadow report (no orders) — data to {max(d.index.max() for d in D.values()).date()}, start {start.date()}','']
    for name in CANDS:
        x=L[(L.candidate==name)&(L.status!='open')]; n=len(x); m=x.R.mean() if n else float('nan'); t=(m/x.R.std()*np.sqrt(n)) if n>1 and x.R.std()>0 else float('nan')
        lines.append(f'- {name}: closed {n}, open {int(((L.candidate==name)&(L.status=="open")).sum())}, mean R {m:.3f}, t {t:.2f}'+(' — gate met' if n>=30 and m>0 and t>=1.5 else ''))
    open(os.path.join(a.out,'FORWARD_REPORT.md'),'w').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
