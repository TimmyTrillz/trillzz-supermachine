from pathlib import Path
import pandas as pd, hashlib, json, csv
root=Path('/home/user/uploads'); out=[]
inv=json.loads((root/'00_FILE_INVENTORY.json').read_text(encoding='utf-8-sig'))
print('inventory type',type(inv).__name__)
for sym in ('AUDUSD','EURUSD','GBPUSD','NZDUSD'):
 files=sorted(root.glob(f'OPUS_CLEAN_BASELINE*{sym}*PART_*.csv'))
 print('\n',sym,'files',len(files))
 dfs=[]
 for p in files:
  df=pd.read_csv(p, parse_dates=['broker_time'],date_format='%Y.%m.%d %H:%M:%S'); dfs.append(df)
  print(p.name[-19:],len(df),df.broker_time.min(),df.broker_time.max())
 d=pd.concat(dfs,ignore_index=True); t=d.broker_time; gap=t.diff(); bad=(d.high_bid < d[['open_bid','close_bid','low_bid']].max(axis=1)) | (d.low_bid > d[['open_bid','close_bid','high_bid']].min(axis=1)) | (d[['open_bid','high_bid','low_bid','close_bid']]<=0).any(axis=1)
 summary={'symbol':sym,'rows':len(d),'first':str(t.min()),'last':str(t.max()),'duplicates':int(t.duplicated().sum()),'nonascending':int((gap<=pd.Timedelta(0)).sum()),'off_quarter_hour':int(((t.dt.minute%15!=0)|(t.dt.second!=0)).sum()),'invalid_ohlc':int(bad.sum()),'gaps_over_15min':int((gap>pd.Timedelta(minutes=15)).sum()),'gaps_over_3h_weekdays':int(((gap>pd.Timedelta(hours=3))&(t.dt.dayofweek<5)&(t.dt.dayofweek>0)).sum()),'years':d.groupby(t.dt.year).size().to_dict(),'part_headers_identical':len({p.open('rb').readline() for p in files})==1}
 print(summary);out.append(summary)
(Path('/home/user/trillzz_lab/data_audit_results.json')).write_text(json.dumps(out,indent=2))
