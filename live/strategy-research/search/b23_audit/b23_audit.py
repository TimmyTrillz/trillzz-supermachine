"""TB-EXEC-005 B23 audit, checks A0-A5 + A7 (A6 raw rebuild in b23_rebuild.py). Seen data 2010-24 only."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/search/b23_audit'); import b23_core as b
F=b.F; OUT='/mnt/project-files/strategy-research/search/b23_audit/'
def st(x):
    x=pd.Series(x,dtype=float); n=len(x)
    if n<2: return dict(n=n,sumR=x.sum(),meanR=x.mean() if n else np.nan,t=np.nan,PF=np.nan)
    pf=x[x>0].sum()/-x[x<0].sum() if (x<0).any() else np.inf
    return dict(n=n,sumR=x.sum(),meanR=x.mean(),t=x.mean()/x.std()*np.sqrt(n),PF=pf)
def per(df,col='R'):
    r={}
    for nm,lo,hi in (('D_2010_17','2010','2018'),('V_2018_24','2018','2025'),('ALL','2010','2025')):
        x=df[(df.entry_t>=lo)&(df.entry_t<hi)][col]; r.update({f'{nm}_{k}':v for k,v in st(x).items()})
    return r
def ev_t(df,col='R'):
    g=df.groupby('event_date')[col].sum(); n=len(g); return n,g.mean(),g.mean()/g.std()*np.sqrt(n)
rows=[]; L=[]
base=pd.read_pickle('/home/claude/b23_base.pkl')
def log(check,trial,df,col='R',note=''):
    r=dict(check=check,trial=trial,**per(df,col)); V=df[df.entry_t>='2018']; nev,mev,tev=ev_t(V,col); r.update(V_events=nev,V_event_meanR=mev,V_event_t=tev,note=note); rows.append(r)
# A0
log('A0','reproduction (frozen)',base,note='ChatGPT: D 83 / +6.955 / PF 1.458; V 98 / +18.117 / PF 2.067')
# A1 clustering
V=base[base.entry_t>='2018'].copy(); g=V.groupby('event_date').R.agg(['sum','count']).sort_values('sum',ascending=False)
cal=b.cal.copy(); evtype=cal.groupby('date').event.agg(lambda x:'+'.join(sorted(set(x))))
A1=dict(events_V=len(g),legs_per_event_mean=g['count'].mean(),legs_per_event_max=int(g['count'].max()),
        top5_share=g['sum'].head(5).sum()/g['sum'].sum(),share_2022_23=V[V.entry_t.dt.year.isin([2022,2023])].R.sum()/V.R.sum(),
        winners_held_ge14d=int(((V.R>0)&((V.exit_t-V.entry_t)>=pd.Timedelta(days=14))).sum()),winners=int((V.R>0).sum()))
loyo={y:V[V.entry_t.dt.year!=y].R.mean() for y in range(2018,2025)}
yr=base.groupby(base.entry_t.dt.year).R.agg(['count','sum']).round(3)
by_ev=V.groupby(V.event_date.map(evtype)).R.agg(['count','sum','mean']).round(3)
# A2 point-in-time
REL={'NFP':(8,30),'CPI':(8,30),'FOMC':(14,0)}
def et_to_utc(d,h,m):   # US Eastern -> UTC with US DST (2nd Sun Mar - 1st Sun Nov)
    y=d.year; mar=pd.Timestamp(y,3,1); dst0=mar+pd.Timedelta(days=(6-mar.weekday())%7+7); nov=pd.Timestamp(y,11,1); dst1=nov+pd.Timedelta(days=(6-nov.weekday())%7)
    return d+pd.Timedelta(hours=h+(4 if dst0<=d<dst1 else 5),minutes=m)
chk=[]
for r in base.itertuples():
    evs=cal[cal.date==r.event_date]
    for e in evs.itertuples():
        h,m=REL[e.event]; rel=et_to_utc(r.event_date,h,m); close=r.event_date+pd.Timedelta(hours=21)
        if e.event=='FOMC' and r.event_date<pd.Timestamp('2013-01-01'): rel=et_to_utc(r.event_date,14,15)   # 2:15 pm ET until 2012
        chk.append(dict(event_date=r.event_date,event=e.event,release_utc=rel,before_close=rel<close,scheduled='scheduled' in e.source or e.event!='FOMC'))
chk=pd.DataFrame(chk).drop_duplicates(['event_date','event'])
unsched=[d for d in ['2020-03-03','2020-03-15','2008-01-22','2010-05-09'] if pd.Timestamp(d) in b.usd_ev]
bad=set(chk[~chk.before_close].event_date)
log('A2','drop events released after 21:00 UTC close',base[~base.event_date.isin(bad)],note=f'{len(bad)} event dates fail; unscheduled FOMC dates in calendar: {unsched}')
# weekday/holiday check: events on a date whose MT5 daily bar is missing would map to nothing; Good Friday NFP releases
gf=[d for d in chk.event_date.unique() if pd.Timestamp(d).weekday()==4 and (pd.Timestamp(d)+pd.Timedelta(days=2)).strftime('%m-%d') in ()]
# A3 signed swap
p=b.data.pip
def swapR(df,tier):
    out=[]
    for r in df.itertuples():
        upu=1000.0 if r.sym.endswith('USD') else 1000.0/r.entry
        sp=F.swap_pips(r.sym,r.entry_t,r.exit_t,int(r.side),tier,price=r.entry)        # positive = cost, pips
        out.append(-sp*p(r.sym)*upu)
    return np.array(out)
for tier in ('base','stress'):
    d=base.copy(); new=swapR(d,tier); d['R_sw']=d.u*(d.pnl_u-d.swap_u+new)/b.B; d['swapR_old']=d.u*d.swap_u/b.B; d['swapR_new']=d.u*new/b.B
    log('A3',f'signed rate swap ({tier} markup)',d,'R_sw',note=f'mean swap R old {d.swapR_old.mean():+.4f} new {d.swapR_new.mean():+.4f}; V new {d[d.entry_t>="2018"].swapR_new.mean():+.4f}')
    if tier=='base': swap_detail=d.groupby('sym')[['swapR_old','swapR_new']].mean().round(4)
# A4 delays
for hrs in (3,7,13,25):
    d=b.trades(entry_off=pd.Timedelta(hours=hrs)); log('A4',f'entry {hrs:02d}:00 UTC' if hrs<24 else 'entry next day 01:00',d)
# A5 overlap
conc=[]
for t in base.entry_t: conc.append(((base.entry_t<=t)&(base.exit_t>t)).sum())
base['open_at_entry']=conc
for cap in (1,2,3):
    keep=[]; busy=[]
    for r in base.sort_values(['entry_t','sym']).itertuples():
        busy=[x for x in busy if x>r.entry_t]
        if len(busy)<cap: keep.append(r.Index); busy.append(r.exit_t)
    log('A5',f'max {cap} open (first come, alphabetical ties)',base.loc[keep])
d=base.copy(); legs=d.groupby('event_date').sym.transform('count'); d['R_ev']=d.R/legs
log('A5','one risk unit per event (legs share $37.50)',d,'R_ev')
# A7 neighbourhood: B's batch-23 ledger at fx_costs base
nb=pd.read_csv('/mnt/project-files/strategy-research/higher-risk/results/reprice_v2/LEDGER_B23_base_base.csv')
nb=nb[nb.vid.str.contains('news_follow')][['vid','nD','mRD','tD','nV','mRV','tV']].round(3)
R=pd.DataFrame(rows); R.round(4).to_csv(OUT+'B23_AUDIT_TRIALS.csv',index=False)
with open(OUT+'B23_AUDIT_DETAIL.txt','w') as f:
    f.write(f'A1 {A1}\nleave-one-year-out V mean R {loyo}\n\nby year\n{yr}\n\nV by event type\n{by_ev}\n\nV top events\n{g.head(10)}\n\n')
    f.write(f'A2 release-time check: {len(chk)} event-dates, all before 21:00 UTC close: {chk.before_close.all()}; failing {sorted(bad)}\n')
    f.write(f'A3 swap by symbol (mean R per trade)\n{swap_detail}\n\nA5 open positions at entry: mean {base.open_at_entry.mean():.2f}, max {base.open_at_entry.max()}\n\n')
    f.write(f'A7 news_follow neighbourhood (B batch 23, fx_costs base)\n{nb.to_string()}\n')
print(R[['check','trial','D_2010_17_n','D_2010_17_meanR','V_2018_24_n','V_2018_24_sumR','V_2018_24_meanR','V_2018_24_t','V_event_t','note']].round(3).to_string())
print(open(OUT+'B23_AUDIT_DETAIL.txt').read())
