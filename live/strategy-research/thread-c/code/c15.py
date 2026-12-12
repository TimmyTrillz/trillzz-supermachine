"""C15 liquidity-shock fade with limit entries. PREREG_C15_LIQUIDITY_SHOCK_LIMIT_ENTRY_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import c10
from c10 import prep, B, FX7, X10, TAB, qval, near_news, NEWS_END, stats
def run(P,X,p,k,vol,x,ex,stress,thru=0.2,spm=1.0):
    df,atr,A,z,vr,hr,wk,mi,mins=X[p]; o,h,l,spp,ts=A; c=df.close.values; op=df.open.values
    pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10; m1=(1.5 if stress else 1.0)*spm; slip=(0.5 if stress else 0.3)*pip
    gap=np.r_[True,np.diff(ts).astype('timedelta64[h]').astype(int)>24]; lastopen=np.maximum.accumulate(np.where(gap,np.arange(len(ts)),0))
    idx=np.nonzero((hr>=7)&(hr<=18)&(wk<5)&(np.abs(np.nan_to_num(z))>=k))[0]; out=[]; busy=-1
    def SP(i): return max(spp[i]*pt,TAB[p]*pip)*m1
    for s in idx:
        if s+8>=len(ts) or s+1<=busy: continue
        if (ts[s]-ts[lastopen[s]])<np.timedelta64(4,'h'): continue
        if vol=='thin' and not vr[s]<1.25: continue
        if ts[s]<NEWS_END and near_news(c10.N,p,ts[s]): continue
        day=pd.Timestamp(ts[s]).normalize()
        side=-int(np.sign(z[s])); S=abs(c[s]-op[s])
        if S<=0: continue
        Pp=c[s]-side*x*S   # sell (side -1): above close; buy: below close
        a=atr.asof(day)
        if not a>0: continue
        stopd=0.5*a; t=pd.Timestamp(ts[s+1]); q=qval(P,p,t)
        if 1000*stopd*q>37.5: continue
        fi=None
        for i in (s+1,s+2):
            if pd.Timestamp(ts[i]).normalize()!=day or (ts[i]-ts[s])>np.timedelta64(45,'m'): break
            if side<0 and h[i]>=Pp+thru*pip: fi=i; break
            if side>0 and l[i]<=Pp-SP(i)-thru*pip: fi=i; break
        if fi is None: continue
        stop=Pp-side*stopd; tp=Pp+side*0.5*S
        def stop_hit(i): return (l[i]<=stop) if side>0 else (h[i]>=stop-SP(i))
        def tp_hit(i): return (h[i]>=tp+thru*pip) if side>0 else (l[i]<=tp-SP(i)-thru*pip)
        exitp=None; xi=None; kind=None
        if stop_hit(fi): exitp=stop-side*slip; xi=fi; kind='stop'
        else:
            end=fi+4
            for i in range(fi+1,end+1):
                if i>=len(ts) or pd.Timestamp(ts[i]).normalize()!=day or pd.Timestamp(ts[i])>day+pd.Timedelta(hours=19,minutes=45):
                    i=i-1; exitp=(op[i+1] if False else c[i]) - (0 if side>0 else -SP(i)) ; exitp = c[i]-slip if side>0 else c[i]+SP(i)+slip; xi=i; kind='cap'; break
                if i==end:
                    exitp=op[i]-slip if side>0 else op[i]+SP(i)+slip; xi=i; kind='time'; break
                if stop_hit(i): exitp=stop-side*slip; xi=i; kind='stop'; break
                if ex=='tp' and tp_hit(i): exitp=tp; xi=i; kind='tp'; break
        if exitp is None: continue
        g=side*(exitp-Pp); comm=0.14/(1000*q)
        # gross-of-spread reference: price move only (mid-ish, bid to bid)
        out.append(dict(pair=p,entry=pd.Timestamp(ts[fi]),exit=pd.Timestamp(ts[xi]),side=side,kind=kind,G=g/stopd,R=(g-comm)/stopd)); busy=xi
    return out
if __name__=='__main__':
    c10.N=c10.news(); X={}; P={}
    for p in FX7+X10: X[p]=prep(p); P[p]=X[p][:3]
    units={'FX7':FX7,'X10':X10}; rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c15',exist_ok=True)
    for u in units:
        for k in (3,4):
            for vol in ('all','thin'):
                for x in (0.0,0.25):
                    for ex in ('tp','time'):
                        res={}
                        for st in (False,True):
                            tl=[]
                            for p in units[u]: tl+=run(P,X,p,k,vol,x,ex,st)
                            res[st]=pd.DataFrame(tl).sort_values('entry').reset_index(drop=True)
                        v=f'{u}_k{k}_{vol}_x{x}_{ex}'; res[False].to_csv(f'{B}/results/c15/C15_ledger_{v}.csv',index=False)
                        r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C15_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
