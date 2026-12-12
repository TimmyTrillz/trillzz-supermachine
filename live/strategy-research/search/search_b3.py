import numpy as np, pandas as pd, json, itertools, pickle
from core import sim_all, cost_arrays, upu_min
from runner import prep, Dd
from families import atr
from search_pooled import portfolio, stats
CUR={'EURUSD':('099741',1),'GBPUSD':('096742',1),'AUDUSD':('232741',1),'NZDUSD':('112741',1),
     'USDJPY':('097741',-1),'USDCAD':('090741',-1),'USDCHF':('092741',-1)}
FX7=list(CUR)
T=pd.read_pickle('cftc_tff.pkl'); T['code']=T.CFTC_Contract_Market_Code.astype(str).str.strip()
def cot(code):
    x=T[T.code==code].drop_duplicates('date').set_index('date').sort_index()
    oi=x.Open_Interest_All.astype(float)
    lev=(x.Lev_Money_Positions_Long_All-x.Lev_Money_Positions_Short_All)/oi
    am=(x.Asset_Mgr_Positions_Long_All-x.Asset_Mgr_Positions_Short_All)/oi
    return pd.DataFrame({'lev':lev,'am':am,'dlev':lev.diff()})
def to_daily(weekly, dindex):
    """weekly series indexed by Tuesday report date -> value placed on first daily label >= Tuesday+3 days."""
    use=weekly.copy(); use.index=use.index+pd.Timedelta(days=3)
    pos=dindex.searchsorted(use.index); ok=pos<len(dindex)
    s=pd.Series(np.nan,index=dindex); s.iloc[pos[ok]]=use.values[ok]; return s
P={s:prep(s) for s in FX7+['US500']}; A={s:atr(P[s][0]) for s in P}
def zser(x,W): return (x-x.rolling(W,min_periods=W//2).mean())/x.rolling(W,min_periods=W//2).std()
COT={s:cot(CUR[s][0]) for s in FX7}; COT['US500']=cot('13874A')
def sim_sym(sym,sig,k,m,Tm,stress):
    d,o,h,l,c,nt,C=P[sym]; cost,sx,swl,sws=C[stress]; a=A[sym]
    stopd=np.nan_to_num((k*a).values); tgtd=np.nan_to_num((m*a).values) if m else np.zeros(len(a))
    feas=((stopd+cost+sx)*upu_min(sym,c)<=25.0)&(stopd>0)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
    tr=sim_all(o,h,l,c,sg,stopd,tgtd,int(Tm),cost,float(sx),swl,sws,nt,feas)
    di=d.index.values.astype('datetime64[ns]').astype('int64')
    return np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
def signals():
    out=[]
    # C1/C2/C3 per symbol, side in pair terms
    for fam,col,Ws,ts in (('C1','lev',(52,156),(1.5,2.0)),('C2','am',(52,156),(1.5,2.0)),('C3','dlev',(52,),(1.5,2.0))):
        for W,t,mode in itertools.product(Ws,ts,('fade','follow')):
            sigs={}
            for s in FX7+['US500']:
                z=zser(COT[s][col],W); orient=CUR[s][1] if s in CUR else 1
                zd=to_daily(z,P[s][0].index)
                side=np.where(zd>=t,1,np.where(zd<=-t,-1,0))*orient*(-1 if mode=='fade' else 1)
                sigs[s]=pd.Series(side,index=zd.index)
            out.append((fam,dict(W=W,t=t,mode=mode),sigs))
    # C4 cross-sectional on lev z, X1 cross-sectional price
    fri=None
    for fam,W_or_L in (('C4',(52,156)),('X1',(1,4,12,26))):
        for p,mode in itertools.product(W_or_L,('follow','fade')):
            if fam=='C4':
                sc=pd.DataFrame({s:zser(COT[s]['lev'],p)*1 for s in FX7})   # currency-long positioning z
                sc.index=sc.index+pd.Timedelta(days=3)
            else:
                cl=pd.DataFrame({s:P[s][0].c for s in FX7})
                rc=np.log(cl).diff(5*p)
                for s in FX7: rc[s]*=CUR[s][1]                      # currency return vs USD
                sc=rc[rc.index.weekday==4]                           # Friday labels
            sigs={s:pd.Series(0,index=P[s][0].index) for s in FX7}
            for dt,row in sc.dropna(how='any').iterrows():
                top,bot=row.idxmax(),row.idxmin()
                if mode=='fade': top,bot=bot,top
                for s,cur_side in ((top,1),(bot,-1)):
                    idx=P[s][0].index; i=idx.searchsorted(dt)
                    if i<len(idx): sigs[s].iloc[i]=cur_side*CUR[s][1]
            out.append((fam,dict(p=p,mode=mode),sigs))
    return out
def evaluate():
    rows=[]
    for fam,params,sigs in signals():
        for k,m,Tm in itertools.product((2,3),(0,2),(5,10,20)):
            for basket,mem,idx in (('FX7',FX7,False),('US500',['US500'],True)):
                if basket=='US500' and fam in ('C4','X1'): continue
                r=dict(basket=basket,fam=fam,params=json.dumps({**params,'k':k,'m':m,'T':Tm},sort_keys=True))
                a,b,e=[pd.Timestamp(x).value for x in (('2017-01-01','2021-01-01','2025-01-01') if idx else ('2010-01-01','2018-01-01','2025-01-01'))]
                for st in (False,True):
                    acc=portfolio({s:sim_sym(s,sigs[s],k,m,Tm,st) for s in mem})
                    et=np.array([x[0] for x in acc]); R=np.array([x[2] for x in acc])
                    for pn,(x,y) in zip('DV',((a,b),(b,e))):
                        msk=(et>=x)&(et<y) if len(et) else np.zeros(0,bool)
                        n,mu,t=stats(R[msk]) if len(et) else (0,np.nan,np.nan); tag=f'{pn}_{"s" if st else "b"}'
                        r[tag+'_n']=n; r[tag+'_mR']=mu; r[tag+'_t']=t
                        if not st and pn=='V' and n:
                            ys=pd.Series(R[msk]).groupby(pd.to_datetime(et[msk]).year).sum()
                            r['V_pos_years']=int((ys>0).sum())
                rows.append(r)
    return pd.DataFrame(rows)
if __name__=='__main__':
    L=evaluate(); L.to_csv('ledger_b3.csv',index=False); print(len(L),'variants'); print(L.groupby(['basket','fam']).size())
