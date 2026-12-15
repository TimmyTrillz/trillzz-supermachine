from concurrent.futures import ThreadPoolExecutor
import fetch_histdata as f
from carry_cache import prepare

pairs=('AUDJPY','GBPJPY')
months=[(2025,m) for m in (10,11,12)]
with ThreadPoolExecutor(4) as pool:
    list(pool.map(f.fetch,[(s,y,m) for s in pairs for y,m in months]))
    list(pool.map(lambda s: prepare(s,months),pairs))
