"""One frozen H1 failed-auction mechanism on already-inspected 2017-20 EV FX development bars.

Pure research, NO MT5 orders, NO broker-equivalent fills, NO alpha validation.
At CLOSED hourly bar, if price exceeded the previous 12-consecutive-hour range
and CLOSED >1 pip back inside, fade the rejected break at next hour open.
Both breached in the same hour => ambiguous chronology => abstain.
Run across AUDUSD, USDCHF, USDJPY through ONE simulated account per scenario.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta, time
from decimal import Decimal as D, InvalidOperation
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from research.fx_weekly_admission import from_epoch_seconds

UTC=timezone.utc
NY=ZoneInfo("America/New_York")
SYMBOLS=("AUDUSD","USDCHF","USDJPY")
YEARS=(2017,2018,2019,2020)
PIP={"AUDUSD":D(".0001"),"USDCHF":D(".0001"),"USDJPY":D(".01")}
HOUR=3600
LOOKBACK=12
BREAK_PIPS=D(1)
REENTRY_PIPS=D(1)
HOLD_HOURS=3
STOP_PIPS=D(40)
GAP_RESERVE_PIPS=D(20)
COMMISSION_RT=D(".14")
USD_UNITS=D(1000)
NOTIONAL_CAP=D(1000)
PER_TRADE_RISK_CAP=D("12.50")
DAY_LOSS_CAP=D(50)
EQUITY_FLOOR=D(4850)
START_EQUITY=D(5000)
SLIPPAGES=(D(0),D(1),D(2))


@dataclass(frozen=True)
class Bar:
    ts:int
    bo:D
    bh:D
    bl:D
    bc:D
    ao:D
    ah:D
    al:D
    ac:D


@dataclass(frozen=True)
class Candidate:
    ts:int
    symbol:str
    direction:int
    signal_bar_ts:int


def sha(path):
    h=sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()


def parse_ev_bundle(path, expected_sha):
    if len(expected_sha)!=64 or any(c not in "0123456789abcdef" for c in expected_sha.lower()):
        raise ValueError("64-character original bundle SHA-256 required")
    if sha(path).lower()!=expected_sha.lower():
        raise ValueError("EV development bundle checksum mismatch")
    required={f"{symbol}/H1/{year}.json.gz" for symbol in SYMBOLS for year in YEARS}
    out={s:{} for s in SYMBOLS}
    member_hashes={}
    with ZipFile(path) as z:
        if set(z.namelist()) != required | {"manifest.json"}:
            raise ValueError("unexpected EV H1 member list")
        manifest=json.loads(z.read("manifest.json"))
        if (manifest.get("source")!="https://evtradelabs.com/data"
                or not manifest.get("license") or manifest.get("failed")):
            raise ValueError("unexpected EV bundle metadata")
        for symbol in SYMBOLS:
            for year in YEARS:
                name=f"{symbol}/H1/{year}.json.gz"
                zipped=z.read(name)
                member_hashes[name]=sha256(zipped).hexdigest()
                raw=gzip.decompress(zipped)
                rows=json.loads(raw,parse_float=D)
                last=None
                if not isinstance(rows,list) or not rows:
                    raise ValueError("empty EV H1 data member")
                for r in rows:
                    t=r["ts"]
                    if type(t) is not int or t%HOUR or datetime.fromtimestamp(t,UTC).year!=year:
                        raise ValueError("invalid source UTC bar timestamp/year")
                    if last is not None and t<=last:
                        raise ValueError("duplicate or backwards hour")
                    try:
                        nums=[D(r[k]) for k in ("o","h","l","c","ao","ah","al","ac")]
                    except (KeyError,ValueError,InvalidOperation,TypeError):
                        raise ValueError("invalid source quote field") from None
                    bo,bh,bl,bc,ao,ah,al,ac=nums
                    if (not all(v.is_finite() and v>0 for v in nums)
                        or not (bl<=min(bo,bc)<=max(bo,bc)<=bh)
                        or not (al<=min(ao,ac)<=max(ao,ac)<=ah)
                        or bo>=ao or bc>=ac):
                        raise ValueError("invalid original bid/ask OHLC")
                    out[symbol][t]=Bar(t,*nums)
                    last=t
    return out,member_hashes


def signal(bars,symbol,t):
    """At t+1h, only uses bar t plus 12 complete prior contiguous hours."""
    pip=PIP[symbol]
    curr=bars.get(t)
    prior=[bars.get(t-k*HOUR) for k in range(1,LOOKBACK+1)]
    if curr is None or any(v is None for v in prior):
        return None
    ceiling=max(b.bh for b in prior)
    floor=min(b.bl for b in prior)
    rejected_high=curr.bh>=ceiling+BREAK_PIPS*pip and curr.bc<=ceiling-REENTRY_PIPS*pip
    rejected_low=curr.bl<=floor-BREAK_PIPS*pip and curr.bc>=floor+REENTRY_PIPS*pip
    if rejected_high == rejected_low:
        return None
    return Candidate(t+HOUR,symbol,-1 if rejected_high else 1,t)


def candidate_stream(books):
    candidates=[]
    counts=Counter()
    for symbol,bars in books.items():
        for t in sorted(bars):
            s=signal(bars,symbol,t)
            if s is not None:
                counts[symbol]+=1
                candidates.append(s)
    return sorted(candidates,key=lambda s:(s.ts,SYMBOLS.index(s.symbol))),dict(counts)


def risk_day(server_utc_s):
    x=datetime.fromtimestamp(server_utc_s,UTC).astimezone(NY)
    return (x.date()-timedelta(days=int(x.time()<time(17,0)))).isoformat()


def convert_quote_pnl(symbol, amount_quote, bar):
    if symbol=="AUDUSD":
        return amount_quote
    # For a loss denominator uses conservative lower-side bid.
    denominator=bar.bo if amount_quote>=0 else min(bar.bo,bar.bl)
    if denominator<=0:
        raise ValueError("missing valid USD quote-currency conversion")
    return amount_quote/denominator


def reservation_usd(symbol, entry_ask, slip):
    worst_pips=STOP_PIPS+GAP_RESERVE_PIPS+2*slip
    q_loss=worst_pips*PIP[symbol]*USD_UNITS
    if symbol=="AUDUSD":
        return q_loss+COMMISSION_RT
    # Conversion denominator is stressed lower by 20 pips (conservative).
    conversion_bid=entry_ask-(GAP_RESERVE_PIPS+slip)*PIP[symbol]
    if conversion_bid<=0:
        raise ValueError("cannot conservatively convert risk for USD-base cross")
    return q_loss/conversion_bid+COMMISSION_RT


def pnl_for_quote(symbol,side,price_in,closing_quote,slip,bar):
    exit_price=closing_quote-side*slip*PIP[symbol]
    amount_quote=side*(exit_price-price_in)*USD_UNITS
    return convert_quote_pnl(symbol,amount_quote,bar)-COMMISSION_RT


def simulate(books,all_candidates,slip,*,opposite=False):
    if slip not in SLIPPAGES:
        raise ValueError("unknown frozen slippage scenario")
    equity=START_EQUITY
    peak=equity
    min_mark_equity=equity
    max_realized_dd=D(0)
    max_intrabar_dd=D(0)
    last_closed_ts=-1
    permanent_halt=False
    day=None
    day_losses=D(0)
    paused_day=None
    rejects=Counter()
    accepted=[]
    unresolved=None
    signal_count=0
    for cand in all_candidates:
        signal_count+=1
        symbol=cand.symbol
        booksym=books[symbol]
        side=-cand.direction if opposite else cand.direction
        if permanent_halt:
            rejects["permanent_halt"]+=1
            continue
        if cand.ts<last_closed_ts:
            rejects["shared_account_overlap"]+=1
            continue
        d=risk_day(cand.ts)
        if d!=day:
            day=d;day_losses=D(0);paused_day=None
        if paused_day==d:
            rejects["daily_loss_pause"]+=1
            continue
        window=from_epoch_seconds(cand.ts,cand.ts+HOLD_HOURS*HOUR,
                                  source_to_utc_verified=True)
        if not window["admitted"]:
            rejects["pre_entry_weekend_blackout"]+=1
            continue
        if risk_day(cand.ts+HOLD_HOURS*HOUR)!=d:
            rejects["risk_day_reset_crossing"]+=1
            continue
        entry=booksym.get(cand.ts)
        if entry is None:
            rejects["missing_next_hour_entry"]+=1
            continue
        pip=PIP[symbol]
        spread=(entry.ao-entry.bo)/pip
        if spread> D(2):
            rejects["wide_entry_spread"]+=1
            continue
        # Fails cap for high exchange rates of AUDUSD; USD-base notional is
        # exactly $1000 for 1000 USD units (not 1000 USDJPY quoted in JPY).
        opened=entry.ao+slip*pip if side==1 else entry.bo-slip*pip
        notional=entry.ao*USD_UNITS if symbol=="AUDUSD" else USD_UNITS
        if notional>NOTIONAL_CAP:
            rejects["notional_over_1000"]+=1
            continue
        reserve=reservation_usd(symbol,entry.ao,slip)
        budget=min(PER_TRADE_RISK_CAP,equity*D(".0025"),DAY_LOSS_CAP-day_losses,equity-EQUITY_FLOOR)
        if reserve>budget:
            rejects["risk_reservation"]+=1
            continue
        stop=opened-side*STOP_PIPS*pip
        if side*( (entry.bo if side==1 else entry.ao)-stop)<=0:
            rejects["stop_already_crossed_at_entry"]+=1
            continue
        hit=False
        settled=False
        why=""
        end=None
        pnl=None
        for h in range(HOLD_HOURS):
            b=booksym.get(cand.ts+h*HOUR)
            if b is None:
                unresolved={"symbol":symbol,"entry_ts":cand.ts,
                            "first_missing_held_ts":cand.ts+h*HOUR}
                permanent_halt=True
                rejects["unexpected_missing_in_session_bar_with_exposure"]+=1
                break
            extreme=b.bl if side==1 else b.ah
            adverse=pnl_for_quote(symbol,side,opened,extreme,slip,b)
            min_mark_equity=min(min_mark_equity,equity+adverse)
            max_intrabar_dd=max(max_intrabar_dd,peak-(equity+adverse))
            # The account's risk gate is tripped immediately on an observed
            # conservative intrabar extreme, even if the stop isn't filled.
            if equity+adverse<EQUITY_FLOOR or day_losses+max(D(0),-adverse)>DAY_LOSS_CAP:
                permanent_halt=True
                rejects["intrabar_risk_halt"]+=1
            if side*(extreme-stop)<=0:
                pnl=adverse
                settled=True
                why="adverse_hourly_extreme_stop"
                end=b.ts+HOUR
                hit=True
                break
        if unresolved is not None:
            break
        if not settled:
            b=booksym.get(cand.ts+HOLD_HOURS*HOUR)
            if b is None:
                unresolved={"symbol":symbol,"entry_ts":cand.ts,
                            "first_missing_exit_ts":cand.ts+HOLD_HOURS*HOUR}
                permanent_halt=True
                rejects["unexpected_missing_exit_quote_with_exposure"]+=1
                break
            close=b.bo if side==1 else b.ao
            pnl=pnl_for_quote(symbol,side,opened,close,slip,b)
            settled=True;end=b.ts;why="next_hour_open_after_3h"
        equity+=pnl
        # The eventual executable exit quote can be worse than any earlier
        # held-bar extreme (for example, a gap at the scheduled exit open).
        # Include settled equity in the minimum-mark and marked-drawdown paths.
        min_mark_equity=min(min_mark_equity,equity)
        max_intrabar_dd=max(max_intrabar_dd,peak-equity)
        peak=max(peak,equity)
        max_realized_dd=max(max_realized_dd,peak-equity)
        if pnl<0:
            day_losses+=-pnl
        if day_losses>DAY_LOSS_CAP:
            paused_day=d
        if -pnl>reserve or -pnl>budget or equity<EQUITY_FLOOR:
            permanent_halt=True
            rejects["trade_loss_exceeded_reserve_or_equity_floor"]+=1
        last_closed_ts=end
        accepted.append(dict(symbol=symbol,year=datetime.fromtimestamp(cand.ts,UTC).year,
                             signal_bar_ts=cand.signal_bar_ts,entry_ts=cand.ts,
                             exit_ts=end,direction=side,
                             pnl_usd=str(pnl),exit_reason=why,
                             reserve_usd=str(reserve),equity_usd=str(equity),
                             entry_spread_pips=str(spread)))
    gains=[D(t["pnl_usd"]) for t in accepted if D(t["pnl_usd"])>0]
    losses=[-D(t["pnl_usd"]) for t in accepted if D(t["pnl_usd"])<0]
    net=sum(gains,D(0))-sum(losses,D(0))
    years={str(year):sum(t["year"]==year for t in accepted) for year in YEARS}
    return {
        "model":"H1_PRIOR_12H_FAILED_AUCTION",
        "direction":"opposite_control" if opposite else "original",
        "extra_slippage_per_side_pips":str(slip),
        "raw_signals":signal_count,
        "settled_trades":len(accepted),
        "trades_per_year":years,
        "every_year_at_least_40":all(v>=40 for v in years.values()),
        "net_usd":str(net),
        "mean_usd_per_trade":str(net/len(accepted)) if accepted else None,
        "profit_factor":str(sum(gains,D(0))/sum(losses,D(0))) if losses else None,
        "win_rate":str(D(len(gains))/len(accepted)) if accepted else None,
        "max_realized_drawdown_usd":str(max_realized_dd),
        "max_conservative_intrabar_drawdown_usd":str(max_intrabar_dd),
        "min_conservative_marked_equity_usd":str(min_mark_equity),
        "stops":sum(t["exit_reason"]=="adverse_hourly_extreme_stop" for t in accepted),
        "rejects":dict(rejects),
        "unresolved_exposure":unresolved,
        "permanent_halt":permanent_halt,
        "trades":accepted,
    }


def run(books):
    signal_list,counts=candidate_stream(books)
    records=[simulate(books,signal_list,slip,opposite=opp)
             for slip in SLIPPAGES for opp in (False,True)]
    return {
        "status":"DEVELOPMENT_ONLY_2017_2020_ALREADY_EXPOSED",
        "hypothesis":"One pre-registered previous-12-contiguous-H1-bar range sweep + failed close, single shared account across AUDUSD USDCHF USDJPY",
        "same_data_as_prior_failed_usd_lead_but_distinct_price_structure_feature":True,
        "signal_counts_per_symbol":counts,
        "signals_total":len(signal_list),
        "costs":{"roundtrip_commission_usd_at_001_lot":"0.14",
                 "slippage_pips_per_side":["0","1","2"],
                 "stops":"conservative actual adverse H1 quote extrema, intrahour order unknown"},
        "timezones":"historical EV ts recorded UTC; conservative Friday16 NY admission; risk day provisional NY17",
        "source_archive_provider_sha_verified":False,
        "broker_fill_parity":False,
        "independent_oos_days":0,
        "funded_deployment":"NO_GO",
        "runs":records,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ev-bundle",type=Path,required=True)
    p.add_argument("--bundle-sha256",required=True)
    p.add_argument("--confirm-ev-utc-schema",action="store_true")
    a=p.parse_args()
    if not a.confirm_ev_utc_schema:
        raise SystemExit("explicit historical EV source UTC schema confirmation required")
    books,members=parse_ev_bundle(a.ev_bundle,a.bundle_sha256)
    results=run(books)
    results["source_bundle_sha256"]=a.bundle_sha256.lower()
    results["original_member_sha256"]=members
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
