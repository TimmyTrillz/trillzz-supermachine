"""Free FX bars from Dukascopy's public datafeed (BID M1 candles) -> forward-runner files. Search A, 2026-12-19. READ ONLY, no orders.
Writes, per symbol, OUT/SYMBOL_M15_FWD.csv in the TRZ_FwdBarsExport format (server_time = EET/EEST like MetaQuotes-Demo,
'%Y.%m.%d %H:%M', bar OPEN time) and OUT/daily/SYMBOL.csv (date,open,high,low,close,volume; day = server day, i.e. 21/22 UTC close,
weekdays only) for forward.py. Also writes OUT/MANIFEST.csv with sha256.
Usage: python fetch_dukascopy.py OUT [--from 2025-01-01] [--to YESTERDAY_UTC]
Format (Dukascopy .bi5 = LZMA): 24-byte big-endian records: uint32 sec-from-day-start(UTC), int32 open, close, low, high (points), float32 vol.
Month in the URL is 0-based. Points: 1e3 for JPY quotes, else 1e5."""
import sys, os, lzma, struct, hashlib, argparse, datetime as dt, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, numpy as np
SYMS="US500 EURUSD GBPUSD USDJPY AUDUSD NZDUSD USDCAD USDCHF EURGBP EURJPY GBPJPY AUDJPY EURCHF EURAUD GBPCHF CADJPY CHFJPY NZDJPY AUDNZD".split()
URL="https://datafeed.dukascopy.com/datafeed/{s}/{y:04d}/{m:02d}/{d:02d}/BID_candles_min_1.bi5"
ALIAS={'US500':('USA500IDXUSD',1e3)}               # MT5 name -> (Dukascopy instrument, point divisor); verify by 2024 parity
def get(s,day,tries=4):
    ds,div=ALIAS.get(s,(s,1e3 if s.endswith('JPY') else 1e5))
    u=URL.format(s=ds,y=day.year,m=day.month-1,d=day.day)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r: b=r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2*(k+1))
        except Exception: time.sleep(2*(k+1))
    else: raise RuntimeError(f'failed {u}')
    if not b: return None
    raw=lzma.decompress(b); n=len(raw)//24
    a=np.array(list(struct.iter_unpack('>Iiiiif',raw[:n*24])),dtype=float)
    t=pd.Timestamp(day)+pd.to_timedelta(a[:,0],unit='s')
    d=pd.DataFrame({'open':a[:,1]/div,'close':a[:,2]/div,'low':a[:,3]/div,'high':a[:,4]/div,'vol':a[:,5]},index=t)
    return d[d.vol>0]                                   # zero-volume minutes are flat fillers
def last_sunday(y,m):
    d=pd.Timestamp(y,m,31); return d-pd.Timedelta(days=(d.weekday()+1)%7)
def utc_to_server(ix):
    off=np.full(len(ix),2)
    for y in range(ix.year.min(),ix.year.max()+1):
        a=last_sunday(y,3)+pd.Timedelta(hours=1); b=last_sunday(y,10)+pd.Timedelta(hours=1); off[(ix>=a)&(ix<b)]=3
    return ix+pd.to_timedelta(off,unit='h')
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--from',dest='f',default='2025-01-01')
    ap.add_argument('--to',default=str((dt.datetime.utcnow()-dt.timedelta(days=1)).date())); ap.add_argument('--syms',default=','.join(SYMS))
    a=ap.parse_args(); os.makedirs(os.path.join(a.out,'daily'),exist_ok=True)
    days=[d for d in pd.date_range(a.f,a.to,freq='D')]; man=[]
    for s in a.syms.split(','):
        with ThreadPoolExecutor(8) as ex: parts=[p for p in ex.map(lambda d:get(s,d),days) if p is not None and len(p)]
        m1=pd.concat(parts).sort_index(); m1=m1[~m1.index.duplicated()]
        bad=((m1.high<m1[['open','close']].max(axis=1))|(m1.low>m1[['open','close']].min(axis=1))).sum()
        m15=m1.resample('15min',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last','vol':'sum'}).dropna()
        sv=utc_to_server(m15.index)
        o=pd.DataFrame({'server_time':sv.strftime('%Y.%m.%d %H:%M'),'open':m15.open.values,'high':m15.high.values,'low':m15.low.values,
                        'close':m15.close.values,'tick_volume':m15.vol.round().astype(int).values,'spread_points':0,'real_volume':0})
        f15=os.path.join(a.out,f'{s}_M15_FWD.csv'); o.to_csv(f15,index=False)
        g=m15.groupby(sv.normalize()); dd=pd.DataFrame({'open':g.open.first(),'high':g.high.max(),'low':g.low.min(),'close':g.close.last(),'volume':g.vol.sum()})
        dd=dd[dd.index.weekday<5]; dd.index=dd.index.strftime('%Y-%m-%d'); dd.index.name='date'
        fd=os.path.join(a.out,'daily',f'{s}.csv'); dd.to_csv(fd)
        for f,k in ((f15,'M15'),(fd,'D1')):
            x=pd.read_csv(f); man.append(dict(symbol=s,tf=k,rows=len(x),first=x.iloc[0,0],last=x.iloc[-1,0],m1_bad_ohlc=int(bad),sha256=sha(f)))
        print(man[-2]); print(man[-1])
    pd.DataFrame(man).to_csv(os.path.join(a.out,'MANIFEST.csv'),index=False)
if __name__=='__main__': main()
