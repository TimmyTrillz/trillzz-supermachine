"""Check paired MT5 history and freeze cross-market matches before any EUR/USD outcomes."""
import argparse
import csv
import importlib.util
import json
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ART=HERE/"artifacts"
END="2026-11-01"
YEARS=(date(2026,11,1)-date(2023,1,2)).days/365.2425
spec=importlib.util.spec_from_file_location("cash_quotes",ROOT/"cash-open-study/collect.py")
cash=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cash)
LIMITS=cash.LIMITS
UTC=cash.UTC
INDEX="US500"
PRE_FIELDS=(*cash.PRE_FIELDS,"index_return_pct")
COVER_FIELDS=("date","ny_start_utc","broker_start_ms","fx_start_ms","fx_end_ms","index_start_ms",
              "index_end_ms","start_skew_ms","end_skew_ms","fx_tick_count","index_tick_count",
              "index_median_spread_bps","both_endpoints")


def verify_inputs():
    pins=dict(r.split()[::-1] for r in (HERE/"frozen-inputs.sha256").read_text().splitlines())
    paths=(HERE/"PROTOCOL.md",ROOT/"cash-open-study/artifacts/calendar-opportunities.csv",
           ROOT/"cash-open-study/collect.py",ROOT/"cash-open-study/summarize.py",
           ROOT/"v4/replay_ticks.py",ROOT/"artifacts/stellar-news.csv")
    for path in paths:
        if cash.checksum(path)!=pins[path.name].lower():
            raise ValueError(f"Frozen input changed: {path}")


def tape(symbol,start,end):
    ticks=mt5.copy_ticks_range(symbol,datetime.fromtimestamp(start/1000,UTC),
                              datetime.fromtimestamp(end/1000,UTC),mt5.COPY_TICKS_ALL)
    if ticks is None:
        if symbol==INDEX and mt5.last_error()[0]==-4:
            return np.array([],dtype=np.int64),np.array([]),np.array([])
        raise RuntimeError(f"Historical tick request failed for {symbol}: {mt5.last_error()}")
    use=((ticks["bid"]>0)&(ticks["ask"]>=ticks["bid"])
         &(ticks["time_msc"]>=start)&(ticks["time_msc"]<=end))
    t=ticks["time_msc"][use]
    if np.any(t[1:]<t[:-1]):
        raise ValueError(f"Unsorted {symbol} quote history")
    return t,ticks["bid"][use],ticks["ask"][use]


def time_map(day):
    eastern=datetime(day.year,day.month,day.day,9,30,tzinfo=cash.NEW_YORK)
    utc=int(eastern.timestamp())*1000
    broker=utc+(3 if eastern.dst() else 2)*3600000
    return utc,broker


def endpoints(times,start,decision):
    left,right=np.searchsorted(times,[start,decision])
    if left>=right or times[left]>start+10000 or times[right-1]<decision-10000:
        return None
    return int(left),int(right-1)


def sample_m1(day,broker):
    details={}
    for symbol in ("EURUSD",INDEX):
        left=datetime.fromtimestamp(broker/1000,UTC)
        right=datetime.fromtimestamp((broker+840000)/1000,UTC)
        bars=mt5.copy_rates_range(symbol,mt5.TIMEFRAME_M1,left,right)
        stamps=[int(bar["time"])*1000 for bar in bars] if bars is not None else []
        details[symbol]={"bar_count":len(stamps),"first_bar_ms":stamps[0] if stamps else None,
                         "last_bar_ms":stamps[-1] if stamps else None,
                         "starts_at_mapped_0930":bool(stamps and stamps[0]==broker)}
    return {"date":str(day),"broker_0930_ms":broker,**details}


def day_rows(day,calendar):
    utc,start=time_map(day)
    end=start+900000
    fx=tape("EURUSD",start,end+30000)
    ix=tape(INDEX,start,end)
    f,i=(endpoints(t[0],start,end) for t in (fx,ix))
    audit={"date":str(day),"ny_start_utc":datetime.fromtimestamp(utc/1000,UTC).isoformat(),
           "broker_start_ms":start,"fx_tick_count":len(fx[0]),"index_tick_count":len(ix[0]),
           "both_endpoints":int(f is not None and i is not None)}
    for label,t,refs in (("fx",fx,f),("index",ix,i)):
        if refs:
            audit.update({label+"_start_ms":int(t[0][refs[0]]),label+"_end_ms":int(t[0][refs[1]])})
    if len(ix[0]):
        audit["index_median_spread_bps"]=round(float(np.median((ix[2]-ix[1])*20000/(ix[1]+ix[2]))),5)
    phase={"date":str(day),"quarter":f"{day.year}-Q{(day.month-1)//3+1}","weekday":day.weekday(),"slot":""}
    status="insufficient_endpoints"
    if f is not None and i is not None:
        audit.update(start_skew_ms=abs(audit["fx_start_ms"]-audit["index_start_ms"]),
                     end_skew_ms=abs(audit["fx_end_ms"]-audit["index_end_ms"]))
        move=lambda ticks,idx: ticks[1][idx]+ticks[2][idx]
        fx_points=round((move(fx,f[1])-move(fx,f[0]))*100000)
        index_pct=100*(move(ix,i[1])/move(ix,i[0])-1)
        side=1 if fx_points>0 else -1 if fx_points<0 else 0
        phase.update(move_points2=fx_points,direction=side,index_return_pct=round(index_pct,8))
        if abs(fx_points)<40:
            status="eur_move_below_two"
        elif side*index_pct>=.10:
            status,phase["slot"]="eligible","open"
        elif abs(index_pct)<.10:
            status,phase["slot"]="eligible","control"
        else:
            status="opposing_index"
        a,b,events=calendar
        begin,finish=utc-900000,utc+3635000
        if status=="eligible":
            if begin<a or finish>b:
                status="calendar_uncovered"
            elif np.searchsorted(events,begin)<np.searchsorted(events,finish,side="right"):
                status="high_impact_news"
    rows=[]
    for scenario,limit in LIMITS.items():
        row={**phase,"scenario":scenario,"status":status}
        if status=="eligible":
            times,bid,ask=fx
            left,right=np.searchsorted(times,[end,end+30000])
            passed=np.flatnonzero(np.rint((ask[left:right]-bid[left:right])*100000)<=limit)
            if len(passed):
                j=left+int(passed[0])
                row.update(entry_ms=int(times[j]),entry_bid=round(float(bid[j])*100000),
                           entry_ask=round(float(ask[j])*100000))
            else:
                row["status"]="entry_quote_missing"
        rows.append(row)
    return audit,rows


def preflight():
    calendar=cash.read_events(ROOT/"artifacts/stellar-news.csv")
    dates=[date.fromisoformat(r["date"]) for r in cash.read_csv(ROOT/"cash-open-study/artifacts/calendar-opportunities.csv")]
    if len(dates)!=961 or any(not date(2023,1,2)<=d<date(2026,11,1) for d in dates):
        raise ValueError("Unexpected date fixture")
    index=mt5.symbol_info(INDEX)
    if index is None or index.custom or index.description!="US SPX 500 Index" or not index.path.startswith("Indexes"):
        raise RuntimeError("Chosen MetaQuotes index metadata unavailable or changed")
    fields=("name","description","path","trade_calc_mode","trade_exemode","trade_mode","exchange",
            "expiration_time","custom","isin","margin_initial","margin_maintenance","digits","trade_tick_size",
            "trade_contract_size","currency_profit","chart_mode")
    metadata={key:getattr(index,key,None) for key in fields}
    (ART/"chosen-symbol.json").write_text(json.dumps(metadata,indent=2)+"\n")
    native_samples={"2023-03-10","2023-03-13","2023-11-03","2023-11-06","2024-03-11",
                    "2025-03-10","2026-03-09","2026-10-30"}
    coverage,rows,bar_audit=[],[],[]
    selected_before=index.select
    if not selected_before and not mt5.symbol_select(INDEX,True):
        raise RuntimeError(f"Could not select {INDEX} for history: {mt5.last_error()}")
    try:
        for j,day in enumerate(dates,1):
            check,daily=day_rows(day,calendar)
            coverage.append(check)
            rows.extend(daily)
            if str(day) in native_samples:
                bar_audit.append(sample_m1(day,check["broker_start_ms"]))
            if j%200==0:
                print(f"Preflight {j}/{len(dates)} cash opens",flush=True)
    finally:
        if not selected_before:
            mt5.symbol_select(INDEX,False)
    cash.save_csv(ART/"coverage.csv",COVER_FIELDS,coverage)
    (ART/"clock-audit.json").write_text(json.dumps(bar_audit,indent=2)+"\n")
    eligible=[r for r in rows if r["status"]=="eligible"]
    pairs=[p for scenario in LIMITS for p in cash.pair_preflight(eligible,scenario)]
    pre,mat=ART/"preflight.csv",ART/"frozen-matches.csv"
    cash.save_csv(pre,PRE_FIELDS,rows)
    cash.save_csv(mat,cash.PAIR_FIELDS,pairs)
    years=Counter(r["date"][:4] for r in coverage)
    complete=Counter(r["date"][:4] for r in coverage if r["both_endpoints"])
    all_cover=complete.total()/len(dates)
    floors=all(complete[y]/years[y]>=.85 for y in years)
    summary={"hashes":{p.name:cash.checksum(p) for p in (pre,mat)},"calendar_dates":len(dates),
             "fx_endpoint_dates":sum("fx_start_ms" in r for r in coverage),
             "index_endpoint_dates":sum("index_start_ms" in r for r in coverage),
             "both_endpoint_dates":complete.total(),"overall_coverage":all_cover,
             "coverage_by_year":{y:{"dates":years[y],"both_endpoints":complete[y],"rate":complete[y]/years[y]} for y in years},
             "maximum_start_skew_ms":max((r["start_skew_ms"] for r in coverage if r["both_endpoints"]),default=None),
             "maximum_end_skew_ms":max((r["end_skew_ms"] for r in coverage if r["both_endpoints"]),default=None),
             "scenarios":{},"gates":{"coverage_90_percent_overall_and_85_each_year":all_cover>=.90 and floors}}
    for scenario in LIMITS:
        counted=Counter(r["slot"] for r in eligible if r["scenario"]==scenario)
        n=sum(p["scenario"]==scenario for p in pairs)
        summary["scenarios"][scenario]={"event_entries":counted["open"],"control_entries":counted["control"],
                                       "pairs":n,"match_rate":n/counted["open"] if counted["open"] else 0,
                                       "annualized_event_entries":counted["open"]/YEARS,
                                       "status_counts":dict(Counter(r["status"] for r in rows if r["scenario"]==scenario))}
    summary["gates"]["stress_at_least_50_events_per_year"]=summary["scenarios"]["stress"]["annualized_event_entries"]>=50
    summary["gates"]["both_match_rates_at_least_60_percent"]=all(v["match_rate"]>=.60 for v in summary["scenarios"].values())
    summary["open_outcome_windows"]=all(summary["gates"].values())
    (ART/"preflight-manifest.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("preflight","outcomes"))
    parser.add_argument("--terminal",default="C:/Program Files/MetaTrader 5/terminal64.exe")
    args=parser.parse_args()
    verify_inputs()
    if args.stage=="outcomes":
        frozen=json.loads((ART/"preflight-manifest.json").read_text())
        if not frozen["open_outcome_windows"] or not all(frozen["gates"].values()):
            raise SystemExit("Frozen preflight failed. Outcome prices remain unread.")
    if not mt5.initialize(args.terminal,timeout=30000):
        raise RuntimeError(mt5.last_error())
    try:
        fx=mt5.symbol_info("EURUSD")
        if fx is None or fx.digits!=5 or fx.trade_contract_size!=100000:
            raise RuntimeError("Unexpected EUR/USD contract")
        if args.stage=="preflight":
            preflight()
        else:
            cash.ART=ART
            cash.OUT_FIELDS=(*cash.OUT_FIELDS,"index_return_pct")
            cash.outcomes()
    finally:
        mt5.shutdown()


if __name__=="__main__":
    main()
