import numpy as np, pandas as pd, json, itertools
import search_b8 as B
from core import sim, cost_arrays, upu_min, SPEC
from runner import stats, Dd as DD0
from families import atr
from search_pooled import portfolio
RF='/mnt/user-data/uploads/trillzz-shared/data/fred_rates_20261212/rates_monthly_2009_2024.csv'
MAJ=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP']; PAIRS=MAJ+B.XFX
CC={'USD':'US','EUR':'EZ','GBP':'GB','JPY':'JP','AUD':'AU','NZD':'NZ','CAD':'CA','CHF':'CH'}
def rates():
    r=pd.read_csv(RF); r.columns=[c.strip() for c in r.columns]; dc=[c for c in r.columns if 'date' in c.lower()][0]
    r[dc]=pd.to_datetime(r[dc]); r=r.set_index(dc).sort_index(); r=r[r.index<='2024-12-01'].apply(pd.to_numeric,errors='coerce')
    out={}
    for cur,cc in CC.items():
        a=r.get(f'IR3TIB01{cc}M156N'); b=r.get(f'IRSTCI01{cc}M156N')
        s=a if a is not None else b
        if a is not None and b is not None: s=a.combine_first(b)
        out[cur]=s.ffill()/100.0
    R=pd.DataFrame(out); R.index=R.index+pd.offsets.MonthBegin(2)     # month m usable from start of m+2
    return R
def daily_rates(R,idx): return R.reindex(R.index.union(idx)).ffill().reindex(idx)
def bars(s):
    if s in MAJ: return DD0[s]
    if s not in B.DATA: B.DATA[s]=B.load(s)
    return B.DATA[s]
def costpack(s,d,stress,rd):
    px=d.c.values; b,q=s[:3],s[3:]; mk=0.02 if stress else 0.01
    if s in MAJ:
        cost,sx,_,_=cost_arrays(s,d,stress); tab=SPEC[s]['tab']; cost=cost+2*tab*(1.5 if stress else 1); upu=upu_min(s,px)
        upu=np.full(len(px),upu) if np.ndim(upu)==0 else upu; nights=np.where(d.index.weekday==2,3.0,1.0)
    else:
        cost,sx,_,_,nights,upu=B.costs(s,d,stress); pip=1e-2 if s.endswith('JPY') else 1e-4; cost=cost+2*2*pip*(1.5 if stress else 1)
    diff=(rd[b]-rd[q]).values
    swl=(diff-mk)/360*px; sws=(-diff-mk)/360*px
    return cost,float(sx),np.nan_to_num(swl),np.nan_to_num(sws),nights,upu
def run():
    R=rates(); data={s:bars(s) for s in PAIRS}
    ATR={s:atr(data[s]) for s in PAIRS}; RD={s:daily_rates(R,data[s].index) for s in PAIRS}
    PK={s:{st:costpack(s,data[s],st,RD[s]) for st in (False,True)} for s in PAIRS}
    # monthly carry table on a common calendar
    cal=data['EURUSD'].index; first=cal[cal.to_series().dt.month.diff().fillna(1)!=0]
    Rm=daily_rates(R,first); carry=pd.DataFrame({s:(Rm[s[:3]]-Rm[s[3:]]) for s in PAIRS},index=first)
    rows=[]; a_,b_,e_=[pd.Timestamp(x) for x in ('2010-01-01','2018-01-01','2025-01-01')]
    for fam,K,mode,n,k in itertools.product(('C1','C2','C3'),(1,2),('pos','abs'),(50,100,200),(3,4,6)):
        if fam!='C2' and n!=50: continue
        per={}
        for s in PAIRS:
            d=data[s]; A=ATR[s]; sig=pd.Series(0,index=d.index)
            for m0 in first:
                row=carry.loc[m0].dropna()
                if len(row)<8: continue
                sc=row.abs() if mode=='abs' else row
                top=sc.sort_values(ascending=False).index[:K]
                if s not in top: continue
                dirn=1 if row[s]>0 else -1
                if mode=='pos' and dirn<0: continue
                # entry at m0's open => signal on previous bar of this symbol
                pos=d.index.searchsorted(m0)
                if pos<=0 or pos>=len(d): continue
                i=pos-1
                if fam=='C2':
                    sma=d.c.rolling(n).mean().iloc[i]
                    if not ((dirn>0 and d.c.iloc[i]>sma) or (dirn<0 and d.c.iloc[i]<sma)): continue
                if fam=='C3':
                    ratio=A.iloc[i]/A.rolling(250).median().iloc[i]
                    if not (ratio<=1.5): continue
                sig.iloc[i]=dirn
            o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values); out={}
            for st in (False,True):
                cost,sx,swl,sws,nt,upu=PK[s][st]; feas=((stopd+cost+sx)*upu<=37.5)&(stopd>0)
                tr=sim(o,h,l,c,sig.values.astype(np.int64),stopd,np.zeros(len(o)),23,cost,sx,swl,sws,nt,feas)
                di=d.index.values.astype('datetime64[ns]').astype('int64')
                out[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
            per[s]=out
        r=dict(sym='FX18',basket='pooled',fam=fam,params=json.dumps(dict(K=K,mode=mode,n=n,k=k)))
        for st in (False,True):
            acc=portfolio({s:per[s][st] for s in PAIRS}); et=pd.to_datetime([x[0] for x in acc]); Rr=np.array([x[2] for x in acc]); tag='s' if st else 'b'
            for p,(x,y) in zip('DV',((a_,b_),(b_,e_))):
                msk=(et>=x)&(et<y); nn,mu,t=stats(Rr[msk]); r[f'{p}_{tag}_n']=nn; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
                if p=='V' and not st and nn: r['V_pos_years']=int((pd.Series(Rr[msk]).groupby(et[msk].year).sum()>0).sum())
        rows.append(r)
    return pd.DataFrame(rows)
if __name__=='__main__':
    L=run(); L.to_csv('ledger_b11c.csv',index=False); pd.set_option('display.width',250)
    print(L[['fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','V_pos_years']].round(3).sort_values('D_b_t',ascending=False).to_string())
