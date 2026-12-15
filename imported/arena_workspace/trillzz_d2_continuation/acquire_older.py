from pathlib import Path
import requests,csv,io,json,hashlib,datetime,time
P=Path(__file__).resolve().parent/'older_data';P.mkdir(exist_ok=True);items=[]
for sid in ('DEXUSAL','DGS2','DGS10','SP500'):
 url=f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2017-12-01&coed=2022-12-31'
 try:
  time.sleep(.2);r=requests.get(url,timeout=20);r.raise_for_status();reader=csv.reader(io.StringIO(r.text));header=next(reader);rows=[];bad=0
  for row in reader:
   if not row:continue
   if row[0]>'2022-12-31':bad+=1;continue
   if row[0]>='2017-12-01':rows.append(row)
  if bad:raise ValueError(f'{bad} post-2022 rows; quarantined')
  p=P/f'{sid}_2017_2022.csv'
  with p.open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
  items.append({'series':sid,'url':url,'first':rows[0][0] if rows else None,'last':rows[-1][0] if rows else None,'row_count':len(rows),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'OK','vintage':'current historical snapshot, not point-in-time','retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 except Exception as e:items.append({'series':sid,'url':url,'status':'FAILED','reason':str(e)})
(P/'manifest.json').write_text(json.dumps(items,indent=2));print(json.dumps(items,indent=2))
