"""Build point-in-time weekly signals for C25 (MOF) and C26 (SNB). z indexed by entry time."""
import pandas as pd, numpy as np, io, re, os
D=os.path.dirname(os.path.abspath(__file__))+'/../data/flows'
def num(x):
    x=str(x).replace(',','').strip(); return float(x) if x not in ('','nan','-') else np.nan
def zsc(s):
    m=s.rolling(52,min_periods=26).mean().shift(1); sd=s.rolling(52,min_periods=26).std().shift(1); return (s-m)/sd
def mof():
    raw=open(f'{D}/mof_week.csv','rb').read().decode('shift_jis',errors='replace')
    rows=[]
    for line in pd.read_csv(io.StringIO(raw),header=None,dtype=str).itertuples(index=False):
        p=str(line[0]); m=re.match(r'\s*(\d{4})．\s*(\d+)．\s*(\d+)\s*〜\s*(?:(\d{4})．)?\s*(\d+)．\s*(\d+)',p)
        if not m: continue
        y,m1,d1=map(int,m.groups()[:3]); y2=m.group(4); m2,d2=int(m.group(5)),int(m.group(6))
        st=pd.Timestamp(y,m1,d1); en=pd.Timestamp(int(y2) if y2 else y+(1 if m2<m1 else 0),m2,d2)
        rows.append(dict(start=st,end=en,out_sub=num(line[7]),in_sub=num(line[18])))
    W=pd.DataFrame(rows).set_index('end').sort_index()
    assert (W.index.to_series().diff().dropna()==pd.Timedelta(days=7)).mean()>0.99
    assert (W.index.weekday==5).all(), 'week end not Saturday'
    W['S']=W.out_sub-W.in_sub; W['z']=zsc(W.S)
    W=W[W.index<='2024-12-28']; entry=W.index+pd.Timedelta(days=9,hours=7)
    return pd.Series(W.z.values,index=entry), W
def snb():
    d=pd.read_csv(f'{D}/snb_snbgwdchfsgw_data_en.csv',sep=';',skiprows=3); d=d[d.D0=='TG'].dropna(subset=['Value'])
    s=d.set_index(pd.to_datetime(d.Date)).Value.astype(float).sort_index(); s=s[s.index<='2024-12-31']
    assert (s.index.weekday==4).all(), 'not Fridays'
    dS=s.diff(); dS[s.index.to_series().diff()!=pd.Timedelta(days=7)]=np.nan
    z=zsc(dS); z[(z.index>='2011-09-06')&(z.index<='2015-01-23')]=np.nan
    entry=z.index+pd.Timedelta(days=4,hours=7)
    return pd.Series(z.values,index=entry), pd.DataFrame({'TG':s,'dS':dS,'z':z})
if __name__=='__main__':
    a,W=mof(); print(W.head(3)); print(W.tail(3)); print('MOF weeks',len(W),'z valid',a.notna().sum(),'|z|>=1',(a.abs()>=1).sum())
    b,S=snb(); print(S.dropna().head(3)); print('SNB weeks',len(S),'z valid',b.notna().sum(),'|z|>=1',(b.abs()>=1).sum(), 'first valid',b.dropna().index[0])
