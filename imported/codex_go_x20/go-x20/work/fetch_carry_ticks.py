from concurrent.futures import ThreadPoolExecutor
import fetch_histdata as f
jobs=[(s,2026,m) for m in range(1,11) for s in ('AUDJPY','GBPJPY','USDJPY')]
with ThreadPoolExecutor(5) as pool:
    list(pool.map(f.fetch,jobs))
missing=[f'{s}_{y}{m:02}.zip' for s,y,m in jobs if not (f.CACHE/f'{s}_{y}{m:02}.zip').exists()]
if missing: raise SystemExit(f'Missing archives: {missing}')
