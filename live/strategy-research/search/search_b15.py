"""Batch 15: frozen US long-trend rules on out-of-universe US stocks (prereg PREREG_BATCH15_US_TREND_OOU, sha e7e265fb)."""
import numpy as np, pandas as pd, json, sys, glob, gzip, io, os
import search_b8 as B, search_b11 as S
from families import atr
from search_pooled import portfolio
from core import sim
EXCL=set(B.US)|{'GOOGL'}
WS,WE=pd.Timestamp('2015-01-01'),pd.Timestamp('2025-01-01')
def load_any(folder,s):
    fs=sorted(glob.glob(os.path.join(folder,f'{s}_M15_*.csv*'))+glob.glob(os.path.join(folder,f'{s}.csv*')))
    parts=[pd.read_csv(f,compression='infer') for f in fs]; df=pd.concat(parts)
    B.SRC_DF=df
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M'); df.index=pd.DatetimeIndex(B.to_utc(st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated()].sort_index(); df=df[df.index<'2024-12-31 21:00']; df['spr']=0.0
    h=df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','spr':'first'}).dropna(subset=['open']); h.columns=['o','h','l','c','spr']
    lab=(h.index+pd.Timedelta(hours=3)).floor('D')
    d=h.groupby(lab).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),spr=('spr','median'),n=('c','size'))
    d=d[(d.n>=5)&(d.h>=d.l)&(d.c>0)]
    return d
def pack(s,d):
    pk={}
    for st in (False,True):
        cost,sx,swl,sws,nt,u=B.costs('ZZZ_STOCK',d,st); pk[st]=(cost,sx,swl,sws,nt,u,'stk')
    return pk
def simtrail_import():
    import importlib.util
    src=open('search_b13.py').read().split('def runsig')[0].replace('from search_b12 import G, CLS, ALL, summ, VS, VE','')
    ns={}; exec(src,ns); return ns['simtrail']
def rules(d):
    c=d.c; mon=pd.Series(d.index.weekday==0,index=d.index); out={}
    for N,nm in ((60,'R1'),(120,'R2'),(250,'R3')):
        out[nm]=((np.sign(c.pct_change(N,fill_method=None))*mon).fillna(0).clip(lower=0),3,20,None)
    for N,nm in ((100,'R4'),(200,'R5')):
        out[nm]=((c>c.rolling(N).max().shift(1)).astype(int),3,20,None)
    out['R6']=((c>c.rolling(100).max().shift(1)).astype(int),3,100000,3)
    out['C']=(mon.astype(int)*(c.rolling(250).count()>=250),3,20,None)  # control: same warm-up as R3
    return out
def run(d,pk,A,sig,k,T,m,ST):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64'); out={}
    for st in (False,True):
        cost,sx,swl,sws,nt,u,extra=pk[st]; feas=((stopd+cost+sx)*u<=S.BUD)&(stopd>0)&((S.BUD/np.maximum(stopd,1e-9))*c<=2500)
        if m is None: tr=sim(o,h,l,c,sg,stopd,np.zeros(len(o)),int(T),cost,sx,swl,sws,nt,feas); R=tr[:,3] if len(tr) else []
        else: tr=ST(o,h,l,c,sg,stopd,np.nan_to_num((m*A).values),int(min(T,len(o))),cost,sx,swl,sws,nt,feas); R=tr[:,3] if len(tr) else []
        out[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],R]) if len(tr) else np.zeros((0,3))
        w=(pd.to_datetime(out[st][:,0])>=WS)&(pd.to_datetime(out[st][:,0])<WE) if len(out[st]) else []
        out[st]=out[st][w] if len(out[st]) else out[st]
    return out
def stats(R): return S.stats(np.asarray(R,float))
def welch(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); return (a.mean()-b.mean())/se
if __name__=='__main__':
    folder=sys.argv[1]; syms=sys.argv[2].split(',') if len(sys.argv)>2 and sys.argv[2]!='ALL' else None
    if syms is None:
        names={os.path.basename(f).split('_M15_')[0].split('.csv')[0] for f in glob.glob(os.path.join(folder,'*.csv*'))}
        syms=sorted(n for n in names if n not in EXCL and n.upper()==n and 'MANIFEST' not in n and 'SHA' not in n)
    from simtrail_mod import simtrail as ST; per={}; info=[]
    for s in syms:
        try: d=load_any(folder,s)
        except Exception as e: info.append((s,'load_fail',str(e)[:60])); continue
        yrs=(d.index[-1]-d.index[0]).days/365 if len(d) else 0
        if yrs<2: info.append((s,'short',round(yrs,1))); continue
        pk=pack(s,d); A=atr(d); per[s]={nm:run(d,pk,A,sig,k,T,m,ST) for nm,(sig,k,T,m) in rules(d).items()}; info.append((s,'ok',round(yrs,1)))
    print(len(per),'stocks used;',sum(1 for x in info if x[1]!='ok'),'skipped')
    rows=[]
    for nm in ('R1','R2','R3','R4','R5','R6','C'):
        r={'rule':nm}
        for st,tag in ((False,'b'),(True,'s')):
            x=np.vstack([per[s][nm][st] for s in per]) if per else np.zeros((0,3)); R=x[:,2]; et=pd.to_datetime(x[:,0])
            n,mu,t=stats(R); r.update({f'all_{tag}_n':n,f'all_{tag}_mR':mu,f'all_{tag}_t':t})
            if not st: r['pos_years']=int((pd.Series(R).groupby(et.year).mean()>0).sum()); r['_R']=R
            for mx in (2,5):
                acc=portfolio({s:per[s][nm][st] for s in per},maxopen=mx) if 'maxopen' in portfolio.__code__.co_varnames else (portfolio({s:per[s][nm][st] for s in per}) if mx==2 else [])
                RR=np.array([a[2] for a in acc]) if len(acc) else np.zeros(0); n2,m2,t2=stats(RR)
                r.update({f'U{mx}_{tag}_n':n2,f'U{mx}_{tag}_mR':m2,f'U{mx}_{tag}_t':t2})
        rows.append(r)
    Rc=rows[-1]['_R']
    for r in rows: r['vsC_t']=welch(r['_R'],Rc) if len(r['_R'])>2 else np.nan
    L=pd.DataFrame(rows).drop(columns='_R'); out=sys.argv[3] if len(sys.argv)>3 else 'ledger_b15.csv'; L.to_csv(out,index=False)
    pd.DataFrame(info,columns=['sym','status','x']).to_csv(out.replace('.csv','_symbols.csv'),index=False)
    print(L.round(3).to_string())
