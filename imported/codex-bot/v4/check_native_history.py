"""Reconcile sampled replay entries and exits with native MT5 bars and bid/ask history."""
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import MetaTrader5 as mt5
from replay_ticks import read_events, server_clock, london_stamp, epoch_ms

ART = Path(__file__).resolve().parent/"artifacts"
UTC=timezone.utc
STAMP="%Y.%m.%d %H:%M:%S"
SYMBOL="EURUSD"


def parse(value):
    return datetime.strptime(value,STAMP).replace(tzinfo=UTC)


def points(value):
    return round(float(value)*100000)


def closed(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return [r for r in csv.reader(stream) if len(r)>=14 and r[2]=="closed"]


def verify(row, coverage):
    entry=parse(row[3])
    decision=entry.replace(minute=entry.minute//15*15,second=0)
    last=decision-timedelta(minutes=15)
    first=decision-timedelta(minutes=75)
    rates=mt5.copy_rates_range(SYMBOL,mt5.TIMEFRAME_M15,first,last)
    expected_times=[int((first+timedelta(minutes=15*i)).timestamp()) for i in range(5)]
    if rates is None or list(rates["time"])!=expected_times:
        return {"date":row[0][:10],"native_bar_alignment":False}
    top=max(points(r["high"]) for r in rates[:4])
    bottom=min(points(r["low"]) for r in rates[:4])
    candle=rates[-1]
    opening,closing=(points(candle[k]) for k in ("open","close"))
    candle_range=points(candle["high"])-points(candle["low"])
    direction=int(row[4])
    signal_ok=(60<=top-bottom<=120 and candle_range>=.75*(top-bottom)
               and abs(closing-opening)>=.60*candle_range and direction*(closing-opening)>0
               and (closing>=top+10 if direction==1 else closing<=bottom-10))
    stop=(top+bottom)//2-10 if direction==1 else (top+bottom+1)//2+10
    london=parse(row[1])
    day=london.date()
    offset=server_clock(day,840)-epoch_ms(london_stamp(day,840))
    cov_start,cov_end,events=coverage
    quote_side="ask" if direction==1 else "bid"
    exit_side="bid" if direction==1 else "ask"
    tape=mt5.copy_ticks_range(SYMBOL,decision,decision+timedelta(seconds=30),mt5.COPY_TICKS_ALL)
    observed=None
    for tick in () if tape is None else tape:
        time=int(tick["time_msc"])
        if time>=int(decision.timestamp())*1000+30000:
            break
        utc=time-offset
        if utc-900000<cov_start or utc+900000>cov_end or any(abs(events-utc)<=900000):
            continue
        bid,ask=points(tick["bid"]),points(tick["ask"])
        price=points(tick[quote_side])
        if bid>0 and 0<=ask-bid<=12 and abs(price-closing)<=15:
            observed=(time,price,points(tick[exit_side]))
            break
    fill_match=False
    if observed:
        timestamp,price,opposite=observed
        distance=direction*(price-stop)
        volume=(1250//(distance+19))/100 if distance>0 else 0
        fill_match=(timestamp//1000==int(entry.timestamp()) and price==points(row[5])
                    and stop==points(row[7]) and abs(volume-float(row[8]))<1e-8
                    and 60<=distance<=250 and direction*(opposite-stop)>0)
    exit_at=parse(row[0])
    last_ticks=mt5.copy_ticks_range(SYMBOL,exit_at,exit_at+timedelta(seconds=1),mt5.COPY_TICKS_ALL)
    exit_match=any(points(tick[exit_side])==points(row[6])
                   for tick in (() if last_ticks is None else last_ticks)
                   if int(tick["time_msc"])//1000==int(exit_at.timestamp()))
    gross=round(direction*(points(row[6])-points(row[5]))*float(row[8]),2)
    return {"date":row[0][:10],"entry":row[3],"direction":direction,"native_bar_alignment":True,
            "native_signal_matches":signal_ok,"first_eligible_fill_stop_volume_match":fill_match,
            "exit_side_quote_at_recorded_second":exit_match,"price_pnl_matches":abs(gross-float(row[12]))<.01001,
            "compression_width_pips":(top-bottom)/10,"signal_range_pips":candle_range/10,
            "recorded_entry_exit_stop_volume":row[5:9]}


def main():
    rows=closed(ART/"overlap-baseline.csv")
    groups=defaultdict(list)
    for row in rows:
        groups[(row[0][:4],row[4])].append(row)
    samples=[r for items in groups.values() for r in ([items[0],items[-1]] if len(items)>1 else items)]
    coverage=read_events(ART.parents[1]/"artifacts/stellar-news.csv")
    if not mt5.initialize("C:/Program Files/MetaTrader 5/terminal64.exe",timeout=30000):
        raise RuntimeError(mt5.last_error())
    try:
        checks=[verify(row,coverage) for row in samples]
    finally:
        mt5.shutdown()
    fields=("native_bar_alignment","native_signal_matches","first_eligible_fill_stop_volume_match",
            "exit_side_quote_at_recorded_second","price_pnl_matches")
    data={"scope":"Independent native MT5 historical bars and quotes, sampled by year and direction",
          "standalone_native_tester_audit":(ART/"native-baseline.csv").exists(),"sampled":len(checks),
          **{name:sum(bool(check.get(name)) for check in checks) for name in fields},"details":checks}
    if data["standalone_native_tester_audit"]:
        native={r[0][:10]:r for r in closed(ART/"native-baseline.csv")}
        replay={r[0][:10]:r for r in rows}
        shared=native.keys()&replay.keys()
        data["tester_trade_count"]=len(native)
        data["tester_shared_trade_dates"]=len(shared)
        data["tester_matching_entry_direction_price_stop_volume"]=sum(
            [native[day][i] for i in (3,4,5,7,8)]==[replay[day][i] for i in (3,4,5,7,8)] for day in shared)
    (ART/"native-reconciliation.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    print({k:v for k,v in data.items() if k!="details"})


if __name__=="__main__":
    main()
