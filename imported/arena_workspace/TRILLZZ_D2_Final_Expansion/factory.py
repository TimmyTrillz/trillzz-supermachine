"""TRILLZZ single-load, preregistered experiment factory. No network, holdout or trading."""
from pathlib import Path
import sys,json,hashlib,argparse
import pandas as pd,numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'engine'))
import execution_d1 as engine
from run_d2 import lagged,summarize
engine.ROOT=P/'data'
PIP=engine.PIP
KNOWN={'D2-01':'front_end_treasury','D2-02':'curve_steepening','D2-03':'equity_selloff_risk','D2-04':'implied_term_structure','D2-05':'inflation_breakeven','D2-06':'post_london_fix','D2-07':'copper_terms','D2-08':'us_initial_claims','A1':'previous_day_reversal','D1-B':'cross_pair_lag','D1-C':'weekend_gap','D1-F':'friday_week_reversal','S011':'pre_fomc','S013':'month_end_fix','S007':'aud_nzd_spread'}
KNOWN.update({'D2-09':'us_real_yield','D2-10':'corporate_credit_distress','D2-11':'bls_post_news_diffusion','D2-12':'dealer_cot_inventory','D2-13':'equity_variance_premium','D2-14':'auction_pre_news_pressure','D2-15':'treasury_auction_demand_surprise','D2-16':'crude_oil_import_cost'})
HANDLERS={'real_yield','credit','news','cot','variance','auction_pre_news','auction_demand','oil_import','funding_stress'}

def check_candidates(candidates,allow_registered=False):
 ids=set();families=set(KNOWN.values());accepted=[];rejected=[]
 for c in candidates:
  reason=None
  registered=allow_registered and KNOWN.get(c.get('id'))==c.get('family')
  if c.get('id') in ids or (c.get('id') in KNOWN and not registered):reason='duplicate_id'
  elif c.get('family') in families and not registered:reason='duplicate_family'
  elif c.get('handler') not in HANDLERS:reason='unsupported_or_unvetted_handler'
  elif not c.get('opportunities_per_year_prior') or not c.get('event_clusters_prior') or not c.get('prior_commercial_note'):reason='missing_pretest_economic_rationale'
  if reason:rejected.append({'id':c.get('id'),'reason':reason});continue
  ids.add(c['id']);families.add(c['family']);accepted.append(c)
 return accepted,rejected

def read_series(s):
 p=P/'engine'/'macro_data'/f'{s}.csv';df=pd.read_csv(p,parse_dates=['observation_date']);df[s]=pd.to_numeric(df[s],errors='coerce');df=df.dropna().set_index('observation_date')[[s]]
 if len(df) and (df.index.max()>pd.Timestamp('2024-12-31') or df.index.has_duplicates or not df.index.is_monotonic_increasing):raise ValueError('macro malformed or protected data')
 return df

def broker_from_eastern(day,hh,mm=0):
 t=pd.Timestamp(f'{day} {hh:02d}:{mm:02d}',tz='America/New_York');return t.tz_convert('Europe/London').tz_localize(None)+pd.Timedelta(hours=2)

def macro_signal(src,day,kind):
 w=lagged(src,day)
 if w is None:return None
 cur,old,ct,pt=w
 if kind=='real_yield':
  val=(cur.DGS10-cur.T10YIE)-(old.DGS10-old.T10YIE);side=-1 if val>=.05 else (1 if val<=-.05 else 0)
 elif kind=='credit':
  val=cur.BAMLH0A0HYM2-old.BAMLH0A0HYM2;side=-1 if val>=.10 else 0
 elif kind=='funding_stress':
  val=cur.SOFR-cur.DFF;side=-1 if val>=.10 else 0
 elif kind=='oil_import':
  val=cur.WTI/old.WTI-1;side=-1 if val>=.03 else (1 if val<=-.03 else 0)
 elif kind=='variance':
  val=float(cur.variance_premium);side=1 if val>=100 else 0
 else:raise ValueError(kind)
 return {'side':side,'feature_value':float(val),'cluster_date':str(ct.date()),'prior_observation_date':str(pt.date())}

def cot_signal(cot,day):
 d=pd.Timestamp(day);allowed=cot.loc[cot.index<=d-pd.Timedelta(days=8)]
 if len(allowed)<2:return None
 t,pt=allowed.index[-1],allowed.index[-2]
 if (d-t).days>12 or not 5<=(t-pt).days<=9:return None
 a,b=allowed.iloc[-1],allowed.iloc[-2];oi=a.Open_Interest_All
 if oi<=0:return None
 val=((a.Dealer_Positions_Long_All-a.Dealer_Positions_Short_All)-(b.Dealer_Positions_Long_All-b.Dealer_Positions_Short_All))/oi
 return {'side':1 if val>=.05 else (-1 if val<=-.05 else 0),'feature_value':float(val),'cluster_date':str(t.date()),'prior_observation_date':str(pt.date())}

def news_signal(aud,day,atr):
 a=broker_from_eastern(day,8,30); times=pd.date_range(a,periods=2,freq='15min')
 if not times.isin(aud.index).all():return None
 val=float(aud.loc[times[-1],'close_bid']-aud.loc[times[0],'open_bid']);side=(1 if val>=.15*atr else -1 if val<=-.15*atr else 0)
 return {'side':side,'feature_value':val,'cluster_date':str(day),'prior_observation_date':''}

def prepare_auction_demand(raw):
 if any(x['auction_date']>'2024-12-31' or x['auction_date']<'2022-01-01' for x in raw):raise ValueError('auction demand outside allowed window')
 q=pd.DataFrame(raw);q=q[q.security_type.isin(['Note','Bond']) & q.security_term.isin(['2-Year','3-Year','5-Year','7-Year','10-Year','20-Year','30-Year'])].copy();q['btc']=pd.to_numeric(q.bid_to_cover_ratio,errors='coerce');q=q[q.btc>0].copy();q=q[~q.duplicated('auction_date',keep=False)].sort_values('auction_date');q['past6']=q.groupby('security_term').btc.transform(lambda x:x.shift(1).rolling(6,min_periods=6).mean());q['difference']=q.btc-q.past6
 return {x.auction_date:{'difference':float(x.difference),'term':x.security_term} for x in q.itertuples() if pd.notna(x.difference)}

def load_all(candidates):
 aud=engine.load('AUDUSD');_,atr=engine.day_history(aud)
 needed={x for c in candidates for x in c['data'] if x not in ('cot','bls_events','auctions','auction_demand')}
 macro={x:read_series(x) for x in needed};real=None;v=None
 funding=macro['SOFR'].join(macro['DFF'],how='inner') if {'SOFR','DFF'}<=needed else None
 if {'DGS10','T10YIE'}<=needed:real=macro['DGS10'].join(macro['T10YIE'],how='inner')
 if {'SP500','VIXCLS'}<=needed:
  v=macro['SP500'].join(macro['VIXCLS'],how='inner');v['variance_premium']=v.VIXCLS**2-252*100**2*np.log(v.SP500/v.SP500.shift(1)).pow(2).rolling(22,min_periods=22).mean()
  time=pd.Series(v.index,index=v.index);v.loc[(time-time.shift(22)).dt.days>45,'variance_premium']=np.nan;v=v.dropna()
 cot=pd.read_csv(P/'data/cot_aud_2022_2024.csv',parse_dates=['Report_Date_as_YYYY-MM-DD']).sort_values('Report_Date_as_YYYY-MM-DD').set_index('Report_Date_as_YYYY-MM-DD')
 if cot.index.max()>pd.Timestamp('2024-12-31') or cot.index.has_duplicates:raise ValueError('COT protected or duplicate')
 cal=pd.read_csv(P/'data/bls_events.csv',parse_dates=['date']).sort_values('date');
 if cal.date.max()>pd.Timestamp('2024-12-31') or cal.date.duplicated().any():raise ValueError('calendar bad')
 mapping={str(x.date.date()):x.event for x in cal.itertuples()}
 auctions=json.loads((P/'data/auctions_raw.json').read_text())['data'] if (P/'data/auctions_raw.json').exists() else []
 if any(x['auction_date']>'2024-12-31' or x['auction_date']<'2022-12-30' for x in auctions):raise ValueError('auction data outside allowed window')
 auction_dates={x['auction_date'] for x in auctions if x['security_type'] in ('Note','Bond') and x.get('announcemt_date') and x['announcemt_date']<=x['auction_date']}
 demand={}
 dp=P/'data/auction_demand.json'
 if dp.exists():
  raw=json.loads(dp.read_text())['data']
  demand=prepare_auction_demand(raw)
 weekday=aud[aud.index.dayofweek<5]; perday=weekday.groupby(weekday.index.date).size();missing_within_weekday=int((96-perday.clip(upper=96)).sum());gapdays=int((perday<96).sum())
 cat={'price':{'weekday_dates_observed':len(perday),'weekday_dates_under_96_bars':gapdays,'weekday_missing_vs_full_96_grid':missing_within_weekday,'missing_grid_warning':'includes holidays and session boundaries, not all unexpected gaps','symbol':'AUDUSD','first':str(aud.index.min()),'last':str(aud.index.max()),'rows':len(aud),'fields':list(aud.columns),'timezone':'broker naive, assumed London+2','frequency':'15min, gaps present','bid_only':True},'macro':{k:{'first':str(x.index.min().date()),'last':str(x.index.max().date()),'nonmissing':len(x),'vintage':'latest, not point-in-time'} for k,x in macro.items()},'cot':{'first':str(cot.index.min().date()),'last':str(cot.index.max().date()),'nonmissing':len(cot),'frequency':'weekly positions; assumed availability lag'},'calendar':{'rows':len(cal),'first':str(cal.date.min().date()),'last':str(cal.date.max().date()),'time':'08:30 ET','vintage':'retrospective official calendar'}}
 return aud,atr,{'real_yield':real,'credit':macro.get('BAMLH0A0HYM2'),'funding_stress':funding,'oil_import':macro.get('WTI'),'variance':v,'cot':cot,'news':mapping,'auction_pre_news':auction_dates,'auction_demand':demand},cat

def build(candidates,aud,atr,inputs):
 events={c['id']:[] for c in candidates};missing={c['id']:{'no_atr':0,'no_feature':0,'no_trigger':0} for c in candidates}
 dates=sorted(set(aud.index.date))
 for day in dates:
  if day.year not in (2023,2024) or day.weekday()>=5:continue
  prev=engine.prev_weekday(day);dt=pd.Timestamp(day)
  for c in candidates:
   k,h=c['id'],c['handler']
   if h in ('news','auction_pre_news') and str(day) not in inputs['news']:continue
   if h=='auction_demand' and str(day) not in inputs[h]:continue
   if h=='auction_pre_news' and str((dt-pd.Timedelta(days=1)).date()) not in inputs[h]:continue
   if prev not in atr:missing[k]['no_atr']+=1;continue
   if h=='news':v=news_signal(aud,day,atr[prev]);entry=broker_from_eastern(day,9);end=broker_from_eastern(day,11)
   elif h=='auction_pre_news':v={'side':1,'feature_value':1.,'cluster_date':str(day),'prior_observation_date':str((dt-pd.Timedelta(days=1)).date())};entry=broker_from_eastern(day,6,30);end=broker_from_eastern(day,8,15)
   elif h=='auction_demand':
    z=inputs[h][str(day)];value=z['difference'];v={'side':1 if value>=.2 else -1 if value<=-.2 else 0,'feature_value':value,'cluster_date':str(day),'prior_observation_date':'prior_six_'+z['term']};entry=broker_from_eastern(day,13,30);end=broker_from_eastern(day,15,30)
   elif h=='cot':v=cot_signal(inputs[h],day);entry=dt+pd.Timedelta(hours=10);end=dt+pd.Timedelta(hours=18)
   else:v=macro_signal(inputs[h],day,h);entry=dt+pd.Timedelta(hours=10);end=dt+pd.Timedelta(hours=18)
   if v is None:missing[k]['no_feature']+=1;continue
   if not v['side']:missing[k]['no_trigger']+=1;continue
   events[k].append({'branch':k,'date':str(day),'entry_time':entry,'end_time':end,'atr':atr[prev], 'event_type':inputs['news'][str(day)] if h in ('news','auction_pre_news') else h,**v})
 return events,missing

def cluster_ci(df):
 d=df[df.status=='completed']
 if len(d)==0:return None
 grouped=d.groupby('cluster_date').net_usd.agg(['sum','count']);n=len(grouped)
 if n<10:return None
 rng=np.random.default_rng(8721);idx=rng.integers(0,n,(10000,n));a=grouped.to_numpy()[idx].sum(axis=1);return [round(float(x),5) for x in np.quantile(a[:,0]/a[:,1],[.025,.975])]

def evaluate(candidates,events,missing,aud,outdir,spec,batch):
 outdir.mkdir(parents=True,exist_ok=True);ledger=[];monthly=[];details={}
 for c in candidates:
  k=c['id'];es=events[k];modes={}
  for mode,spread,slip in [('base',1.5*PIP,.1*PIP),('stress',3*PIP,.2*PIP)]:
   rows=[engine.simulate_signal(e,aud,spread,slip) for e in es];d=pd.DataFrame(rows)
   if d.empty:d=pd.DataFrame(columns=['date','status','net_usd','exit_reason','nominal_stop_risk_usd','cluster_date'])
   d.to_csv(outdir/f'{k}_{mode}_trades.csv',index=False);r=summarize(d);complete=d[d.status=='completed'];n=len(complete);clusters=complete.cluster_date.nunique() if n else 0
   groups=complete.groupby('cluster_date').net_usd.sum().sort_values(ascending=False) if n else pd.Series(dtype=float)
   r.update({'distinct_event_dates':int(clusters),'event_cluster_bootstrap_95_mean_per_trade':cluster_ci(d),'top_3_event_net_usd':round(float(groups.head(3).sum()),4),'signal_input_missing':missing[k]['no_feature'],'fixed_round_trip_cost_proxy_usd':.24 if mode=='base' else .41,'fixed_path_gross_edge_proxy_usd':round(r['mean_usd']+(.24 if mode=='base' else .41),4) if n else None,'gross_proxy_warning':'not actual gross; target fills and triggers vary with cost model','monthly_dollars_includes_zero_trade_months':True})
   modes[mode]=r
   for mo,v in r['monthly'].items():monthly.append({'id':k,'scenario':mode,'month':mo,'net_usd':v})
  b,s=modes['base'],modes['stress'];n=b['trades']
  if not n:decision='INCONCLUSIVE_NO_COMPLETED_TRADES'
  elif b['net_usd']<=0 or s['net_usd']<=0:decision='REJECT_DEV'
  elif n<40 or b['distinct_event_dates']<20 or min(b['yearly'][y]['trades'] for y in ('2023','2024'))<15 or min(b['yearly'][y]['net_usd'] for y in ('2023','2024'))<=0 or b['censored'] or b['missing_entry'] or b['daily_mean_block_bootstrap_ci'][0]<=0:decision='INCONCLUSIVE'
  else:decision='PRELIMINARY_RESEARCH_ONLY'
  ledger.append({'id':k,'mechanism':c['name'],'family':c['family'],'completed':True,'decision':decision,'signals':len(es),'completed_trades':n,'distinct_source_or_event_dates':b['distinct_event_dates'],'base_net':b['net_usd'],'stress_net':s['net_usd'],'base_mean':b['mean_usd'],'mean_R':b['mean_nominal_R'],'base_pf':b['profit_factor'],'stress_pf':s['profit_factor'],'trades_per_month':b['avg_trades_month'],'base_closed_dd':b['max_closed_equity_dd_usd'],'floating_dd':'unknown','censored':b['censored'],'missing_entry':b['missing_entry'],'base_2023':b['yearly']['2023']['net_usd'],'base_2024':b['yearly']['2024']['net_usd'],'base_dollars_per_month_sample':round(b['net_usd']/24,4),'event_cluster_ci':b['event_cluster_bootstrap_95_mean_per_trade'],'five_day_daily_ci':b['daily_mean_block_bootstrap_ci'],'top_3_cluster_net':b['top_3_event_net_usd'],'missing_feature':missing[k]['no_feature']})
  details[k]=modes
 pd.DataFrame(ledger).to_csv(outdir/'ledger.csv',index=False);pd.DataFrame(monthly).to_csv(outdir/'monthly.csv',index=False)
 (outdir/'results.json').write_text(json.dumps({'spec_sha256':hashlib.sha256((P/spec).read_bytes()).hexdigest(),'candidates_sha256':hashlib.sha256((P/batch).read_bytes()).hexdigest(),'ledger':ledger,'details':details,'exclusions':missing},indent=2))
 return ledger

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--reproduce',action='store_true',help='explicitly allow exact registered IDs/families to reproduce prior results');ap.add_argument('--batch',default='candidates/batch_01.json');ap.add_argument('--spec',default='01_FROZEN_BATCH.md');ap.add_argument('--outdir',default='outputs/batch_01');args=ap.parse_args();locks=json.loads((P/'frozen_manifest.json').read_text());lock=locks.get(args.batch)
 if lock is None or lock['spec']!=args.spec:raise SystemExit('batch/spec is not frozen in manifest')
 if hashlib.sha256((P/args.batch).read_bytes()).hexdigest()!=lock['candidate_sha256'] or hashlib.sha256((P/args.spec).read_bytes()).hexdigest()!=lock['spec_sha256']:raise SystemExit('frozen file hash mismatch')
 cs=json.loads((P/args.batch).read_text());accepted,rejected=check_candidates(cs,allow_registered=args.reproduce)
 if rejected: print('PRE-REJECTED:',rejected)
 if not accepted:raise SystemExit('no eligible frozen candidates')
 deps={'cot':P/'data/cot_aud_2022_2024.csv','bls_events':P/'data/bls_events.csv','auctions':P/'data/auctions_raw.json','auction_demand':P/'data/auction_demand.json'}
 blocked=[];ready=[]
 for c in accepted:
  missing=[d for d in c['data'] if not (deps[d] if d in deps else P/'engine'/'macro_data'/f'{d}.csv').exists()]
  if missing:blocked.append({'id':c['id'],'status':'BLOCKED_MISSING_DATA','missing':missing})
  else:ready.append(c)
 if blocked:
  print('BLOCKED, NOT COMPLETED:',blocked)
  if args.reproduce:raise SystemExit('reproduction requires all original candidate inputs; existing outputs not overwritten')
 accepted=ready
 if not accepted:raise SystemExit('no candidates with available inputs')
 outdir=P/args.outdir;outdir.mkdir(parents=True,exist_ok=True);aud,atr,inputs,cat=load_all(accepted);(outdir/'dataset_catalog.json').write_text(json.dumps(cat,indent=2));events,missing=build(accepted,aud,atr,inputs);ledger=evaluate(accepted,events,missing,aud,outdir,args.spec,args.batch)
 print(json.dumps({'pre_rejected':rejected,'ledger':ledger},indent=2))
if __name__=='__main__':main()
