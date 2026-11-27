"""CFTC Traders in Financial Futures (futures only) loader for the 7 currency futures, read straight from the hashed zips in
external_data/raw/cftc_tff/zips. Leveraged-money category only. Refuses report dates after 2024-12-31."""
import csv
import glob
import io
import math
import os
import zipfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ZIPS = os.path.join(ROOT, "external_data", "raw", "cftc_tff", "zips")
CODES = {"099741": "EUR", "096742": "GBP", "097741": "JPY", "092741": "CHF", "090741": "CAD", "232741": "AUD", "112741": "NZD"}
ORDER = ["AUD", "NZD", "EUR", "GBP", "JPY", "CHF", "CAD"]
PAIR = {"EUR": "EURUSD", "GBP": "GBPUSD", "AUD": "AUDUSD", "NZD": "NZDUSD", "JPY": "USDJPY", "CHF": "USDCHF", "CAD": "USDCAD"}
USD_BASE_CCY = {"JPY", "CHF", "CAD"}
LOOKBACK = 156


def load_crowding():
    """{ccy: {report_date: x}} with x = (lev long - lev short) / open interest."""
    out = {c: {} for c in CODES.values()}
    for f in sorted(glob.glob(os.path.join(ZIPS, "*.zip"))):
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():
                for r in csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin-1")):
                    c = CODES.get(r["CFTC_Contract_Market_Code"].strip())
                    if not c:
                        continue
                    s = r["As_of_Date_In_Form_YYMMDD"].strip()
                    d = date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6]))
                    if d > date(2024, 12, 31):
                        raise SystemExit("COT row after 2024-12-31: refusing")
                    oi = float(r["Open_Interest_All"])
                    if oi > 0:
                        out[c][d] = (float(r["Lev_Money_Positions_Long_All"]) - float(r["Lev_Money_Positions_Short_All"])) / oi
    return out


def zscores(series):
    """{date: z} using the trailing LOOKBACK reports including the current one."""
    ds = sorted(series)
    z = {}
    for i in range(LOOKBACK - 1, len(ds)):
        w = [series[d] for d in ds[i - LOOKBACK + 1:i + 1]]
        mu = sum(w) / LOOKBACK
        sd = math.sqrt(sum((x - mu) ** 2 for x in w) / (LOOKBACK - 1))
        if sd > 0:
            z[ds[i]] = (series[ds[i]] - mu) / sd
    return z


def weekly_picks(z_by_ccy, zmin=1.0, top=3):
    """{report_date: [(ccy, pair, pair_dir)]}: top-|z| currencies with |z| >= zmin, traded AGAINST the crowd."""
    dates = sorted(set().union(*(set(v) for v in z_by_ccy.values())))
    picks = {}
    for d in dates:
        cand = [(abs(z_by_ccy[c][d]), ORDER.index(c), c, z_by_ccy[c][d]) for c in ORDER if d in z_by_ccy[c] and abs(z_by_ccy[c][d]) >= zmin]
        cand.sort(key=lambda t: (-t[0], t[1]))
        sel = []
        for _, _, c, zz in cand[:top]:
            ccy_dir = -1 if zz > 0 else 1                     # fade the crowd: +1 = buy the currency
            pair_dir = -ccy_dir if c in USD_BASE_CCY else ccy_dir
            sel.append((c, PAIR[c], pair_dir))
        picks[d] = sel
    return picks
