import functools
import sys
from concurrent.futures import ThreadPoolExecutor
import fetch_histdata as f
cohorts = {"confirm": [(2026,m) for m in (2,3,4)], "fix": [(2025,m) for m in range(7,13)]}
with ThreadPoolExecutor(3) as pool:
    list(pool.map(f.fetch,[("EURUSD",y,m) for cohort in sys.argv[1:] for y,m in cohorts[cohort]]))
