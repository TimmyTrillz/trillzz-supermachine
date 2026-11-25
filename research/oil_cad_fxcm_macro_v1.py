"""One pre-specified, non-arbitrage FX macro test with REAL EIA and FXCM sources.

Causal hypothesis: Canada's crude-oil terms of trade respond to a previous
WTI weekly price change with delayed further USD/CAD adjustment.
WTI up => sell USDCAD, down => buy USDCAD on Tuesday 14:00 UTC,
exit Tuesday 16:00 UTC. Reverse control, 0/1/2 adverse pip slip per side.
EIA prices lag signal by TWELVE and NINETEEN calendar days. The stale data
is not a trading advantage claim and EIA historical revision/vintage evidence
is unavailable, so all outputs are exploratory DEVELOPMENT only.

USD base USDCAD 0.01 lot = USD1,000 NOTIONAL (maximum $1,000). No orders.
Risk proxy uses conservative H1 adverse extremes NOT broker tick fills.
"""
import argparse,hashlib,io,json
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal as D
from urllib.request import Request,urlopen
import xlrd
from research import fxcm_fixing_realdata_onepass as fx

UTC=timezone.utc
YEARS=(2017,2018,2019,2020)
EIA="https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls"
FXCM_USDCAD="https://candledata.fxcorporate.com/H1/USDCAD/{year}/{week}.csv.gz"
PIP=D(".0001")
USD_UNITS=D(1000)
FEE=D(".14")
NOTIONAL_CAP=D(1000)
PER_TRADE_CAP=D("12.50")
STOP_PIPS=D(35)
GAP_BUFFER_PIPS=D(20)
MAX_ENTRY_SPREAD=D("2.5")
SLIP=(D(0),D(1),D(2))


def get_eia():
    q=Request(EIA,headers={"User-Agent":"Mozilla/5.0 (FX macro historical research)"})
    with urlopen(q,timeout=30) as r:
        raw=r.read(900001)
    if len(raw)>900000 or raw[:4]!=b"\xd0\xcf\x11\xe0":
        raise ValueError("EIA workbook absent or not original binary XLS")
    b=xlrd.open_workbook(file_contents=raw)
    sheet=b.sheet_by_name("Data 1")
    if str(sheet.cell_value(2,0))!="Date" or "WTI" not in str(sheet.cell_value(2,1)):
        raise ValueError("unexpected EIA XLS data columns")
    data={}
    for i in range(3,sheet.nrows):
        v=sheet.cell_value(i,1)
        if not isinstance(v,(int,float)):
            continue
        serial=sheet.cell_value(i,0)
        if not isinstance(serial,(int,float)):
            raise ValueError("bad original EIA date field")
        day=xlrd.xldate_as_datetime(serial,b.datemode).date()
        if day in data:raise ValueError("duplicate EIA observation")
        data[day]=D(str(v))
    return data,hashlib.sha256(raw).hexdigest(),len(raw)


def tuesdays(years=YEARS):
    result=[]
    for y in years:
        d=date(y,1,1)
        while d.year==y:
            if d.weekday()==1: result.append(d)
            d+=timedelta(days=1)
    return result


def signal(eia,day):
    """The Thursday observations are 12 and 19 calendar days BEFORE entry.

    Both must exist. This is intended to precede normal weekly EIA archival
    publication, but archived actual 2017 timestamp/vintage is not verified.
    """
    a_day=day-timedelta(days=12)
    b_day=day-timedelta(days=19)
    assert a_day.weekday()==3 and b_day.weekday()==3
    a=eia.get(a_day)
    b=eia.get(b_day)
    if a is None or b is None or a<=0 or b<=0 or a==b:
        return None
    return -1 if a>b else 1


def pnl_dollars(books,day,direction,slip):
    dt=datetime(day.year,day.month,day.day,14,tzinfo=UTC)
    ts=int(dt.timestamp())
    one=books.get(dt)
    two=books.get(dt+timedelta(hours=1))
    exit_=books.get(dt+timedelta(hours=2))
    if one is None or two is None or exit_ is None:
        return "missing_exact_h1",None
    if one.bo<=0 or one.ao<=one.bo or (one.ao-one.bo)/PIP>MAX_ENTRY_SPREAD:
        return "invalid_or_wide_entry_spread",None
    if exit_.bo<=0 or exit_.ao<=exit_.bo:
        return "crossed_exit_quote",None
    # USD is base currency; 0.01 lot is exactly $1,000 notional.
    if USD_UNITS>NOTIONAL_CAP:
        return "notional_cap",None
    ep=one.ao+slip*PIP if direction>0 else one.bo-slip*PIP
    stop=ep-direction*STOP_PIPS*PIP
    reserve_cad=(STOP_PIPS+GAP_BUFFER_PIPS+2*slip)*PIP*USD_UNITS
    reserve=reserve_cad/(one.bo-(STOP_PIPS+GAP_BUFFER_PIPS+2*slip)*PIP)+FEE
    if reserve>PER_TRADE_CAP:
        return "risk_reserve_cap",None
    stopped=False
    exit_bid=exit_.bo
    exit_ask=exit_.ao
    for h in (one,two):
        adverse=h.bl if direction>0 else h.ah
        if (direction>0 and adverse<=stop) or (direction<0 and adverse>=stop):
            stopped=True
            # Worst adverse H1 extreme as proxy, not real quote fill.
            if direction>0:
                exit_bid=h.bl;exit_ask=max(h.ah,h.bl+PIP/10)
            else:
                exit_ask=h.ah;exit_bid=min(h.bl,h.ah-PIP/10)
            break
    ep_close=exit_bid-slip*PIP if direction>0 else exit_ask+slip*PIP
    pnl_cad=direction*(ep_close-ep)*USD_UNITS
    usd=pnl_cad/(exit_ask if pnl_cad>=0 else exit_bid)-FEE
    return "settled",{"usd":usd,"stopped":stopped,"reserve_usd":reserve,
                     "reserve_overrun":-usd>reserve,"hard_cap_exceeded":-usd>PER_TRADE_CAP}


def replay(eia,books,years=YEARS):
    days=tuesdays(years)
    out=[]
    for reverse in (False,True):
        for slip in SLIP:
            causes=Counter();events=[];annual=defaultdict(list)
            stops=res_over=hard=0
            for day in days:
                side=signal(eia,day)
                if side is None:
                    causes["missing_or_invalid_old_EIA_thursdays"]+=1
                    continue
                status,trade=pnl_dollars(books,day,side*(-1 if reverse else 1),slip)
                causes[status]+=1
                if trade:
                    events.append(trade["usd"])
                    annual[day.year].append(trade["usd"])
                    stops+=int(trade["stopped"])
                    res_over+=int(trade["reserve_overrun"])
                    hard+=int(trade["hard_cap_exceeded"])
            wins=sum((v for v in events if v>0),D(0))
            losses=-sum((v for v in events if v<0),D(0))
            out.append({
                "mechanism":"lagged_12_day_WTI_weekly_change_to_USDCAD",
                "direction":"reverse_control" if reverse else "original",
                "slippage_pips_each_side":str(slip),
                "calendar_tuesdays":len(days),"hypothetical_settled_events":len(events),
                "mean_USD_per_event":str(sum(events,D(0))/len(events)) if events else None,
                "profit_factor":str(wins/losses) if losses else None,
                "win_rate_percent":str(100*sum(v>0 for v in events)/len(events)) if events else None,
                "stops_on_adverse_H1_extreme":stops,
                "overran_modelled_reserve":res_over,"exceeded_absolute_12_50_trade_loss":hard,
                "annual_event_counts":{str(y):len(annual[y]) for y in years},
                "annual_mean_USD":{str(y):str(sum(annual[y],D(0))/len(annual[y])) if annual[y] else None for y in years},
                "rejections":dict(causes),"ACCOUNT_COMPLIANCE_SIMULATED":False})
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--start-year",type=int,default=2017)
    p.add_argument("--end-year",type=int,default=2020)
    p.add_argument("--workers",type=int,default=10)
    a=p.parse_args()
    years=tuple(range(a.start_year,a.end_year+1))
    if not years or not set(years).issubset(YEARS):
        raise SystemExit("Only pre-exposed 2017-2020 FX development years are authorized")
    wti,digest,bytes_=get_eia()
    fx.URL=FXCM_USDCAD
    books,manifest=fx.fetch_all(years,workers=a.workers)
    removed=sum(x["invalid_crossed_open_rows_excluded"] for x in manifest)
    missing=sum(x["status"]=="source_404_missing" for x in manifest)
    strict_source_gate=(removed<=D(len(books))*D(".01") and missing==0)
    scenarios=replay(wti,books,years)
    summary={
      "label":"DEVELOPMENT_ONLY_REVISED_EIA_SOURCE_AND_INDICATIVE_FXCM_H1_NO_FUNDING_GO",
      "economic_mechanism":"Canada oil exporter terms of trade, extremely delayed weekly WTI-price channel",
      "source_eia":EIA,"source_eia_sha256_original_xls":digest,
      "source_eia_bytes":bytes_,"eia_daily_observations":len(wti),
      "source_fxcm_h1_source_template":FXCM_USDCAD,
      "source_fxcm_gzip_count":sum(x["status"]=="verified_gzip" for x in manifest),
      "source_fxcm_missing_week_count":missing,
      "source_fxcm_valid_open_bars":len(books),
      "source_fxcm_crossed_open_rows_quarantined":removed,
      "source_fxcm_original_one_percent_quality_gate_pass":strict_source_gate,
      "source_fxcm_source_manifest_sha256":hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest(),
      "symbol":"USDCAD","position_base_USD_units":"1000","notional_cap_USD":"1000",
      "commission_USD_roundtrip":"0.14","modeled_stop_pips":"35",
      "2017_2020_past_already_inspected":True,
      "independent_OOS_days":0,"source_EIA_point_in_time_vintage_verification":False,
      "FundedNext_approval":False,"no_live_orders":True,
      "risk_note":"Conservative H1 adverse extremes, no actual tick path/fills, not full shared-account risk sim.",
      "scenarios":scenarios,
    }
    print("TRILLZZ_REAL_MACRO_RESULTS="+json.dumps(summary,sort_keys=True,separators=(',',':')))
    print("TRILLZZ_ORIGINAL_FXCM_GZIP_MANIFEST="+json.dumps(manifest,sort_keys=True,separators=(',',':')))
if __name__=="__main__":main()
