"""Independent rebuild of CVM (OPUS 1, sealed prereg 99d60a5a) on 2015-01..2024-12 with MetaQuotes-Demo MT5 prices (Search A code;
does not import OPUS code). Signals: carry r_i - r_USD; momentum ln(S_t/S_t-12); value -ln(Q_t/Q_t-60), Q = S*CPI_i/CPI_USD;
rates/CPI = OPUS inputs history (CPI already lagged as in the EA: row t holds CPI known at month-end t). Price S = MT5 daily close
(21:00 UTC) of the month's last trading day, USD per foreign unit. Rank-scale, equal-weight available (>=2), top 3 by |score|.
Modes: SEALED (enter/exit at month-end close, stop on daily closes, OPUS cost table + carry accrual - markup) and EXEC (enter 01:00 UTC
next day, intraday stop on M15, fx_costs v3 base costs + signed swap). 0.01 lot; stop = $40 loss incl. cost (sealed rule).
Value needs 60 months of prices: MT5 starts 2010, so the first full-signal month is 2015-01 (2010-14 cannot be rebuilt here)."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs'); import fx_costs as F
D='/mnt/user-data/uploads/trillzz-shared/data/mt5_hist_copy_20261212/'
CUR=['AUD','NZD','GBP','JPY','CHF','CAD','EUR']; SYM={'AUD':'AUDUSD','NZD':'NZDUSD','GBP':'GBPUSD','JPY':'USDJPY','CHF':'USDCHF','CAD':'USDCAD','EUR':'EURUSD'}
MK={'EURUSD':0.085,'AUDUSD':0.425,'GBPUSD':0.12,'NZDUSD':0.195,'USDJPY':0.035,'USDCHF':0.045,'USDCAD':0.06}
SEAL_SPREAD={'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDJPY':1.0,'USDCHF':1.5,'USDCAD':1.5}
def load(s):
    d=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(D+f'{s}_M15_*.csv'))],ignore_index=True)
    st=pd.to_datetime(d.server_time,format='%Y.%m.%d %H:%M')
    u=st.dt.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
    d.index=pd.DatetimeIndex(u); d=d[d.index.notna()]; return d[~d.index.duplicated()].sort_index()
M={c:load(SYM[c]) for c in CUR}
def daily(m):
    lab=(m.index+pd.Timedelta(hours=3)).floor('D'); g=m.groupby(lab); d=pd.DataFrame({'c':g.close.last(),'n':g.close.size()}); return d[(d.n>=24)&(d.index.weekday<5)]
DLY={c:daily(M[c]) for c in CUR}
def usd_per(c,px): return px if SYM[c].endswith('USD') else 1.0/px
inp=pd.read_csv('/mnt/project-files/strategy-research/search/cvm_rebuild/cvm_inputs_history_to_2024.csv'); inp['month']=pd.PeriodIndex(inp.month,freq='M'); inp=inp.set_index('month')
months=pd.period_range('2010-01','2024-12',freq='M')
ME={}   # month -> {c: (date, close)}
for c in CUR:
    d=DLY[c]; g=d.groupby(d.index.to_period('M'))
    for p,x in g: ME.setdefault(p,{})[c]=(x.index[-1],x.c.iloc[-1])
def scale(v):
    v={k:x for k,x in v.items() if np.isfinite(x)}; n=len(v)
    if n<2: return {}
    r=pd.Series(v).rank(method='average'); return {k:(r[k]-(n+1)/2)/((n-1)/2) for k in v}
def select(t):
    S=lambda c,k: usd_per(c,ME[k][c][1]) if (k in ME and c in ME[k]) else np.nan
    row=inp.loc[t]; row60=inp.loc[t-60] if (t-60) in inp.index else None
    car={c:row[f'rate_{c}']-row['rate_USD'] for c in CUR}
    mom={c:np.log(S(c,t)/S(c,t-12)) for c in CUR}
    val={}
    for c in CUR:
        try: q=S(c,t)*row[f'cpi_{c}']/row['cpi_USD']; q0=S(c,t-60)*row60[f'cpi_{c}']/row60['cpi_USD']; val[c]=-np.log(q/q0)
        except Exception: val[c]=np.nan
    sc=[scale(car),scale(mom),scale(val)]; comb={}
    for c in CUR:
        x=[s[c] for s in sc if c in s]
        if len(x)>=2: comb[c]=np.mean(x)
    order=sorted(comb,key=lambda c:(-abs(comb[c]),CUR.index(c)))[:3]
    return {c:int(np.sign(comb[c])) for c in order if comb[c]!=0}
def run(mode):
    seg=[]; pos={}   # c -> dict(dir, entry_t, entry_px, stop_px)
    test=pd.period_range('2015-01','2024-11',freq='M')
    for t in test:
        want=select(t); te=ME[t]; nxt=t+1
        for c in list(pos):           # close changed positions at this rebalance
            if want.get(c)!=pos[c]['dir']: seg.append(close(c,pos.pop(c),t,mode,'rebalance'))
        for c,dr in want.items():
            if c in pos: continue
            p=open_(c,dr,t,mode)
            if p: pos[c]=p
        # walk to next month-end checking stops
        for c in list(pos):
            r=check_stop(c,pos[c],t,mode)
            if r is not None: seg.append(r); pos.pop(c)
    for c in list(pos): seg.append(close(c,pos.pop(c),pd.Period('2024-12','M'),mode,'end'))
    return pd.DataFrame(seg)
def t_entry(c,t,mode):
    d0,px=ME[t][c]
    if mode=='SEALED': return d0+pd.Timedelta(hours=21),px
    m=M[c]; et=d0+pd.Timedelta(hours=21+4); i=min(m.index.searchsorted(et),len(m)-1); return m.index[i],(m.open.iloc[i] if m.index[i]>=et else m.close.iloc[i])
def cost_px(s,ts,mode):  # round-trip costs in price units (spread+slip+commission), excluding swap
    p=F.pip(s)
    if mode=='SEALED': return (SEAL_SPREAD[s]+0.6)*p+0.14/(1000 if s.endswith('USD') else 1000/ts[1])
    b=F.cost_breakdown(s,ts[0],ts[0],tier='base'); return (b['spread_pips']+b['slippage_pips']+b['commission_pips'])*p
def pdir(c,dr): return dr if SYM[c].endswith('USD') else -dr     # +1 = long the MT5 pair
def open_(c,dr,t,mode):
    s=SYM[c]; et,px=t_entry(c,t,mode); upu=1000.0 if s.endswith('USD') else 1000.0/px
    cp=cost_px(s,(et,px),mode); stop_d=40.0/upu-cp
    return dict(dir=dr,entry_t=et,entry_px=px,stop_px=px-pdir(c,dr)*stop_d,cost=cp*upu,month=t)
def pnl(c,p,xt,xpx,mode,how):
    s=SYM[c]; pd_=pdir(c,p['dir']); upu=1000.0 if s.endswith('USD') else 1000.0/xpx
    gross=pd_*(xpx-p['entry_px'])*upu
    if mode=='SEALED':
        days=(xt-p['entry_t']).total_seconds()/86400; r=inp.loc[p['month']]; gap=(r[f'rate_{c}']-r['rate_USD'])/100
        notional=1000.0*p['entry_px'] if s.endswith('USD') else 1000.0
        acc=p['dir']*gap*notional*days/365 if np.isfinite(gap) else 0.0
        sw=acc-int(days)*MK[s]*F.pip(s)*upu        # OPUS published per-night markup table (v2: was a 0.5 pip proxy)
    else:
        sw=-F.swap_pips(s,p['entry_t'],xt,pd_,'base',price=p['entry_px'])*F.pip(s)*upu
    return dict(cur=c,sym=s,dir=p['dir'],month=str(p['month']),entry_t=p['entry_t'],exit_t=xt,how=how,gross=gross,cost=p['cost'],swap=sw,net=gross-p['cost']+sw)
def close(c,p,t,mode,how):
    xt,xpx=t_entry(c,t,mode); return pnl(c,p,xt,xpx,mode,how)
def check_stop(c,p,t,mode):
    s=SYM[c]; pd_=pdir(c,p['dir'])
    if mode=='SEALED':
        nx=ME.get(t+1,{}).get(c); end=nx[0] if nx else DLY[c].index[-1]
        d=DLY[c][(DLY[c].index>p['entry_t'].normalize())&(DLY[c].index<end)]
        hit=np.nonzero(pd_*(d.c.values-p['stop_px'])<=0)[0]
        if len(hit): i=hit[0]; return pnl(c,p,d.index[i]+pd.Timedelta(hours=21),d.c.values[i],mode,'stop')
        return None
    m=M[c]; nx=ME.get(t+1,{}).get(c); end=(nx[0]+pd.Timedelta(hours=25)) if nx else m.index[-1]
    w=m[(m.index>p['entry_t'])&(m.index<end)]
    hit=np.nonzero((w.low.values<=p['stop_px']) if pd_>0 else (w.high.values+F.SPREAD['base'][s]*F.pip(s)>=p['stop_px']))[0]
    if len(hit): i=hit[0]; return pnl(c,p,w.index[i],p['stop_px']-pd_*F.STOP_EXTRA['base']*F.pip(s),mode,'stop')
    return None
if __name__=='__main__':
    out={}
    for mode in ('SEALED','EXEC'):
        S=run(mode); S.to_csv(f'/mnt/project-files/strategy-research/search/cvm_rebuild/CVM_REBUILD_{mode}_2015_2024.csv',index=False); out[mode]=S
        S['y']=pd.to_datetime(S.exit_t).dt.year
        y=S.groupby('y').net.sum()
        mon=S.groupby(pd.to_datetime(S.exit_t).dt.to_period('M')).net.sum().reindex(pd.period_range('2015-01','2024-12',freq='M'),fill_value=0)
        print(mode,'segments',len(S),'stops',(S.how=='stop').sum(),'net $',round(S.net.sum(),1),'gross',round(S.gross.sum(),1),'cost',round(S.cost.sum(),1),'swap',round(S.swap.sum(),1),
              'Sharpe(ann)',round(mon.mean()/mon.std()*np.sqrt(12),2),'pos yrs',int((y>0).sum()),'/',len(y),'worst month',round(mon.min(),1))
        print(' by year',y.round(0).to_dict()); print(' by cur',S.groupby('cur').net.sum().round(0).to_dict())
