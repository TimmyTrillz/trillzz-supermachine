"""One-shot real-data FX fixing-hour directional screen on FXCM public H1 Bid/Ask.

Two literature-grounded hypotheses, preregistered BEFORE this source is opened:
  TOKYO_PREFIX: Buy USDJPY at 09:00 JST (00 UTC), close 10:00 JST (01 UTC).
  LONDON_POSTFIX: Sell USDJPY at 16:00 London local, close 17:00 local.
Controls reverse each original direction. 0/1/2 adverse pip slippage EACH SIDE.
2017-2020 are EXPOSED historical development, never independent holdout.
No broker fill verification, account-equity curve, or funded-trading permission.
Do NOT pick the best result to deploy.
"""
from __future__ import annotations
import argparse,csv,gzip,hashlib,io,json,statistics
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor,as_completed
from dataclasses import dataclass
from datetime import datetime,date,timedelta,time,timezone
from decimal import Decimal as D
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from zoneinfo import ZoneInfo

URL="https://candledata.fxcorporate.com/H1/USDJPY/{year}/{week}.csv.gz"
YEARS=(2017,2018,2019,2020)
PIP=D(".01")
SIZE=D(1000)             # 0.01 standard 100K USD lot
FEE_USD=D(".14")          # provisional roundtrip .01 lot; not FXCM quoted fee
STOP_PIPS=D(40)
RESERVE_GAP_PIPS=D(20)
SPREAD_LIMIT_PIPS=D(2)
SLIP=(D(0),D(1),D(2))
LONDON=ZoneInfo("Europe/London")
UTC=timezone.utc
REQUIRED=("DateTime","BidOpen","BidHigh","BidLow","BidClose",
          "AskOpen","AskHigh","AskLow","AskClose")

@dataclass(frozen=True)
class Bar:
    ts:datetime
    bo:D; bh:D; bl:D; bc:D
    ao:D; ah:D; al:D; ac:D


def weeks(year):
    return date(year,12,28).isocalendar().week


def decode_timestamp(value):
    s=value.strip()
    t=None
    for f in ("%Y-%m-%d %H:%M:%S.%f","%m/%d/%Y %H:%M:%S.%f",
              "%Y-%m-%d %H:%M:%S","%m/%d/%Y %H:%M:%S",
              "%Y-%m-%d %H:%M","%m/%d/%Y %H:%M"):
        try:
            t=datetime.strptime(s,f).replace(tzinfo=UTC)
            break
        except ValueError: pass
    if t is None:
        t=datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None:
        t=t.replace(tzinfo=UTC)
    if t.utcoffset()!=timedelta(0) or t.minute or t.second or t.microsecond:
        raise ValueError("unexpected source time/timezone "+s)
    return t.astimezone(UTC)


def parse_week(zipped,year,week):
    try: raw=gzip.decompress(zipped)
    except (OSError,EOFError) as e:raise ValueError("gzip failure") from e
    if len(zipped)>4000000 or len(raw)>20000000:
        raise ValueError("download data too large")
    records=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not records.fieldnames or not set(REQUIRED).issubset(records.fieldnames):
        raise ValueError("unknown FXCM H1 CSV columns "+str(records.fieldnames))
    seen=[]
    invalid_open_count=0
    crossed_close_count=0
    last=None
    for row in records:
        t=decode_timestamp(row["DateTime"])
        if last is not None and t<=last:
            raise ValueError("duplicate or unsorted FXCM H1 timestamps")
        last=t
        if t.year!=year: # FXCM ISO weeks may cross calendar years
            continue
        p=[D(row[k]) for k in REQUIRED[1:]]
        bo,bh,bl,bc,ao,ah,al,ac=p
        if not all(v.is_finite() and v>0 for v in p):
            raise ValueError("non-positive/nonfinite bar price")
        if not(bl<=min(bo,bc)<=max(bo,bc)<=bh and
               al<=min(ao,ac)<=max(ao,ac)<=ah and
               True):
            raise ValueError(f"invalid within-side OHLC at {t.isoformat()}: Bid={bo},{bh},{bl},{bc}; Ask={ao},{ah},{al},{ac}")
        if bo>=ao:
            invalid_open_count+=1
            continue  # never create or settle a trade at an invalid opening quote
        if bc>=ac:
            crossed_close_count+=1  # hourly CLOSE never used for entry/exit
        seen.append(Bar(t,*p))
    if not seen:
        raise ValueError(f"no in-year H1 bars for {year}/W{week}")
    return seen,invalid_open_count,crossed_close_count


def fetch_one(year,week):
    url=URL.format(year=year,week=week)
    req=Request(url,headers={"User-Agent":"TRILLZZ-Research/1.0 PublicFXCMCandleAudit"})
    try:
        with urlopen(req,timeout=35) as result:
            content=result.read(4000001)
            if len(content)>4000000:
                raise ValueError(f"oversized feed {url}")
    except HTTPError as e:
        if e.code==404:
            return year,week,url,None,[],0,0
        raise
    bars,invalid_opens,crossed_closes=parse_week(content,year,week)
    return year,week,url,hashlib.sha256(content).hexdigest(),bars,invalid_opens,crossed_closes


def fetch_all(years=YEARS,workers=10):
    files=[(y,w) for y in years for w in range(1,weeks(y)+1)]
    result={}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fut={pool.submit(fetch_one,y,w):(y,w) for y,w in files}
        for f in as_completed(fut):
            y,w=fut[f]
            try: result[(y,w)]=f.result()
            except Exception as e:
                raise RuntimeError(f"FXCM source failed CLOSED at {y} W{w}: {e}") from e
    raw_bars={}
    sources=[]
    for y,w in files:
        _,_,url,digest,bs,invalid_opens,crossed_closes=result[(y,w)]
        sources.append({"year":y,"week":w,"source":url,"status":"verified_gzip" if bs else "source_404_missing",
                        "sha256_original_gzip":digest,
                        "bars":len(bs),"invalid_crossed_open_rows_excluded":invalid_opens,
                        "crossed_close_rows_recorded_not_used":crossed_closes,
                        "first":bs[0].ts.isoformat() if bs else None,"last":bs[-1].ts.isoformat() if bs else None})
        for b in bs:
            if b.ts in raw_bars:raise ValueError("cross-week overlapping source hour")
            raw_bars[b.ts]=b
    excluded=sum(s["invalid_crossed_open_rows_excluded"] for s in sources)
    missing=sum(s["status"]=="source_404_missing" for s in sources)
    if missing>D(len(sources))*D(".05"):
        raise ValueError("FXCM data quality failure: >5% weekly source files unavailable")
    if excluded>len(raw_bars)*D(".10"):
        raise ValueError("FXCM source unusable EVEN for diagnostics: >10% opening quote rows crossed")
    # The original 1% source quality gate remains a HARD promotion failure.
    # We may still REPORT research-only event outcomes on the remaining
    # valid opening quotes; no such outcome can pass the source-quality gate.
    return raw_bars,sources


def prospective_event_times(years=YEARS):
    # Source independent: weekday calendars, no Japanese bank holiday assumptions.
    candidates=[]
    for year in years:
        day=date(year,1,1)
        while day.year==year:
            if day.weekday()<5:
                ts=datetime.combine(day,time(0),UTC)
                candidates.append(("TOKYO_PREFIX",ts,+1))
                local=datetime.combine(day,time(16),LONDON)
                candidates.append(("LONDON_POSTFIX",local.astimezone(UTC),-1))
            day+=timedelta(days=1)
    return candidates


def usd_equivalent(yen_amount,conversion_bid,conversion_ask):
    if conversion_bid<=0 or conversion_ask<=conversion_bid:
        raise ValueError("invalid conversion quote")
    return yen_amount/(conversion_ask if yen_amount>=0 else conversion_bid)


def event(books,ts,side,slip):
    start=books.get(ts);end=books.get(ts+timedelta(hours=1))
    if start is None or end is None:
        return "missing_start_or_exit",None
    if (start.ao-start.bo)/PIP>SPREAD_LIMIT_PIPS:
        return "wide_entry_spread",None
    ent=start.ao+slip*PIP if side>0 else start.bo-slip*PIP
    stop=ent-side*STOP_PIPS*PIP
    if side*((start.bo if side>0 else start.ao)-stop)<=0:
        return "stop_crossed_at_entry",None
    worst_quote=start.bl if side>0 else start.ah
    stopped=side*(worst_quote-stop)<=0
    ext=worst_quote if stopped else (end.bo if side>0 else end.ao)
    # End bar conversion quote for time exit; same-hour extreme envelope at stop.
    if stopped:
        bidconv=max(D(".01"),start.bl)
        askconv=max(start.ah,bidconv+PIP/D(10))
    else:
        bidconv=end.bo;askconv=end.ao
    px=ext-side*slip*PIP
    pnl_yen=side*(px-ent)*SIZE
    pnl_usd=usd_equivalent(pnl_yen,bidconv,askconv)-FEE_USD
    reserve_yen=(STOP_PIPS+RESERVE_GAP_PIPS+2*slip)*PIP*SIZE
    reserve=reserve_yen/max(D(".01"),start.bl-(RESERVE_GAP_PIPS+slip)*PIP)+FEE_USD
    if reserve>D("12.50"):
        return "reserve_above_12_50",None
    return "settled",{"usd":pnl_usd,"pips":pnl_yen/(SIZE*PIP),
                      "stopped":stopped,"reserve_usd":reserve,
                      "overrun":-pnl_usd>reserve,
                      "hard_loss":-pnl_usd>D("12.50")}


def evaluate(books,years=YEARS):
    samples=prospective_event_times(years)
    results=[]
    for mechanism in ("TOKYO_PREFIX","LONDON_POSTFIX"):
        valid=[x for x in samples if x[0]==mechanism]
        for reverse in (False,True):
            for slip in SLIP:
                rejected=Counter()
                trades=[]
                yearly=defaultdict(list)
                for _,ts,direction in valid:
                    s=-direction if reverse else direction
                    reason,x=event(books,ts,s,slip)
                    rejected[reason]+=1
                    if x is not None:
                        trades.append(x)
                        yearly[ts.year].append(x["usd"])
                if len(trades)+sum(v for k,v in rejected.items() if k!="settled")!=len(valid):
                    raise AssertionError("lost a source calendar event")
                p=[x["usd"] for x in trades]
                wins=sum((v for v in p if v>0),D(0))
                losses=-sum((v for v in p if v<0),D(0))
                results.append({
                    "mechanism":mechanism,"direction":"REVERSE_CONTROL" if reverse else "ORIGINAL",
                    "extra_slippage_pips_per_side":str(slip),
                    "scheduled_opportunities":len(valid),
                    "hypothetical_events":len(p),
                    "annual_events":{str(y):len(yearly[y]) for y in years},
                    "annual_mean_usd":{str(y):str(sum(yearly[y],D(0))/len(yearly[y])) if yearly[y] else None for y in years},
                    "net_usd_per_event":str(sum(p,D(0))/len(p)) if p else None,
                    "net_sum_not_fundable_usd":str(sum(p,D(0))),
                    "profit_factor":str(wins/losses) if losses else None,
                    "win_rate_percent":str(100*sum(v>0 for v in p)/len(p)) if p else None,
                    "stop_count":sum(x["stopped"] for x in trades),
                    "reserve_overrun_count":sum(x["overrun"] for x in trades),
                    "hard_per_trade_loss_count":sum(x["hard_loss"] for x in trades),
                    "rejections":dict(rejected),
                })
    return results


def report(books,sources,years):
    return {
        "status":"INDICATIVE HISTORICAL DEVELOPMENT ONLY - NOT OOS OR FUNDED ACCOUNT",
        "source_provider":"FXCM public H1 indicative Active Trader low-spread prices; NOT FundedNext execution or official dealer fixing rate",
        "source_docs":"https://github.com/fxcm/MarketData/blob/master/CandleData/README.md",
        "literature":"https://doi.org/10.1111/jofi.13306",
        "hypotheses":"Tokyo 09:00-10:00 JST USDJPY long; London 16:00-17:00 local USDJPY short; original and reversed controls; fixed 40pip stop, 0/1/2 adverse per-side slip",
        "source_years":list(years),"raw_H1_bar_count":len(books),
        "compressed_weekly_source_count":sum(s["status"]=="verified_gzip" for s in sources),"missing_weekly_source_count":sum(s["status"]=="source_404_missing" for s in sources),"source_crossed_open_count_excluded":sum(s["invalid_crossed_open_rows_excluded"] for s in sources),"original_1pct_source_quality_gate_passed":sum(s["invalid_crossed_open_rows_excluded"] for s in sources)<=len(books)*D(".01"),"source_quality_status":"REJECT_FOR_PROMOTION_IF_OVER_1PCT_CROSSED_OPENS", "source_crossed_bid_ask_close_count":sum(b.bc>=b.ac for b in books.values()),"first":min(books).isoformat(),"last":max(books).isoformat(),
        "original_gzip_sha256_manifest":sources,
        "warning":"Overlapping hypothesis families; no firm rule or broker fill claims; worst H1 adverse stop fill proxy; no swap due intraday no day rollover; vendor ActiveTrader indicative quotes are not FundedNext spreads; exposed 2017-20 development",
        "scenarios":evaluate(books,years),
        "funded_approved":False,
        "real_OOS_days":0,
    }


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--start-year",type=int,default=2017)
    cli.add_argument("--end-year",type=int,default=2020)
    cli.add_argument("--workers",type=int,default=10)
    args=cli.parse_args()
    years=tuple(range(args.start_year,args.end_year+1))
    if not years or any(y not in YEARS for y in years):
        raise SystemExit("ONLY 2017-2020 previously exposed development years allowed")
    books,sources=fetch_all(years,workers=args.workers)
    result=report(books,sources,years)
    compact={k:v for k,v in result.items() if k!="original_gzip_sha256_manifest"}
    compact["manifest_sha256"]=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    print("TRILLZZ_REAL_DATA_RESULT="+json.dumps(compact,sort_keys=True))
    print("FXCM_WEEKLY_MANIFEST="+json.dumps(sources,sort_keys=True))
    print("DEVELOPMENT_SCREEN_COMPLETE_DO_NOT_TRADE")
if __name__=="__main__":
    main()
