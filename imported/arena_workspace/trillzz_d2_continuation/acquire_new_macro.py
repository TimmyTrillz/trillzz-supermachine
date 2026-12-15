from pathlib import Path
import requests,datetime,json,hashlib,csv,io,time
p=Path(__file__).resolve().parent/'new_macro';p.mkdir(exist_ok=True);meta=[]
for sid in ('PCOPPUSDM','ICSA'):
 url=f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2022-01-01&coed=2024-12-31'
 try:
  r=requests.get(url,timeout=20);r.raise_for_status();reader=csv.reader(io.StringIO(r.text));header=next(reader);rows=[x for x in reader if x]
  if any(x[0]>'2024-12-31' for x in rows):raise ValueError('unexpected post-2024 data; not stored')
  path=p/f'{sid}.csv'
  with path.open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
  meta.append({'series':sid,'url':url,'rows':len(rows),'first':rows[0][0] if rows else None,'last':rows[-1][0] if rows else None,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'status':'OK','retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'vintage':'current'})
 except Exception as e:meta.append({'series':sid,'url':url,'status':'failed','reason':str(e)})
 time.sleep(.2)
(p/'manifest.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
