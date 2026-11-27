"""Point-in-time audit of the policy-rate dataset for the carry study (no FX returns used).

Compares the change dates in outputs/v9/RATE_CHANGE_EVENTS.csv with official decision histories transcribed from the
central banks' own pages (read 2026-11-20 by a web-fetch helper; URLs below), classifies each series' dating
convention (announcement day vs effective day), and measures how many changes the preregistered disclosure lag
(3 business days before each month-end observation) defers. Writes outputs/v10/PIT_AUDIT.json and PIT_AUDIT_EVENTS.csv.
"""
import csv
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

OUT = os.path.join(ROOT, "outputs", "v10")
# --- official lists (dates as printed on the official pages) ---
FED_OPENMARKET = """2000-02-02 2000-03-21 2000-05-16 2001-01-03 2001-01-31 2001-03-20 2001-04-18 2001-05-15 2001-06-27 2001-08-21
2001-09-17 2001-10-02 2001-11-06 2001-12-11 2002-11-06 2003-06-25 2004-06-30 2004-08-10 2004-09-21 2004-11-10 2004-12-14 2005-02-02
2005-03-22 2005-05-03 2005-06-30 2005-08-09 2005-09-20 2005-11-01 2005-12-13 2006-01-31 2006-03-28 2006-05-10 2006-06-29 2007-09-18
2007-10-31 2007-12-11 2008-01-22 2008-01-30 2008-03-18 2008-04-30 2008-10-08 2008-10-29 2008-12-16 2015-12-17 2016-12-15 2017-03-16
2017-06-15 2017-12-14 2018-03-22 2018-06-14 2018-09-27 2018-12-20 2019-08-01 2019-09-19 2019-10-31 2020-03-04 2020-03-16 2022-03-17
2022-05-05 2022-06-16 2022-07-28""".split()   # https://www.federalreserve.gov/monetarypolicy/openmarket.htm (+ archive for 2000-02)
FOMC_ANNOUNCE_2022_24 = {"2022-11-03": "2022-11-02", "2022-12-15": "2022-12-14", "2023-02-02": "2023-02-01", "2023-03-23": "2023-03-22",
                         "2023-05-04": "2023-05-03", "2023-07-27": "2023-07-26", "2024-09-19": "2024-09-18", "2024-11-08": "2024-11-07",
                         "2024-12-19": "2024-12-18"}  # effective -> FOMC statement date (fomccalendars.htm / press releases)
BOE = """2000-01-13 2000-02-10 2001-02-08 2001-04-05 2001-05-10 2001-08-02 2001-09-18 2001-10-04 2001-11-08 2003-02-06 2003-07-10 2003-11-06
2004-02-05 2004-05-06 2004-06-10 2004-08-05 2005-08-04 2006-08-03 2006-11-09 2007-01-11 2007-05-10 2007-07-05 2007-12-06 2008-02-07
2008-04-10 2008-10-08 2008-11-06 2008-12-04 2009-01-08 2009-02-05 2009-03-05 2016-08-04 2017-11-02 2018-08-02 2020-03-11 2020-03-19
2021-12-16 2022-02-03 2022-03-17 2022-05-05 2022-06-16 2022-08-04""".split()   # https://www.bankofengland.co.uk/boeapps/database/Bank-Rate.asp
ECB_EFFECTIVE_2000_2012 = """2000-02-04 2000-03-17 2000-04-28 2000-06-09 2000-09-01 2000-10-06 2001-05-11 2001-08-31 2001-09-18 2001-11-09
2002-12-06 2003-03-07 2003-06-06 2005-12-06 2006-03-08 2006-06-15 2006-08-09 2006-10-11 2006-12-13 2007-03-14 2007-06-13 2008-07-09
2008-10-08 2008-10-09 2008-11-12 2008-12-10 2009-01-21 2009-03-11 2009-04-08 2011-04-13 2011-07-13 2011-11-09 2011-12-14
2012-07-11""".split()  # ECB key-rates table, "with effect from" (deposit facility)
RBA_EFFECTIVE = """2000-02-02 2000-04-05 2000-05-03 2000-08-02 2001-02-07 2001-03-07 2001-04-04 2001-09-05 2001-10-03 2001-12-05 2002-05-08
2002-06-05 2003-11-05 2003-12-03 2005-03-02 2006-05-03 2006-08-02 2006-11-08 2007-08-08 2007-11-07 2008-02-06 2008-03-05 2008-09-03
2008-10-08 2008-11-05 2008-12-03 2009-02-04 2009-04-08 2009-10-07 2009-11-04 2009-12-02 2010-03-03 2010-04-07 2010-05-05 2010-11-03
2011-11-02 2011-12-07 2012-05-02 2012-06-06 2012-10-03 2012-12-05 2013-05-08 2013-08-07 2015-02-04 2015-05-06 2016-05-04 2016-08-03
2019-06-05 2019-07-03 2019-10-02 2020-03-04 2020-03-20 2020-11-04 2022-05-04 2022-06-08 2022-07-06 2022-08-03""".split()  # rba.gov.au/statistics/cash-rate/
LAG_BD = 3


def bd_back(d, n):
    while n > 0:
        d -= timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def month_ends(start, end):
    out, d = [], start
    while d <= end:
        nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        me = nxt - timedelta(days=1)
        while me.weekday() >= 5:
            me -= timedelta(days=1)
        out.append(me); d = nxt
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    ev = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "RATE_CHANGE_EVENTS.csv"))))
    ser = {c: [r["effective_date_first_in_force"] for r in ev if r["currency"] == c] for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    rng = lambda xs, a, b: [x for x in xs if a <= x <= b]
    res = {}
    for c, off, a, b, conv in (("USD", FED_OPENMARKET, "2000-01-01", "2022-08-31", "openmarket table date"),
                               ("GBP", BOE, "2000-01-01", "2022-08-31", "Bank Rate 'date changed' (= MPC announcement day)"),
                               ("EUR", ECB_EFFECTIVE_2000_2012, "2000-01-01", "2012-12-31", "ECB 'with effect from' (after the announcement)"),
                               ("AUD", RBA_EFFECTIVE, "2000-01-01", "2022-08-31", "RBA effective date (day after the 2.30 pm announcement since 2008)")):
        s = set(rng(ser[c], a, b)); o = set(off)
        res[c] = {"official_convention": conv, "official_changes": len(o), "series_changes": len(s), "matched": len(s & o),
                  "series_only": sorted(s - o), "official_only": sorted(o - s)}
    # dev-window FOMC: FRED in-force date vs statement date
    usd_dev = [x for x in ser["USD"] if x >= "2022-10-01"]
    res["USD_dev_effective_vs_announcement"] = {x: FOMC_ANNOUNCE_2022_24.get(x, "not in official list") for x in usd_dev}
    res["NZD"] = {"note": "RBNZ pages refused automated access (HTTP 403); NZD dates are BIS-only and NOT verified against RBNZ"}
    # lag impact: changes whose in-force date falls inside the 3-business-day window before a month-end observation
    obs = month_ends(date(1999, 12, 1), date(2024, 12, 31))
    deferred = []
    for c, xs in ser.items():
        for x in xs:
            d = date.fromisoformat(x)
            for t in obs:
                if bd_back(t, LAG_BD) < d <= t:
                    deferred.append([c, x, t.isoformat()])
    res["lag_rule"] = f"signal uses the rate in force at the close of the {LAG_BD}rd business day before each month-end observation"
    res["changes_deferred_one_month_by_lag"] = len(deferred)
    res["total_changes"] = sum(len(v) for v in ser.values())
    with open(os.path.join(OUT, "PIT_AUDIT_EVENTS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["currency", "in_force_date", "month_end_observation_where_deferred"]); w.writerows(deferred)
    json.dump(res, open(os.path.join(OUT, "PIT_AUDIT.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
