"""Resume D2-02 full point-in-time rebuild. Stops on access denial; no protected prices."""
from pathlib import Path
import sys,json,hashlib,time,argparse,datetime,io
import pandas as pd,requests
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P/'engine'))
import execution_d1 as eng
from run_d2 import lagged
eng.ROOT=P/'data';S=P/'data/alfred_snapshots';S.mkdir(exist_ok=True)

def load_snapshot(sid,day,fetch=False):
 d=pd.Timestamp(day);v=d-pd.Timedelta(days=1);start=d-pd.Timedelta(days=12);path=S/f'{sid}_{v:%Y%m%d}.csv';url=f'https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={sid}&vintage_date={v:%Y-%m-%d}&cosd={start:%Y-%m-%d}&coed={v:%Y-%m-%d}'
 if not path.exists():
  if not fetch:return None,'not_cached'
  time.sleep(0.8);r=requests.get(url,timeout=15)
  if r.status_code in (403,429):raise PermissionError(f'HTTP {r.status_code} from {url}; stopped, no bypass')
  r.raise_for_status();path.write_bytes(r.content)
 x=pd.read_csv(path);expected=f'{sid}_{v:%Y%m%d}'
 if list(x.columns)!=['observation_date',expected]:raise ValueError('wrong vintage header '+str(path))
 x['observation_date']=pd.to_datetime(x.observation_date);x[expected]=pd.to_numeric(x[expected],errors='coerce');x=x.dropna().set_index('observation_date').rename(columns={expected:sid});
 if len(x) and x.index.max()>v:raise ValueError('future observation')
 return x,hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fetch',action='store_true',help='attempt missing public ALFRED only; stop on 403/429');args=ap.parse_args();aud=eng.load('AUDUSD');_,atr=eng.day_history(aud);eligible=[x for x in sorted(set(aud.index.date)) if x.year in (2023,2024) and x.weekday()<5 and eng.prev_weekday(x) in atr];rows=[];stop=None
 for day in eligible:
  values={};hashes={};missing=[]
  for sid in ('DGS2','DGS10'):
   try:x,h=load_snapshot(sid,day,args.fetch)
   except (PermissionError,requests.RequestException) as ex:stop=str(ex);missing.append(sid);break
   if x is None:missing.append(sid)
   else:values[sid]=x;hashes[sid]=h
  row={'trade_date':str(day),'as_of_vintage':str((pd.Timestamp(day)-pd.Timedelta(days=1)).date()),'status':'SNAPSHOT_MISSING','signal':None,'obs':None,'prior':None,'feature':None,'hashes':str(hashes)}
  if not missing:
   pair=values['DGS2'].join(values['DGS10'],how='inner').sort_index();w=lagged(pair,day)
   if w is None:row['status']='NO_ELIGIBLE_PAIR'
   else:
    cur,old,t,pt=w;z=(cur.DGS10-cur.DGS2)-(old.DGS10-old.DGS2);row.update({'status':'EVALUATED','signal':bool(z>=.05),'obs':str(t.date()),'prior':str(pt.date()),'feature':float(z)})
  rows.append(row)
  if stop:break
 out=pd.DataFrame(rows);P.joinpath('outputs/causal').mkdir(exist_ok=True);out.to_csv(P/'outputs/causal/day_stream_partial.csv',index=False)
 info={'eligible_total_days':len(eligible),'days_examined':len(rows),'days_with_evaluated_or_no_eligible_pair':int(out.status.isin(['EVALUATED','NO_ELIGIBLE_PAIR']).sum()),'days_missing_or_not_examined':len(eligible)-int(out.status.isin(['EVALUATED','NO_ELIGIBLE_PAIR']).sum()),'evaluated_signal_days':int(out.signal.eq(True).sum()),'full_stream_rebuilt':len(rows)==len(eligible) and bool(out.status.isin(['EVALUATED','NO_ELIGIBLE_PAIR']).all()),'stop_reason':stop,'interpretation':'partial selected-event snapshots are NOT representative, cannot be used as a complete historical P&L; day-level vintage does not prove intraday publication.'}
 if info['full_stream_rebuilt']:
  for mode,spread,slip in [('base',1.5*eng.PIP,.1*eng.PIP),('stress',3*eng.PIP,.2*eng.PIP)]:
   events=[]
   for row in out[out.signal.eq(True)].itertuples():
    day=pd.Timestamp(row.trade_date);prev=eng.prev_weekday(day.date());events.append({'branch':'D2-02_CAUSAL_REBUILD','date':row.trade_date,'entry_time':day+pd.Timedelta(hours=10),'end_time':day+pd.Timedelta(hours=18),'side':-1,'atr':atr[prev],'feature_value':row.feature,'cluster_date':row.obs})
   trades=pd.DataFrame([eng.simulate_signal(e,aud,spread,slip) for e in events]);trades.to_csv(P/'outputs/causal'/f'{mode}_trades.csv',index=False)
  info['full_rebuild_trade_files_written']=True
 (P/'outputs/causal/status.json').write_text(json.dumps(info,indent=2));print(json.dumps(info,indent=2))
if __name__=='__main__':main()
