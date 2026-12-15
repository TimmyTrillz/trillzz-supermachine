from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root.parent / "go-x20" / "work"))
import fetch_histdata

fetch_histdata.CACHE = root / "work/m21-ticks"
fetch_histdata.CACHE.mkdir(exist_ok=True)
jobs = [("AUDUSD", int(token[:4]), int(token[5:])) for token in sys.argv[1:]]
with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(fetch_histdata.fetch, jobs))
unavailable = [f"{y}-{m:02}" for symbol, y, m in jobs
               if not (fetch_histdata.CACHE / f"{symbol}_{y}{m:02}.zip").is_file()]
if unavailable:
    raise SystemExit("Missing tick months: " + ", ".join(unavailable))
