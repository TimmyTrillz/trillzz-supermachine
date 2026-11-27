"""Build NY 16:00 XAUUSD daily bars and score only sizing/feasibility ceiling."""
from __future__ import annotations
import csv, hashlib, json, lzma, math, pathlib, struct
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data" / "dukascopy-h1"
NY = ZoneInfo("America/New_York")
CONTRACT = 100.0
MIN_LOT = STEP = 0.01                 # assumption; no FundedNext XAU specification in evidence
RISK_CAP = 20.0
ANNUAL_SWAP = 0.06                    # user-authorized fallback assumption
SPREAD_STOP_FRACTION = 0.25           # shared gold screen

def decode_file(path: pathlib.Path):
    name = path.name
    year, month = map(int, name.split("-")[:2])
    side = name.split("-")[2].split(".")[0]
    start = int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp())
    raw = lzma.decompress(path.read_bytes())
    if len(raw) % 24: raise ValueError(f"bad BI5 record length {path}")
    rows = {}
    for off in range(0, len(raw), 24):
        sec, op, cl, lo, hi, vol = struct.unpack_from(">IIIIIf", raw, off)
        ts = start + sec
        px = (op, cl, lo, hi)
        rows[ts] = (tuple(v / 1000.0 for v in px), vol)
    return side, rows

parts = {"BID": {}, "ASK": {}}
hashes = []
for p in sorted(DATA.glob("*.bi5")):
    side, rows = decode_file(p)
    parts[side].update(rows)
    hashes.append({"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size})
bid, ask = parts["BID"], parts["ASK"]
all_ts = sorted(set(bid) | set(ask))
missing_bid = sorted(set(ask) - set(bid)); missing_ask = sorted(set(bid) - set(ask))
paired_ts = sorted(set(bid) & set(ask))
# The scheduled hourly candle lattice is checked across the archive's observed bounds.
expected = list(range(min(all_ts), max(all_ts) + 3600, 3600)) if all_ts else []
missing_hours = [t for t in expected if t not in bid or t not in ask]

# Convert quote-side OHLC to a consistent midpoint candle. Only exact 16:00 NY boundaries
# whose adjacent hourly candles are available become daily bars; never synthesize a gap.
mid = {t: tuple((x+y)/2 for x,y in zip(bid[t][0], ask[t][0])) for t in paired_ts if bid[t][1] > 0 and ask[t][1] > 0}
zero_volume_hours = [t for t in paired_ts if bid[t][1] <= 0 or ask[t][1] <= 0]
daily = []
for day in (datetime(2015,1,1).date() + timedelta(days=i) for i in range((datetime(2021,1,1).date()-datetime(2015,1,1).date()).days)):
    if day.weekday() >= 5: continue
    nd = day
    end_local = datetime(nd.year, nd.month, nd.day, 16, tzinfo=NY)
    prev = nd - timedelta(days=1)
    while prev.weekday() >= 5: prev -= timedelta(days=1)
    start_local = datetime(prev.year, prev.month, prev.day, 16, tzinfo=NY)
    start_utc = int(start_local.astimezone(timezone.utc).timestamp())
    end_utc = int(end_local.astimezone(timezone.utc).timestamp())
    ts = [t for t in paired_ts if start_utc <= t and t + 3600 <= end_utc]
    active = [t for t in ts if t in mid]
    # A daily close exists only when the final hourly candle ending at 16:00 NY
    # is present with nonzero volume. Closed hours remain absent from OHLC; no
    # prices are forward-filled across them.
    if active and end_utc-3600 in active:
        bars = [mid[t] for t in active]
        daily.append({"date": nd.isoformat(), "open": bars[0][0], "close": bars[-1][1], "high": max(x[3] for x in bars), "low": min(x[2] for x in bars), "hours": len(bars), "end_utc": end_utc, "first_utc": active[0]})

# Wilder ATR(20), previous-close channels, signals from completed daily bars only.
tr = []
for i, d in enumerate(daily):
    prior = daily[i-1]["close"] if i else d["close"]
    tr.append(max(d["high"]-d["low"], abs(d["high"]-prior), abs(d["low"]-prior)))
atr = [None]*len(daily)
for i in range(len(daily)):
    if i == 19:
        atr[i] = sum(tr[:20])/20
    elif i > 19:
        atr[i] = (atr[i-1]*19+tr[i])/20

signals = []
for i in range(20, len(daily)):
    prev = daily[i-20:i]
    close = daily[i]["close"]
    side = 1 if close > max(x["close"] for x in prev) else (-1 if close < min(x["close"] for x in prev) else 0)
    if side:
        signals.append({"signal_idx": i, "signal_date": daily[i]["date"], "side": side, "atr": atr[i], "close": close, "signal_end_utc": daily[i]["end_utc"], "stop_distance":2*atr[i]})

# Entry proxy: because source is H1, first candle open whose timestamp is >= 16:05 NY
# (the 17:00 candle in New York). No claim of observing the exact 16:05 quote.
def h1_entry(sig):
    dt = datetime.fromtimestamp(sig["signal_end_utc"], timezone.utc).astimezone(NY)
    target = dt.replace(hour=16, minute=5, second=0, microsecond=0)
    t = int(math.ceil(target.timestamp()/3600)*3600)
    for ts in paired_ts:
        if ts >= t and ts in mid:
            return ts, dt.date().isoformat(), bid[ts][0][0], ask[ts][0][0]
    return None

def raw_min_lot_risk(entry, stopdist, side):
    ts, date, b, a = entry
    spr = a-b
    slip = max(0.05, 0.7*spr)
    # worst-case planned stop loss includes both adverse slippage legs and round-trip fee
    ep = a if side > 0 else b
    notional = ep * CONTRACT * MIN_LOT
    commission_pub = notional * (0.000018*2)
    commission_alt = notional * 0.000016
    base = stopdist*CONTRACT*MIN_LOT + 2*slip*CONTRACT*MIN_LOT
    return base+commission_pub, base+commission_alt, spr, slip, notional

eligible = []
statuses = defaultdict(int)
for s in signals:
    ent = h1_entry(s)
    if ent is None:
        statuses["missing_entry_quote"] += 1; continue
    ts, edate, b, a = ent
    dist = 2*s["atr"]
    riskmin, risk_alt, spr, slip, notion = raw_min_lot_risk(ent, dist, s["side"])
    if spr > SPREAD_STOP_FRACTION*dist:
        s.update(status="spread_skip", entry_time_utc=ts, entry_date=edate, bid_open=b, ask_open=a, spread=spr, stop_distance=dist, minlot_risk=riskmin, minlot_risk_alternate_fee=risk_alt, slip=slip, notional=notion)
        statuses["spread_skip"] += 1; continue
    if riskmin > RISK_CAP + 1e-9:
        s.update(status="size_infeasible", entry_time_utc=ts, entry_date=edate, bid_open=b, ask_open=a, spread=spr, stop_distance=dist, minlot_risk=riskmin, minlot_risk_alternate_fee=risk_alt, slip=slip, notional=notion)
        statuses["size_infeasible"] += 1; continue
    lots = max(MIN_LOT, math.floor((RISK_CAP/riskmin + 1e-12)/STEP)*STEP)
    s.update(status="sized", entry_time_utc=ts, entry_date=edate, bid_open=b, ask_open=a, spread=spr, stop_distance=dist, minlot_risk=riskmin, minlot_risk_alternate_fee=risk_alt, lots=round(lots,4), slip=slip, notional=notion)
    eligible.append(s); statuses["sized"] += 1

# Report blocks; long/short holds are not scored. A conservative hold bound to the next
# opposite signal is available from bars, but determining the earlier stop needs path scoring.
def report_block(start, end):
    ds = [d for d in daily if start <= d["date"] <= end]
    ss = [s for s in signals if start <= s["signal_date"] <= end]
    es = [s for s in eligible if start <= s["signal_date"] <= end]
    lo, hi = datetime.fromisoformat(start).date(), datetime.fromisoformat(end).date()
    weekdays = sum((lo+timedelta(days=i)).weekday()<5 for i in range((hi-lo).days+1))
    sized_per_180 = len(es)/weekdays*180 if weekdays else 0
    minlot_risks=sorted(s["minlot_risk"] for s in ss if "minlot_risk" in s)
    alt_risks=sorted(s["minlot_risk_alternate_fee"] for s in ss if "minlot_risk_alternate_fee" in s)
    misses=[d.isoformat() for d in (lo+timedelta(days=i) for i in range((hi-lo).days+1)) if d.weekday()<5 and d.isoformat() not in {x["date"] for x in ds}]
    return {"start":start,"end":end,"daily_bars":len(ds),"weekdays_expected":weekdays,"daily_bar_dates_missing":misses,"signals":len(ss),"signals_per_180_weekdays":len(ss)/weekdays*180 if weekdays else None,"sized":len(es),"sized_per_180_weekdays":sized_per_180,"spread_skip":sum(s.get("status")=="spread_skip" for s in ss),"size_infeasible":sum(s.get("status")=="size_infeasible" for s in ss),"size_infeasible_share":sum(s.get("status")=="size_infeasible" for s in ss)/len(ss) if ss else None,"missing_entry_quote":sum(s.get("status")=="missing_entry_quote" for s in ss),"avg_stop_distance_usd_per_oz":sum(s["stop_distance"] for s in ss)/len(ss) if ss else None,"average_minimum_lot_risk_published_fee":sum(minlot_risks)/len(minlot_risks) if minlot_risks else None,"p90_minimum_lot_risk_published_fee":minlot_risks[math.ceil(.9*len(minlot_risks))-1] if minlot_risks else None,"average_minimum_lot_risk_alternate_fee":sum(alt_risks)/len(alt_risks) if alt_risks else None,"p90_minimum_lot_risk_alternate_fee":alt_risks[math.ceil(.9*len(alt_risks))-1] if alt_risks else None,"positions_sized":len(es)}

manifest = json.loads((ROOT/"download-manifest.json").read_text(encoding="utf-8"))
expected_weekdays=sum(datetime(2015,1,1).date().fromordinal(datetime(2015,1,1).date().toordinal()+i).weekday()<5 for i in range((datetime(2021,1,1).date()-datetime(2015,1,1).date()).days))
audit = {"data_source":"Dukascopy XAUUSD hourly candles; BID/ASK","period_utc":"2015-01-01 to 2020-12-31","files":len(hashes),"bar_count_bid":len(bid),"bar_count_ask":len(ask),"paired_hours":len(paired_ts),"zero_volume_hours_bid_or_ask":len(zero_volume_hours),"zero_volume_examples_utc":[datetime.fromtimestamp(t,timezone.utc).isoformat() for t in zero_volume_hours[:30]],"missing_bid_hours":len(missing_bid),"missing_ask_hours":len(missing_ask),"missing_hour_lattice_count":len(missing_hours),"missing_hour_lattice_examples_utc":[datetime.fromtimestamp(t,timezone.utc).isoformat() for t in missing_hours[:30]],"missing_paired_examples_utc":[datetime.fromtimestamp(t,timezone.utc).isoformat() for t in sorted(set(missing_bid+missing_ask))[:30]],"download_errors":manifest["errors"],"download_retries":manifest.get("retries",[]),"daily_bars_16ny":len(daily),"weekdays_expected":expected_weekdays,"daily_bars_missing_or_incomplete":expected_weekdays-len(daily),"sha256":hashes,"assumptions":{"swap":"6% p.a. of notional long and short; Wednesday triple; 1x and 2x; user-approved assumption, not FundedNext or demo spec","contract_oz_per_lot":CONTRACT,"minimum_and_step_lots":[MIN_LOT,STEP],"entry_resolution":"H1 candle open first timestamp >=16:05 NY (normally 17:00); exact 16:05 quote unavailable in hourly data","stress_slippage":"max($0.05/oz, 0.70 x observed entry spread) per side","spread_gate":"spread <= 25% of 2x ATR stop distance","fee_models":{"published":"0.0018% per side","alternate":"0.0016% of opening notional once"}}}
summary={"blocks":[report_block("2015-01-01","2017-12-31"),report_block("2018-01-01","2020-12-31")],"total_signals":len(signals),"signal_status_counts":dict(statuses),"signals":signals,"daily_bars":daily}
(ROOT/"coverage-and-hashes.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
(ROOT/"signal-preflight.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
with (ROOT/"daily-16ny.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=["date","open","high","low","close","hours","end_utc","first_utc"]); w.writeheader();w.writerows(daily)
with (ROOT/"hourly-nontrading-or-missing.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["timestamp_utc","bid_record","ask_record","bid_volume","ask_volume","status"])
    for t in expected:
        if t not in bid or t not in ask:
            w.writerow([datetime.fromtimestamp(t,timezone.utc).isoformat(),t in bid,t in ask,bid.get(t,(None,0))[1],ask.get(t,(None,0))[1],"missing_bid_or_ask"])
        elif bid[t][1] <= 0 or ask[t][1] <= 0:
            w.writerow([datetime.fromtimestamp(t,timezone.utc).isoformat(),True,True,bid[t][1],ask[t][1],"zero_volume_no_quote"])
print(json.dumps({"coverage":{k:v for k,v in audit.items() if k not in ("sha256","assumptions")},"blocks":summary["blocks"],"total_signals":len(signals),"statuses":dict(statuses)},indent=2))
