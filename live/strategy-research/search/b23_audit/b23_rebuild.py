"""A6 independent raw-price rebuild of B23 (Search A code; does not import B's engine). MT5 M15 bid CSVs -> UTC via Europe/Athens
(server = EET/EEST; verified: rollover spread peak sits at server 23:00 in the US-only DST weeks), daily bars ending 21:00 UTC
(>= 24 M15 bars), ATR14 = mean true range of 14 daily bars, US calendar, same frozen rule. Fills: long pays ask (bid + max(bar spread,
fx_costs base spread)), short stops trigger on ask; costs: fx_costs v3 base commission + slippage + stop extra + signed swap."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs'); import fx_costs as F
D='/mnt/user-data/uploads/trillzz-shared/data/mt5_hist_copy_20261212/'
PAIRS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
ev=set(pd.to_datetime(pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv').date))
def load(s):
    d=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(D+f'{s}_M15_*.csv'))],ignore_index=True)
    st=pd.to_datetime(d.server_time,format='%Y.%m.%d %H:%M')
    utc=st.dt.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC').dt.tz_localize(None)
    d.index=pd.DatetimeIndex(utc); d=d[d.index.notna()]; d=d[~d.index.duplicated()].sort_index()
    d['spr']=d.spread_points*(0.001 if s.endswith('JPY') else 0.00001); return d
def run():
    out=[]
    for s in PAIRS:
        m=load(s); p=F.pip(s); lab=(m.index+pd.Timedelta(hours=3)).floor('D'); g=m.groupby(lab)
        d=pd.DataFrame({'h':g.high.max(),'l':g.low.min(),'c':g.close.last(),'n':g.close.size()}); d=d[d.n>=24]
        pc=d.c.shift(1); tr=pd.concat([d.h-d.l,(d.h-pc).abs(),(d.l-pc).abs()],axis=1).max(axis=1); d['atr']=tr.rolling(14).mean()
        mv=d.c.diff(); t=m.index; o=m.open.values; hi=m.high.values; lo=m.low.values; spr=m.spr.values
        tab=F.SPREAD['base'][s]*p; slip=F.SLIP_SIDE['base']*p; sx=F.STOP_EXTRA['base']*p
        for i in range(15,len(d)-11):
            L=d.index[i]
            if L<pd.Timestamp('2010-01-01') or L not in ev: continue
            if not abs(mv.iloc[i])>=1.5*d.atr.iloc[i-1]: continue
            side=int(np.sign(mv.iloc[i])); a=d.atr.iloc[i]; sd=2.5*a
            et=d.index[i+1]+pd.Timedelta(hours=1); xt=d.index[i+11]+pd.Timedelta(hours=1)
            ei=t.searchsorted(et); xi=t.searchsorted(xt)
            if ei>=len(t) or xi>=len(t) or t[ei]-et>pd.Timedelta(hours=2): continue
            sp_e=max(spr[ei] if spr[ei]>0 else 0,tab)
            e=o[ei]+(sp_e if side>0 else 0)+side*slip               # executable price (long at ask, short at bid)
            stop=e-side*sd; ex=None; how='time'; k=ei
            for k in range(ei,xi):
                spk=max(spr[k] if spr[k]>0 else 0,tab)
                if side>0 and lo[k]<=stop: ex=stop-sx; how='stop'; break
                if side<0 and hi[k]+spk>=stop: ex=stop+sx; how='stop'; break
            if ex is None:
                k=xi; spx=max(spr[xi] if spr[xi]>0 else 0,tab); ex=o[xi]+(spx if side<0 else 0)-side*slip
            upu=1000.0 if s.endswith('USD') else 1000.0/e
            b=F.cost_breakdown(s,t[ei],t[k],tier='base',side=side,stop_exit=(how=='stop'))
            comm=b['commission_pips']*p*upu; swap=-b['swap_pips']*p*upu
            pnl=side*(ex-e)*upu-comm+swap; risk=(sd+sx)*upu+comm; u=np.floor(37.5/risk+1e-9)
            if u<=0: continue
            out.append(dict(sym=s,event_date=L,entry_t=t[ei],exit_t=t[k],side=side,how=how,R=u*pnl/37.5))
    return pd.DataFrame(out)
if __name__=='__main__':
    R=run(); R.to_csv('/mnt/project-files/strategy-research/search/b23_audit/B23_REBUILD_LEDGER.csv',index=False)
    B=pd.read_pickle('/home/claude/b23_base.pkl')
    m=B.merge(R,on=['sym','entry_t'],how='outer',suffixes=('_B','_A'),indicator=True)
    both=m[m._merge=='both']; print('B',len(B),'A',len(R),m._merge.value_counts().to_dict())
    print('side agree',(both.side_B==both.side_A).mean(),'exit agree',(both.exit_t_B==both.exit_t_A).mean(),'R corr',both.R_B.corr(both.R_A).round(4),'mean |dR|',(both.R_B-both.R_A).abs().mean().round(4))
    for lo,hi in (('2010','2018'),('2018','2025')):
        x=R[(R.entry_t>=lo)&(R.entry_t<hi)].R; print('rebuild',lo,hi,len(x),round(x.sum(),3),round(x.mean(),3),round(x.mean()/x.std()*np.sqrt(len(x)),2))
    print(m[m._merge!='both'][['sym','entry_t','_merge','R_B','R_A']].to_string())
