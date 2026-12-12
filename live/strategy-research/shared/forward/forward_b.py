"""Forward shadow runner for Search B's frozen FX near-misses (AMENDMENT_6 appendix B), by running B's OWN scripts (fx23, fx24, fx22)
unchanged on forward M15 data, with costs patched to shared fx_costs base (as B's reprice_v2/rp.py). NO ORDERS.
Forward mode: data dir = TRZ_FwdBarsExport output (SYMBOL_M15_FWD.csv + CALENDAR_HIGH.csv with actual/previous); calendars are
rebuilt from the MT5 calendar into B's file formats. Only trades with entry >= --start (>= 2026-12-14) are reported.
Parity mode (--parity): runs on pre-2025 history with B's original calendars, for comparison with B's TRADES_* files."""
import sys, os, re, argparse, tempfile, numpy as np, pandas as pd
HR='/mnt/project-files/strategy-research/higher-risk/code'; sys.path.insert(0,HR); sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs')
import fx_costs as F
FROZEN={'FWD-B23':('fx23.py','R|FX18|k1.5|news_follow|H10|s2.5'),'FWD-B24':('fx24.py','CB|C2|H10|s2.5'),'FWD-B22':('fx22.py','N|CPI|d0.2|opp|60m')}
def to_utc_server(st):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import forward_m15 as W; return W.to_utc(st)
def build_calendars(data_dir, tmp):
    c=pd.read_csv(os.path.join(data_dir,'CALENDAR_HIGH.csv')); c['utc']=to_utc_server(pd.to_datetime(c.server_time,format='%Y.%m.%d %H:%M'))
    c['ny_date']=c.utc.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    us=c[c.currency=='USD']; rows=[]
    for pat,ev in ((r'non.?farm payrolls','NFP'),(r'^cpi (m/m|y/y)$|consumer price index','CPI'),(r'fed(eral)? (funds )?(interest )?rate decision|fomc','FOMC')):
        x=us[us.event_name.str.lower().str.contains(pat,regex=True)]
        rows+= [dict(date=d.date(),event=ev) for d in sorted(set(x.ny_date))]
    pd.DataFrame(rows).to_csv(os.path.join(tmp,'US_EVENT_CALENDAR.csv'),index=False)
    BANK={'EUR':('ECB',r'deposit facility rate'),'GBP':('BoE',r'interest rate decision|bank rate'),'JPY':('BoJ',r'interest rate decision'),
          'AUD':('RBA',r'interest rate decision|cash rate'),'CAD':('BoC',r'interest rate decision'),'CHF':('SNB',r'interest rate decision'),'NZD':('RBNZ',r'interest rate decision')}
    rc=[]; md=[]
    for cur,(bank,pat) in BANK.items():
        x=c[(c.currency==cur)&c.event_name.str.lower().str.contains(pat,regex=True)]
        for r in x.itertuples():
            d=r.utc.normalize().date(); md.append(dict(bank=bank,date=d,type='meeting'))
            if pd.notna(r.actual) and pd.notna(r.previous): rc.append(dict(bank=bank,decision_date=d,instrument='deposit_rate' if bank=='ECB' else 'policy_rate',old_rate=r.previous,new_rate=r.actual))
    os.makedirs(os.path.join(tmp,'cb'),exist_ok=True)
    pd.DataFrame(rc,columns=['bank','decision_date','instrument','old_rate','new_rate']).to_csv(os.path.join(tmp,'cb','cb_rate_changes.csv'),index=False)
    pd.DataFrame(md,columns=['bank','date','type']).to_csv(os.path.join(tmp,'cb','cb_meeting_dates.csv'),index=False)
    return os.path.join(tmp,'US_EVENT_CALENDAR.csv'), os.path.join(tmp,'cb')+'/'
def patch_costs(tier='base'):
    import data, sim
    for s in list(data.TABLE_PIPS):
        if s in F.SPREAD[tier]: data.TABLE_PIPS[s]=F.SPREAD[tier][s]
    _s=sim.CostModel.slip; _f=sim.CostModel.fixed_usd
    def slip(self, stop): return (F.SLIP_SIDE[tier]+(F.STOP_EXTRA[tier] if stop else 0.0))*data.pip(self.sym) if self.sym in F.SPREAD[tier] else _s(self,stop)
    def fixed(self, price, spr): return np.full_like(price, F.COMM_USD_RT[tier]/100.0) if self.sym in F.SPREAD[tier] else _f(self,price,spr)
    sim.CostModel.slip=slip; sim.CostModel.fixed_usd=fixed
def run(data_dir, start, parity=False, out=None):
    import data, run_search
    tmp=tempfile.mkdtemp(prefix='fwdb_'); os.makedirs(tmp+'/out',exist_ok=True); os.makedirs(tmp+'/cache',exist_ok=True)
    if not parity:
        assert start>=pd.Timestamp('2026-12-14'), 'scoring before 2026-12-14 is the sealed holdout'
        data.D=data_dir.rstrip('/')+'/'; data.D2=data.D; data.D3=data.D
        uscal,cbdir=build_calendars(data_dir,tmp); run_search.VE=pd.Timestamp('2100-01-01')
    else:
        uscal='/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv'; cbdir='/mnt/project-files/strategy-research/data/cb_rates_20261212/'
    data.CACHE=tmp+'/cache/'; patch_costs('base'); rows=[]; blocked=[]
    _ev=run_search.evaluate
    def evaluate(fam, df, B=50.0):            # dashboard: same result, plus stop/exit/cost columns and size-blocked signals
        df=df.reset_index(drop=True); res,keep=_ev(fam,df,B)
        if keep is not None and len(df):
            for c in ('exit','stop_d','fixed_u','swap_u'):
                if c in df.columns: keep[c]=df.loc[keep.index,c].values
            keep.attrs['blocked']=df[np.floor(B/df.risk_u.values+1e-9)==0][['entry_t']+(['sym'] if 'sym' in df.columns else [])].copy()
        return res,keep
    run_search.evaluate=evaluate
    for name,(script,vid) in FROZEN.items():
        src=open(os.path.join(HR,script)).read()
        src=src.replace("/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv",uscal).replace("/mnt/project-files/strategy-research/data/cb_rates_20261212/",cbdir)
        src=src.replace("f'out/",f"f'{tmp}/out/").replace("print(pd.DataFrame(rows)","(pd.DataFrame(rows)")
        src=src.replace("stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'","stress = False").replace("tag = sys.argv[1] if len(sys.argv) > 1 else 'base'","tag = 'base'")
        src=src.replace("delay = len(sys.argv) > 1 and sys.argv[1] == 'delay'","delay = False")
        ns={'__name__':'fwd_b'}; exec(compile(src,script,'exec'),ns)
        k=ns['T'].get(vid)
        if k is None or len(k)==0: continue
        bl=k.attrs.get('blocked'); k=k.copy(); k['entry_t']=pd.to_datetime(k.entry_t)
        if bl is not None and len(bl):
            bl=bl.copy(); bl['entry_t']=pd.to_datetime(bl.entry_t); bl=bl if parity else bl[bl.entry_t>=start]
            blocked+=[dict(candidate=name,sym=getattr(b,'sym',''),signal=b.entry_t,reason='size: 0.01-lot stop risk > $37.50') for b in bl.itertuples()]
        if not parity: k=k[k.entry_t>=start]
        for r in k.itertuples(): rows.append(dict(candidate=name,vid=vid,sym=getattr(r,'sym',''),entry=r.entry_t,exit=r.exit_t,side=r.side,R=r.R,
                                       entry_px=getattr(r,'entry',np.nan),exit_px=getattr(r,'exit',np.nan),stop_d=getattr(r,'stop_d',np.nan),
                                       cost_px=np.nan))
    L=pd.DataFrame(rows,columns=['candidate','vid','sym','entry','exit','side','R','entry_px','exit_px','stop_d','cost_px'])
    if out:
        L.to_csv(os.path.join(out,'FORWARD_B_LEDGER.csv' if not parity else 'PARITY_B_LEDGER.csv'),index=False)
        pd.DataFrame(blocked,columns=['candidate','sym','signal','reason']).to_csv(os.path.join(out,'FORWARD_B_BLOCKED.csv' if not parity else 'PARITY_B_BLOCKED.csv'),index=False)
    return L
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('--start',default='2026-12-14'); ap.add_argument('--out',default=os.path.dirname(os.path.abspath(__file__))); ap.add_argument('--parity',action='store_true')
    a=ap.parse_args(); L=run(a.data,pd.Timestamp(a.start),a.parity,a.out)
    for k in FROZEN:
        x=L[L.candidate==k]; n=len(x); mu=x.R.mean() if n else float('nan'); t=mu/x.R.std()*np.sqrt(n) if n>1 else float('nan')
        print(f'- {k} {FROZEN[k][1]} (shadow, not validated): n {n}, mean R {mu:.3f}, t {t:.2f}')
