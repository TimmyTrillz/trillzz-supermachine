"""Forward shadow dashboard (Search A, TB-EXEC-004 central orchestrator). NO ORDERS: reads the three forward runners' ledgers.
Usage: python dashboard.py --data <MT5 export dir with SYMBOL_M15_FWD.csv> --ledgers <dir with FORWARD_*.csv> --out <FORWARD_DASHBOARD.md>
Per trade: signal time, executable entry, exit, expected costs from fx_costs v3 (spread / slippage / commission / stop extra / signed
swap, each labelled), observed spread at entry (M15 bar-minimum spread = broker-proxy floor; tick spread when tick files exist),
estimated vs observed execution difference (observed = n/a: shadow, no fills), gross and net R, MAE / MFE in R from M15 bars.
Per candidate: closed/open, blocked signals, after-cost expectancy with 95% CI, cumulative R, divergence vs 2018-24 baseline.
Four objectives kept separate: long-run profitability, challenge completion, funded survival, payout within 14 days."""
import os, sys, argparse, numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','costs')); sys.path.insert(0,os.path.join(H,'..'))
import fx_costs as F
CANDS=['FWD-AFX1','FWD-B23','FWD-B24','FWD-B22','FWD-C12','FWD-C20','FWD-C22']
ENGINE={'FWD-AFX1':'forward.py (daily)','FWD-B23':'forward_b.py','FWD-B24':'forward_b.py','FWD-B22':'forward_b.py','FWD-C12':'forward_m15.py','FWD-C20':'forward_m15.py','FWD-C22':'forward_m15.py'}
def to_utc(st):   # MT5 server time (EET/EEST: UTC+2, +3 in US DST) -> UTC, same rule as forward_m15
    sys.path.insert(0,H); import forward_m15; return forward_m15.to_utc(st)
def load_m15(d):
    M={}
    if not d or not os.path.isdir(d): return M
    for f in os.listdir(d):
        if f.endswith('_M15_FWD.csv'):
            x=pd.read_csv(os.path.join(d,f)); x.index=pd.DatetimeIndex(to_utc(pd.to_datetime(x.server_time,format='%Y.%m.%d %H:%M')).values); M[f.split('_')[0]]=x
    return M
def read(p,cols):
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=cols)
def infer_sym(r,M):
    if isinstance(r.sym,str) and r.sym: return r.sym,False
    best=None
    for s,m in M.items():
        if s=='US500' or r.entry not in m.index: continue
        d=abs(m.loc[r.entry,'open']-r.entry_px)/r.entry_px
        if best is None or d<best[0]: best=(d,s)
    return (best[1],True) if best and best[0]<0.002 else ('?',True)
def enrich(L,M):
    out=[]
    for r in L.itertuples():
        sym,inf=infer_sym(r,M); d=dict(candidate=r.candidate,sym=sym,sym_inferred=inf,signal_t=getattr(r,'signal',r.entry),entry_t=r.entry,exit_t=r.exit,
               side=int(r.side),status=getattr(r,'status','closed' if pd.notna(r.R) else 'open'),net_R=r.R)
        if sym in F.PAIRS:
            p=F.pip(sym); sd=r.stop_d; d['stop_pips']=sd/p if pd.notna(sd) else np.nan
            ex=r.exit if pd.notna(r.exit) else r.entry
            b=F.cost_breakdown(sym,r.entry,ex,tier='base',side=int(r.side),stop_exit=(d['status']=='stop'))
            for k in ('spread_pips','spread_source','slippage_pips','commission_pips','stop_extra_pips','swap_pips','total_pips','conv_source'): d['exp_'+k]=b[k]
            d['exp_exec_diff_pips']=b['slippage_pips']; d['obs_exec_diff_pips']=np.nan          # shadow: no fills to observe
            m=M.get(sym)
            if m is not None and r.entry in m.index: d['obs_spread_pips_barmin']=m.loc[r.entry,'spread_points']/10.0
            if pd.notna(sd) and pd.notna(r.entry_px) and pd.notna(r.exit_px):
                d['gross_R']=int(r.side)*(r.exit_px-r.entry_px)/sd
                if m is not None and pd.notna(r.exit):
                    w=m[(m.index>=r.entry)&(m.index<=r.exit)]
                    if len(w):
                        lo,hi=w.low.min(),w.high.max()
                        d['mae_R']=((lo-r.entry_px) if r.side>0 else (r.entry_px-hi))/sd; d['mfe_R']=((hi-r.entry_px) if r.side>0 else (r.entry_px-lo))/sd
        out.append(d)
    return pd.DataFrame(out)
def ci(x):
    n=len(x)
    if n<2: return (np.nan,np.nan,np.nan)
    m=x.mean(); se=x.std()/np.sqrt(n); return m,m-1.96*se,m+1.96*se
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data',default=None); ap.add_argument('--ledgers',default=H); ap.add_argument('--out',default='/mnt/project-files/chatgpt-share/FORWARD_DASHBOARD.md')
    ap.add_argument('--start',default='2026-12-14'); a=ap.parse_args(); start=pd.Timestamp(a.start)
    assert start>=pd.Timestamp('2026-12-14'), 'scoring before 2026-12-14 is the sealed holdout'
    M=load_m15(a.data); cols=['candidate','sym','entry','exit','side','R','entry_px','exit_px','stop_d']
    Ls=[read(os.path.join(a.ledgers,f),cols) for f in ('FORWARD_LEDGER.csv','FORWARD_B_LEDGER.csv','FORWARD_M15_LEDGER.csv')]
    L=pd.concat([x for x in Ls if len(x)],ignore_index=True) if any(len(x) for x in Ls) else pd.DataFrame(columns=cols)
    for c in ('entry','exit','signal'):
        if c in L: L[c]=pd.to_datetime(L[c])
    L=L[L.entry>=start] if len(L) else L
    Bk=pd.concat([read(os.path.join(a.ledgers,f),['candidate','sym','signal','reason']) for f in ('FORWARD_BLOCKED.csv','FORWARD_B_BLOCKED.csv','FORWARD_M15_BLOCKED.csv')],ignore_index=True)
    if len(Bk): Bk['signal']=pd.to_datetime(Bk.signal); Bk=Bk[Bk.signal>=start]
    E=enrich(L,M) if len(L) else pd.DataFrame(columns=['candidate','net_R','status'])
    E.to_csv(os.path.join(os.path.dirname(a.out),'FORWARD_DASHBOARD_TRADES.csv'),index=False)
    BL=pd.read_csv(os.path.join(H,'FORWARD_BASELINES.csv')).set_index('candidate')
    data_to=max([m.index.max() for m in M.values()],default=None)
    now=pd.Timestamp.now('UTC').strftime('%Y-%m-%d %H:%M UTC')
    o=[f'# Forward shadow dashboard (NO ORDERS, research only)','',f'Generated {now}. Forward window starts {start.date()}; data to {data_to if data_to is not None else "n/a (no export yet)"}.',
       'ALL 7 ARE WATCH-ONLY (2026-12-15, TB-EXEC-005/006 audits): no challenge or capital use. B22/B23/B24 rest on 3-5 news dates (Search B + Search A audits); C22 fails 2013-17; C12/C20/CVM date-level t < 1.2. Shadow observations, NOT validated strategies. Cost model fx_costs v3 base tier; spreads = MetaQuotes-Demo broker proxy, not FundedNext.',
       f'Cost source: {F.SOURCE} ({"tick-measured p50/p90" if F.SOURCE=="ticks" else "estimated: public raw-spread survey + M15 bar-minimum hour widening"}).','',
       '## 1. Long-run profitability (after-cost expectancy)','',
       '| Candidate | Engine | Closed | Open | Blocked | Mean net R | 95% CI | Cum R | Mean gross R | Mean exp. cost (pips) | Baseline 2018-24 mean R (n) | Divergence z | Gate (>=30, mean>0, t>=1.5) |',
       '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for c in CANDS:
        x=E[(E.candidate==c)&(E.status!='open')] if len(E) else E; op=int(((E.candidate==c)&(E.status=='open')).sum()) if len(E) else 0
        nb=int((Bk.candidate==c).sum()) if len(Bk) else 0; n=len(x); m,lo,hi=ci(x.net_R.astype(float)) if n else (np.nan,)*3
        b=BL.loc[c]; z=(m-b.mean_R)/(b.sd_R/np.sqrt(n)) if n>=2 else np.nan; t=m/(x.net_R.std()/np.sqrt(n)) if n>=2 and x.net_R.std()>0 else np.nan
        gate='met' if n>=30 and m>0 and t>=1.5 else f'{n}/30 trades'
        g=x['gross_R'].mean() if n and 'gross_R' in x else np.nan; ec=x['exp_total_pips'].mean() if n and 'exp_total_pips' in x else np.nan
        f=lambda v,k=3: '' if pd.isna(v) else f'{v:+.{k}f}'
        o.append(f'| {c} | {ENGINE[c]} | {n} | {op} | {nb} | {f(m)} | {"" if pd.isna(lo) else f"{lo:+.2f} .. {hi:+.2f}"} | {f(x.net_R.sum() if n else np.nan,2)} | {f(g)} | {"" if pd.isna(ec) else f"{ec:.2f}"} | {b.mean_R:+.3f} ({int(b.n)}) | {f(z,2)} | {gate} |')
    o+=['','Baseline = same rule on seen 2018-24 data (lane costs; B at fx_costs v2 base). Divergence z = (forward mean - baseline mean) / (baseline sd / sqrt(forward n)).',
        'FWD-C22 counts each of its 6 legs as a trade (one correlated bet per week), so its t-stat overstates independence.','',
        '## 2. Challenge completion (Stellar Lite $5K, P1 +$400, P2 +$200)','',
        'Not scored until a candidate has >= 30 closed forward trades AND meets the gate; then shared/challenge_sim.py V4 (strict, exempt, maintenance inactivity) runs on the forward ledger. Historical V4 scores: shared/NEARMISS_CHALLENGE_SCORES_V4.csv.','',
        '## 3. Funded survival','','Not scored (no candidate has passed the gate). Will use challenge_sim funded phase: breach odds of $200 daily / $4,600 static floor over 90 days.','',
        '## 4. Payout within 14 days','','Historical: 0% for every candidate on every reward option (first reward needs funded trading days the streams cannot supply in 14 days). Forward: not applicable until a funded phase exists.','',
        '## Blocked signals','']
    if len(Bk): o+=['| Candidate | Symbol | Signal | Reason |','|---|---|---|---|']+[f'| {r.candidate} | {r.sym} | {r.signal} | {r.reason} |' for r in Bk.tail(50).itertuples()]
    else: o.append('None in the forward window.')
    o+=['','## Trades (latest 50)','']
    if len(E):
        k=['candidate','sym','signal_t','entry_t','exit_t','side','status','stop_pips','exp_spread_pips','exp_spread_source','obs_spread_pips_barmin','exp_slippage_pips','obs_exec_diff_pips','exp_commission_pips','exp_swap_pips','gross_R','net_R','mae_R','mfe_R']
        k=[c for c in k if c in E.columns]; T=E[k].tail(50)
        o+=['| '+' | '.join(k)+' |','|'+'---|'*len(k)]+['| '+' | '.join('' if pd.isna(v) else (f'{v:.2f}' if isinstance(v,float) else str(v)) for v in row)+' |' for row in T.itertuples(index=False)]
        o.append(''); o.append('Full per-trade file: FORWARD_DASHBOARD_TRADES.csv (same folder). obs_exec_diff = n/a (shadow, no fills). obs_spread_pips_barmin = MT5 M15 bar MINIMUM spread (floor, broker proxy).')
    else: o.append('No forward trades yet (forward bars start 2026-12-14; first runner pass after the Tuesday 15 Dec export).')
    open(a.out,'w').write('\n'.join(o)+'\n'); print('\n'.join(o[:20]))
if __name__=='__main__': main()
