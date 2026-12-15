"""Audit original D2-02 selected signal days with prior-day ALFRED vintages. Pre-2025 only."""
from pathlib import Path
import pandas as pd,requests,hashlib,json,time,datetime,io
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent;P.joinpath('alfred_snapshots').mkdir(exist_ok=True)
base=pd.read_csv(P/'prior_d2'/'D2-02_base_trades.csv'); days=sorted(set(base.date))
tasks=[(sid,day) for day in days for sid in ('DGS2','DGS10')]
def fetch(arg):
 sid,ds=arg;d=pd.Timestamp(ds);v=d-pd.Timedelta(days=1);start=d-pd.Timedelta(days=12)
 if d>=pd.Timestamp('2025-01-01'):raise ValueError('protected')
 url=f'https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={sid}&vintage_date={v:%Y-%m-%d}&cosd={start:%Y-%m-%d}&coed={v:%Y-%m-%d}'
 path=P/'alfred_snapshots'/f'{sid}_{v:%Y%m%d}.csv'
 if not path.exists():
  try:
   time.sleep(.25);r=requests.get(url,timeout=12)
   if r.status_code!=200:return {'series':sid,'trade_day':ds,'status':'http_'+str(r.status_code),'url':url}
   data=r.content;header=data.splitlines()[0].decode();expected=f'observation_date,{sid}_{v:%Y%m%d}'
   if header!=expected:return {'series':sid,'trade_day':ds,'status':'bad_header','url':url,'header':header}
   path.write_bytes(data)
  except Exception as e:return {'series':sid,'trade_day':ds,'status':'error','reason':str(e),'url':url}
 return {'series':sid,'trade_day':ds,'status':'ok','vintage_date':str(v.date()),'url':url,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
with ThreadPoolExecutor(max_workers=2) as e:meta=list(e.map(fetch,tasks))
(P/'alfred_manifest.json').write_text(json.dumps({'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selected_events_only':True,'requests':meta},indent=2))
by={(x['series'],x['trade_day']):x for x in meta}; rows=[]
for _,row in base.iterrows():
 ds=row['date'];record={'trade_date':ds,'observation_date':row.macro_observation_date,'prior_observation_date':row.macro_previous_date,'original_feature':row.feature_value,'status':'ok'}; vals={}
 for sid in ('DGS2','DGS10'):
  m=by[(sid,ds)]
  if m['status']!='ok':record['status']='snapshot_unavailable';continue
  snap=pd.read_csv(P/'alfred_snapshots'/m['file']); col=snap.columns[1];snap[col]=pd.to_numeric(snap[col],errors='coerce');snap=snap.set_index('observation_date')
  try:
   vals[sid]=(float(snap.loc[row.macro_observation_date,col]),float(snap.loc[row.macro_previous_date,col]))
   if any(pd.isna(v) for v in vals[sid]):record['status']='observation_unavailable'
  except KeyError:record['status']='observation_unavailable'
 if record['status']=='ok':
  original=(P/'prior_d2'/'macro_data')
  matches=[]
  for sid in ('DGS2','DGS10'):
   now=pd.read_csv(original/f'{sid}.csv').set_index('observation_date');a,b=vals[sid];matches.extend([abs(a-float(now.loc[row.macro_observation_date,sid]))<1e-9,abs(b-float(now.loc[row.macro_previous_date,sid]))<1e-9])
  feature=(vals['DGS10'][0]-vals['DGS2'][0])-(vals['DGS10'][1]-vals['DGS2'][1]);record.update({'archived_feature':feature,'values_match_latest':all(matches),'threshold_retained':feature>=0.05,'feature_matches_recorded':abs(feature-row.feature_value)<1e-9})
 rows.append(record)
pd.DataFrame(rows).to_csv(P/'alfred_selected_event_audit.csv',index=False)
print('requests',len(meta),'ok',sum(x['status']=='ok' for x in meta),'failures',sum(x['status']!='ok' for x in meta));print(pd.DataFrame(rows).value_counts(['status','values_match_latest','threshold_retained'],dropna=False).to_string())
