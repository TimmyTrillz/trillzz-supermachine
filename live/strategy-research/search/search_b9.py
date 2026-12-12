import numpy as np, pandas as pd, json, glob, itertools
import search_b8 as B
from runner import stats
from families import atr
from search_pooled import portfolio
US=B.US
def load(s):
    fs=sorted(glob.glob(B.SRC+f'{s}_M15_*.csv')); df=pd.concat([pd.read_csv(f) for f in fs])
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M'); df.index=pd.DatetimeIndex(B.to_utc(st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated()].sort_index(); df=df[df.index<'2024-12-31 21:00']; df['spr']=0.0
    h=df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','spr':'first','real_volume':'sum'}).dropna(subset=['open'])
    lab=(h.index+pd.Timedelta(hours=3)).floor('D')
    d=h.groupby(lab).agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'),spr=('spr','median'),v=('real_volume','sum'),n=('close','size'))
    d=d[d.n>=5]
    if s=='META': d=d[d.index>='2022-06-09']
    if s=='GOOG': d=d[d.index>='2014-04-04']
    return d[(d.h>=d.l)&(d.c>0)]
if __name__=='__main__':
    for s in US: B.DATA[s]=load(s)
    C={s:{st:B.costs(s,B.DATA[s],st) for st in (False,True)} for s in US}
    rows=[]; T={s:{} for s in US}
    for s in US:
        d=B.DATA[s]; A=atr(d); gap=(d.o-d.c.shift(1)); vm=d.v.rolling(50).median().shift(1)
        for g,v,mode,Tm,k in itertools.product((1.0,1.5,2.0),(2,3),('follow','fade'),(5,10,20),(2,3)):
            ev=(gap.abs()>g*A.shift(1))&(d.v>v*vm)
            sig=(np.sign(gap)*ev).fillna(0)*(1 if mode=='follow' else -1)
            key='E|'+json.dumps(dict(g=g,v=v,mode=mode,T=Tm,k=k),sort_keys=True)
            tt=B.run_sig(s,d,A,sig,k,0,Tm,C[s]); T[s][key]=tt
            r=dict(sym=s,basket='single',fam='E',params=key.split('|',1)[1]); B.summ(r,tt); rows.append(r)
    for key in T[US[0]]:
        r=dict(sym='US13',basket='pooled',fam='E',params=key.split('|',1)[1])
        for st in (False,True):
            acc=portfolio({s:T[s][key][st] for s in US}); a=np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)); B.summ(r,{st:a})
        rows.append(r)
    closes=pd.DataFrame({s:B.DATA[s].c for s in US})
    for L_,mode,k in itertools.product((5,10),('long_bot2','short_top2','ls1'),(2,3)):
        ret=closes.pct_change(L_,fill_method=None); rk=ret.rank(axis=1); cnt=ret.notna().sum(axis=1); per={}
        for s in US:
            d=B.DATA[s]; A=atr(d); r_=rk[s].reindex(d.index); cn=cnt.reindex(d.index); mo=pd.Series(d.index.weekday==0,index=d.index)&(cn>=6)
            if mode=='long_bot2': sig=((r_<=2)&mo).astype(int)
            elif mode=='short_top2': sig=-((r_>cn-2)&mo).astype(int)
            else: sig=((r_<=1)&mo).astype(int)-((r_>cn-1)&mo).astype(int)
            per[s]=B.run_sig(s,d,A,sig,k,0,5,C[s])
        r=dict(sym='US13',basket='pooled',fam='R',params=json.dumps(dict(L=L_,mode=mode,k=k)))
        for st in (False,True):
            acc=portfolio({s:per[s][st] for s in US}); a=np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)); B.summ(r,{st:a})
        rows.append(r)
    Ld=pd.DataFrame(rows); Ld.to_csv('ledger_b9.csv',index=False); print(len(Ld))
    Dmin=np.where(Ld.basket=='pooled',100,60)
    from scipy import stats as ss
    d1=Ld[(Ld.D_b_n>=Dmin)&(Ld.D_b_mR>0)&(Ld.D_b_t>=2)].copy(); print('D-pass',len(d1))
    d1['p']=1-ss.norm.cdf(d1.V_b_t.fillna(-9)); m=len(d1); d1=d1.sort_values('p'); d1['rank']=np.arange(1,m+1)
    kk=d1.loc[d1.p<=0.10*d1['rank']/m,'rank'].max() if m else 0; kk=0 if pd.isna(kk) else kk
    ok=d1[(d1['rank']<=kk)&(d1.V_b_mR>0)&(d1.V_s_mR>0)&(d1.V_b_n>=60)&(d1.V_pos_years>=2)]
    print('BH k',kk,'survivors',len(ok))
    pd.set_option('display.width',250); pd.set_option('display.max_colwidth',80)
    print(d1.head(10)[['sym','basket','fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','V_pos_years']].round(3).to_string())
    print(Ld.groupby(['basket','fam'])[['D_b_n','D_b_mR','V_b_mR']].median().round(3))
