"""TB-EXEC-004: reconcile the 7 frozen forward candidates with the EA v0.14 engine rules (paper only).
Replays each candidate's historical trade list (seen data, 2010/2018-2024) through the engine's entry rules and reports how
many signals the bot would take, delay (pending queue) or block, by reason. R of delayed trades is NOT repriced (flagged)."""
import sys, gzip, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared/risk_engine'); from exposure import ccy_exposure
R0='/mnt/project-files/strategy-research'
def blocked_time(t):
    h=t.hour; wd=t.weekday()
    if h>=20 or h<1: return 'rollover window'
    if wd>=5: return 'weekend'
    if wd==0 and h<4: return 'week-open block'
    if wd==4 and h>=19: return 'Friday cutoff'
    return None
def next_allowed(t,max_h=6):
    for k in range(1,max_h*4+1):
        u=t+pd.Timedelta(minutes=15*k)
        if blocked_time(u) is None: return u
    return None
def replay(T,risk=37.5,maxopen=4,ccy=75,openrisk=150,daily=160):
    T=T.sort_values('entry').reset_index(drop=True); ev=[]; out=[]
    openp={}; bal=5000.0; day=None; dsb=bal; closes=[]
    rows=[]
    for i,r in T.iterrows():
        e=r.entry; why=blocked_time(e); delayed=False
        if why:
            n=next_allowed(e)
            if n is None or n>=r.exit: rows.append((i,'blocked: '+why+' (pending expired)')); continue
            e=n; delayed=True
        # settle closes before e
        for k in [k for k,v in openp.items() if v['exit']<=e]:
            v=openp.pop(k); bal+=v['R']*risk
        d=e.normalize()
        if d!=day: day=d; dsb=bal
        if len(openp)>=maxopen: rows.append((i,'blocked: max open')); continue
        known=r.sym!='UNKNOWN'   # B's TRADES files carry no symbol: symbol and currency checks cannot be applied (lower bound on blocking)
        if known and any(v['sym']==r.sym for v in openp.values()): rows.append((i,'blocked: symbol already open')); continue
        if risk*(len(openp)+1)>openrisk: rows.append((i,'blocked: max open risk')); continue
        ex=ccy_exposure([(v['sym'],v['side'],risk) for v in openp.values()]+[(r.sym,int(r.side),risk)]) if known else {}
        if any(abs(x)>ccy+1e-9 for x in ex.values()): rows.append((i,'blocked: currency exposure')); continue
        if (dsb-bal)+risk*(len(openp)+1)>daily: rows.append((i,'blocked: daily guard')); continue
        openp[i]=dict(sym=r.sym,side=int(r.side),exit=r.exit,R=r.R); rows.append((i,'taken (delayed)' if delayed else 'taken'))
    s=pd.Series(dict(rows)); T['status']=T.index.map(s); return T
def load():
    C={}
    c=lambda f: pd.read_csv(f'{R0}/thread-c/results/{f}').rename(columns={'pair':'sym'})
    C['FWD-C12']=c('c12/C12_ledger_FX7_m2.5_any_follow_T3.csv'); C['FWD-C20']=c('c20/C20_ledger_FX7_k1.5_news_follow_T3.csv')
    C['FWD-C22']=c('c22/C22_ledger_US500_N60_contrarian_big.csv')
    for k,(f,v) in {'FWD-B23':('B23','R|FX18|k1.5|news_follow|H10|s2.5'),'FWD-B24':('B24','CB|C2|H10|s2.5'),'FWD-B22':('B22','N|CPI|d0.2|opp|60m')}.items():
        t=pd.read_csv(f'{R0}/higher-risk/results/reprice_v2/TRADES_{f}_base.csv.gz'); t=t[t.vid==v]
        symc=[x for x in t.columns if x in ('sym','pair','symbol')]
        t=t.rename(columns={'entry_t':'entry_time','exit_t':'exit'}); t['entry']=t.entry_time
        if not symc: t['sym']='UNKNOWN'
        else: t=t.rename(columns={symc[0]:'sym'})
        C[k]=t[['sym','entry','exit','side','R']]
    for k in C:
        C[k]=C[k][['sym','entry','exit','side','R']].copy(); C[k]['entry']=pd.to_datetime(C[k].entry); C[k]['exit']=pd.to_datetime(C[k].exit)
    return C
if __name__=='__main__':
    C=load(); rows=[]; allT=[]
    for k,T in C.items():
        T=replay(T); T['cand']=k; allT.append(T)
        tk=T[T.status.str.startswith('taken')]
        rows.append(dict(candidate=k,signals=len(T),years=f'{T.entry.dt.year.min()}-{T.entry.dt.year.max()}',taken=len(tk),
                         delayed=int((T.status=='taken (delayed)').sum()),**{f'blocked_{b}':int((T.status=='blocked: '+b).sum()) for b in ('max open','symbol already open','currency exposure','daily guard','max open risk')},
                         blocked_time=int(T.status.str.contains('pending expired').sum()),mean_R_all=T.R.mean(),mean_R_taken=tk.R.mean(),
                         syms=','.join(sorted(T.sym.astype(str).unique()))[:80]))
    R=pd.DataFrame(rows); R.to_csv(f'{R0}/thread-d/results/D5_FORWARD_RECONCILE.csv',index=False)
    pd.concat(allT).to_csv(f'{R0}/thread-d/results/D5_FORWARD_RECONCILE_trades.csv.gz',index=False)
    pd.set_option('display.width',300); print(R.drop(columns=['syms']).round(3).to_string()); print(R[['candidate','syms']].to_string())
