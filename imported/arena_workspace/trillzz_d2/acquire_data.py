from pathlib import Path
import requests,hashlib,datetime,json,csv,io
P=Path(__file__).resolve().parent/'macro_data'; P.mkdir(exist_ok=True)
series=['DGS2','DGS10','SP500','VIXCLS','VXVCLS','T10YIE','BAMLH0A0HYM2']
metadata=[]
for sid in series:
 url=f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2022-01-01&coed=2024-12-31'
 try:
  r=requests.get(url,timeout=25);r.raise_for_status()
  rows=csv.reader(io.StringIO(r.text));header=next(rows);kept=[header];beyond=0
  for row in rows:
   if not row:continue
   date=row[0]
   if date>'2024-12-31':beyond+=1;continue
   if date>='2022-01-01':kept.append(row)
  if beyond: raise ValueError(f'Endpoint returned {beyond} post-bound rows; not stored, dataset quarantined')
  with open(P/f'{sid}.csv','w',newline='') as f:csv.writer(f).writerows(kept)
  sha=hashlib.sha256((P/f'{sid}.csv').read_bytes()).hexdigest()
  metadata.append({'series':sid,'url':url,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rows':len(kept)-1,'first_date':kept[1][0] if len(kept)>1 else None,'last_date':kept[-1][0] if len(kept)>1 else None,'sha256':sha,'status':'retrieved','vintage':'latest available, not point-in-time'})
 except Exception as e:metadata.append({'series':sid,'url':url,'status':'FAILED','reason':str(e)})
(P/'provenance.json').write_text(json.dumps(metadata,indent=2))
for x in metadata: print(x)
