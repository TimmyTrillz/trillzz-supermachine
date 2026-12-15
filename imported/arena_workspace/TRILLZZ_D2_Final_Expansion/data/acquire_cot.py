from pathlib import Path
import requests,hashlib,io,zipfile,json,datetime,pandas as pd
P=Path(__file__).resolve().parent;meta=[];res=[]
for year in (2022,2023,2024):
 url=f'https://www.cftc.gov/files/dea/history/fut_fin_txt_{year}.zip';r=requests.get(url,timeout=30);r.raise_for_status();z=zipfile.ZipFile(io.BytesIO(r.content));names=z.namelist();assert len(names)==1
 x=pd.read_csv(io.BytesIO(z.read(names[0])),low_memory=False);x.columns=x.columns.str.strip();name='Market_and_Exchange_Names';d='Report_Date_as_YYYY-MM-DD'
 aud=x[x[name].str.startswith('AUSTRALIAN DOLLAR',na=False)].copy();print(year,len(aud),aud[name].unique());print([c for c in x.columns if 'Dealer' in c or 'Open_Interest' in c]);assert len(aud)>0
 assert aud[d].max()<=f'{year}-12-31';res.append(aud)
 meta.append({'url':url,'year':year,'archive_sha256':hashlib.sha256(r.content).hexdigest(),'downloaded_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive_member':names[0],'source_rows':len(x),'aud_rows':len(aud)})
all=pd.concat(res,ignore_index=True);all.to_csv(P/'cot_aud_2022_2024.csv',index=False);meta.append({'extracted_sha256':hashlib.sha256((P/'cot_aud_2022_2024.csv').read_bytes()).hexdigest(),'status':'complete','warning':'CFTC weekly reports as revised; exact publication dates/holiday delays unverified'})
(P/'cot_manifest.json').write_text(json.dumps(meta,indent=2))
