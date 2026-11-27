"""Build the point-in-time policy-rate dataset and rate-change event list from the downloaded official files.

Inputs: external_data/raw/<source>/*.csv (downloaded 2026-11-20 with server-side end dates; see
outputs/v9/OFFICIAL_SOURCE_REGISTRY.md). Embargo checks: every rate row <= 2024-12-31 and every FX row <= 2022-09-30,
otherwise this script raises (and nothing is written).

Point-in-time rule: each official series is dated by the date the rate is IN FORCE (effective date). Every policy
decision is announced on or before its effective date, so information dated at an effective date is public by the END
of that date. A signal may therefore use a change only from the first observation strictly AFTER its effective date.

Primary series (pre-registered choices):
  USD  FRED DFEDTAR (to 2008-12-15) then midpoint of DFEDTARU/DFEDTARL (Board of Governors)
  GBP  Bank of England IUDBEDR (Bank Rate)
  EUR  ECB deposit facility rate FM.D.U2.EUR.4F.KR.DFR.LEV
  AUD  BIS WS_CBPOL D.AU (compiled from the RBA cash-rate target)
  NZD  BIS WS_CBPOL D.NZ (compiled from the RBNZ OCR; the RBNZ site refused automated access)
Cross-checks: BIS US/GB/XM against the central-bank series.
Writes outputs/v9/POLICY_RATES_DAILY.csv, outputs/v9/RATE_CHANGE_EVENTS.csv, outputs/v9/FX_H10_DAILY.csv,
outputs/v9/rate_dataset_checks.json.
"""
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT

RAW = os.path.join(ROOT, "external_data", "raw")
OUT = os.path.join(ROOT, "outputs", "v9")
RATE_END, FX_END = date(2024, 12, 31), date(2022, 9, 30)
MIN_STEP = 0.05  # 5 bp: policy steps are >= 10 bp; BIS AU contains sub-bp noise (e.g. 5.5000 -> 5.5007), filtered
NZD_OCR_START = date(1999, 3, 17)  # OCR introduced; BIS NZ before this is a market rate
PAIR_CCY = {"AUDUSD": "AUD", "EURUSD": "EUR", "GBPUSD": "GBP", "NZDUSD": "NZD"}


def fred(name):
    out = {}
    for r in csv.DictReader(open(os.path.join(RAW, f"fred_{name}", f"{name}.csv"))):
        if r[name] not in (".", ""):
            out[date.fromisoformat(r["observation_date"])] = float(r[name])
    return out


def boe():
    out = {}
    for r in csv.DictReader(open(os.path.join(RAW, "boe_IUDBEDR", "IUDBEDR.csv"))):
        out[datetime.strptime(r["DATE"], "%d %b %Y").date()] = float(r["IUDBEDR"])
    return out


def sdmx(path):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r.get("OBS_VALUE") not in (None, "", "NaN"):
            out[date.fromisoformat(r["TIME_PERIOD"][:10])] = float(r["OBS_VALUE"])
    return out


def check_end(name, s, end):
    mx = max(s)
    if mx > end:
        raise RuntimeError(f"EMBARGO VIOLATION: {name} has data to {mx} (> {end})")
    return {"first": min(s).isoformat(), "last": mx.isoformat(), "n": len(s)}


def ffill(s, start, end):
    out, cur, d = {}, None, start
    keys = sorted(s)
    k = 0
    while d <= end:
        while k < len(keys) and keys[k] <= d:
            cur = s[keys[k]]; k += 1
        out[d] = cur
        d += timedelta(days=1)
    return out


def changes(daily):
    ev, prev = [], None
    for d in sorted(daily):
        v = daily[d]
        if v is None:
            continue
        if prev is not None and abs(v - prev) >= MIN_STEP - 1e-9:
            ev.append((d, prev, v))
            prev = v
        elif prev is None:
            prev = v
    return ev


def main():
    os.makedirs(OUT, exist_ok=True)
    checks = {}
    dft, dfu, dfl = fred("DFEDTAR"), fred("DFEDTARU"), fred("DFEDTARL")
    usd = {d: v for d, v in dft.items() if d < date(2008, 12, 16)}
    usd.update({d: (dfu[d] + dfl[d]) / 2 for d in dfu if d in dfl})
    src = {"USD": usd, "GBP": boe(), "EUR": sdmx(os.path.join(RAW, "ecb_DFR", "DFR.csv")),
           "AUD": sdmx(os.path.join(RAW, "bis_CBPOL_AU", "CBPOL_AU.csv")), "NZD": {d: v for d, v in sdmx(os.path.join(RAW, "bis_CBPOL_NZ", "CBPOL_NZ.csv")).items() if d >= NZD_OCR_START}}
    bis = {c: sdmx(os.path.join(RAW, f"bis_CBPOL_{k}", f"CBPOL_{k}.csv")) for c, k in (("USD", "US"), ("GBP", "GB"), ("EUR", "XM"))}
    for c, s in src.items():
        checks[f"rate_{c}"] = check_end(c, s, RATE_END)
    for c, s in bis.items():
        checks[f"bis_{c}"] = check_end("bis " + c, s, RATE_END)
    fx = {}
    for p, n in (("AUDUSD", "DEXUSAL"), ("EURUSD", "DEXUSEU"), ("GBPUSD", "DEXUSUK"), ("NZDUSD", "DEXUSNZ")):
        fx[p] = fred(n)
        checks[f"fx_{p}"] = check_end(p, fx[p], FX_END)
    start = date(1999, 1, 4)
    daily = {c: ffill(s, start, RATE_END) for c, s in src.items()}
    dbis = {c: ffill(s, start, RATE_END) for c, s in bis.items()}
    # cross-check: change dates and levels vs BIS
    xc = {}
    for c in ("USD", "GBP", "EUR"):
        a = {d: v for d, _, v in changes(daily[c])}
        b = {d: v for d, _, v in changes(dbis[c])}
        both = sorted(set(a) & set(b))
        xc[c] = {"official_changes": len(a), "bis_changes": len(b), "same_date": len(both),
                 "same_date_same_level": sum(1 for d in both if abs(a[d] - b[d]) < 1e-6),
                 "official_only_dates": [d.isoformat() for d in sorted(set(a) - set(b))][:40],
                 "bis_only_dates": [d.isoformat() for d in sorted(set(b) - set(a))][:40]}
    checks["cross_check_vs_BIS"] = xc
    with open(os.path.join(OUT, "POLICY_RATES_DAILY.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date_in_force", "USD", "EUR", "GBP", "AUD", "NZD", "usable_from_note"])
        for d in sorted(daily["USD"]):
            w.writerow([d.isoformat()] + [("" if daily[c][d] is None else f"{daily[c][d]:.4f}") for c in ("USD", "EUR", "GBP", "AUD", "NZD")]
                       + ["usable by signals from the next observation after this date"])
    ev = []
    for c in ("USD", "EUR", "GBP", "AUD", "NZD"):
        for d, old, new in changes(daily[c]):
            ev.append([c, d.isoformat(), f"{old:.4f}", f"{new:.4f}", f"{100 * (new - old):+.1f}",
                       {"USD": "FRED DFEDTAR / DFEDTARU-L midpoint", "EUR": "ECB DFR", "GBP": "BoE IUDBEDR",
                        "AUD": "BIS WS_CBPOL D.AU (RBA)", "NZD": "BIS WS_CBPOL D.NZ (RBNZ)"}[c]])
    ev.sort(key=lambda r: (r[1], r[0]))
    with open(os.path.join(OUT, "RATE_CHANGE_EVENTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["currency", "effective_date_first_in_force", "old_rate", "new_rate", "change_bp", "source"])
        w.writerows(ev)
    with open(os.path.join(OUT, "FX_H10_DAILY.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "AUDUSD", "EURUSD", "GBPUSD", "NZDUSD", "note"])
        ds = sorted(set().union(*[set(v) for v in fx.values()]))
        for d in ds:
            w.writerow([d.isoformat()] + [f"{fx[p][d]:.4f}" if d in fx[p] else "" for p in PAIR_CCY] + ["Fed H.10 noon NY buying rate, USD per unit"])
    checks["events_by_ccy"] = {c: sum(1 for r in ev if r[0] == c) for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    checks["events_pre_2022_10"] = {c: sum(1 for r in ev if r[0] == c and r[1] < "2022-09-01") for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    checks["events_dev_2022_10_to_2024_12"] = {c: sum(1 for r in ev if r[0] == c and "2022-10-01" <= r[1] <= "2024-12-31") for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    json.dump(checks, open(os.path.join(OUT, "rate_dataset_checks.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in checks.items() if k != "cross_check_vs_BIS"}, indent=1))
    print(json.dumps(xc, indent=1))


if __name__ == "__main__":
    main()
