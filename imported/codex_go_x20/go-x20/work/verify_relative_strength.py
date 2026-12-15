from collections import Counter
from datetime import date,datetime,timedelta
from decimal import Decimal
import json
import math

from daily_breakout import NEW_YORK, OUTPUT, MARKET, at, digest, weekdays
from replay_carry import RATES_FILE, UNITS
from replay_relative_strength import HOLDOUT_RATES, ORIGINAL, RESULT, SPEC

r=json.loads(RESULT.read_text())
s=json.loads(ORIGINAL.read_text())
assert r["frozen_spec_sha256"]==digest(SPEC)
assert r["swap_file_sha256"]==digest(RATES_FILE)
assert r["quote_provenance"]==s["quote_archive_provenance"]
for group in (r["quote_provenance"],r["warmup_provenance"]):
    for rows in group.values():
        for datum in rows:
            assert datum["sha256"]==digest(MARKET/datum["archive"])
rates={row["date"]:row for row in json.loads(RATES_FILE.read_text())["date_requests"]}
checked=0
for label,block in r["cohorts"].items():
    prior=s["cohorts"][label]
    base=block["baseline"]
    candidate=block["candidate"]
    crows=candidate["decisions"]
    dates=[x["date"] for x in crows]
    d=[date.fromisoformat(x) for x in dates]
    ix={j:i for i,j in enumerate(dates)}
    assert base["decisions"]==prior["decisions"]
    for mode,stats in base["models"].items():
        assert stats["daily"]==prior["models"][mode]["daily"]
        assert stats["max_drawdown_usd"]==prior["models"][mode]["max_drawdown_usd"]
    for point in crows:
        if not point["both_pairs_eligible"]:
            assert point["target"] is None
            continue
        rankings=[]
        for i,(pair,k) in enumerate(point["ranks"].items()):
            assert k["eligible_bar_count"]==21
            assert k["first_day"]<k["last_day"]<point["date"]
            assert (date.fromisoformat(point["date"])-date.fromisoformat(k["last_day"])).days<=4
            mark=datetime.fromisoformat(k["last_quote_utc"])
            assert mark.timestamp()*1000 < at(date.fromisoformat(point["date"]),8,NEW_YORK)
            ratio=Decimal(str(k["last_mid"]))/Decimal(str(k["first_mid"]))
            assert math.isclose(float(ratio)-1,k["return_20_sessions"],abs_tol=1e-12)
            rankings.append((ratio,-i,pair))
        ratio,_,winner=max(rankings)
        assert point["target"]==([winner,1] if ratio>1 else None)
    target=Counter()
    for t in candidate["trades"]:
        terminal=t["exit_hour_ny"]==16
        a,b=ix[t["entry"]],ix[t["exit"]]
        assert t["direction"]==1 and crows[a]["target"]==[t["pair"],1]
        target[(t["pair"],t["direction"],b-a+int(terminal),(d[b]-d[a]).days,terminal)]+=1
        actual=list(weekdays(d[a],d[b]-timedelta(days=1)))
        for mode,ph in t["models"].items():
            delay,resid,fee,_=r["execution_models"][mode]
            assert [q["date"] for q in ph["swap_entries"]]==[x.isoformat() for x in actual]
            roll=Decimal(0)
            for item in ph["swap_entries"]:
                ref=rates[item["date"]]
                src=ref["pairs"][t["pair"]]
                assert item["source_hash"]==ref["sha256"]
                assert item["published_days"]==src["days"]
                value=Decimal(src["longCharge"])/100
                assert math.isclose(float(value),item["usd_for_position"],abs_tol=1e-12)
                roll+=value
            yen=(ph["exit_quote"]-ph["entry_quote"]-2*resid*.01)*UNITS
            qt=ph["exit_usdjpy_ask"] if yen>=0 else ph["exit_usdjpy_bid"]
            assert math.isclose(yen/qt+float(roll)-fee,ph["net_usd"],abs_tol=1e-9)
            for time_key,k,hour in (("entry_utc",a,8),("exit_utc",b,t["exit_hour_ny"])):
                event=datetime.fromisoformat(ph[time_key])
                assert delay<=round(event.timestamp()*1000)-at(d[k],hour,NEW_YORK)<=60_000

    seen=set()
    tests=block["controls"]
    accepted=[x for x in tests["draws"] if x["status"]=="accepted"]
    for sample in tests["draws"]:
        if sample["status"]=="rejected":
            assert sample.get("reason")
            continue
        spans=tuple(tuple(z) for z in sample["scheduled_runs"])
        assert spans not in seen
        seen.add(spans)
        mask=[None]*len(d)
        firsts=set()
        shape=Counter()
        for pair,side,first,last in spans:
            assert side==1
            a,b=ix[first],ix[last]
            terminal=b+1==len(d)
            final=d[b if terminal else b+1]
            firsts.add(a)
            shape[(pair,side,b-a+1,(final-d[a]).days,terminal)]+=1
            for j in range(a,b+1):
                assert mask[j] is None and crows[j]["both_pairs_eligible"]
                mask[j]=[pair,side]
        assert mask!=[x["target"] for x in crows]
        for j in firsts:
            assert not j or mask[j]!=mask[j-1]
        assert shape==target
        assert sample["filled_round_trips"]==sum(target.values())
        assert sample["turnover_base_units"]==2*UNITS*sample["filled_round_trips"]
        assert math.isclose(sample["net_usd"],sample["spot_usd"]+sample["financing_usd"]-
                            sample["commission_usd"],abs_tol=1e-9)
    assert len(seen)==tests["accepted"]==len(accepted)
    pnl=candidate["models"]["stress"]["net_usd"]
    rank=sum(c["net_usd"]>=pnl-1e-9 for c in accepted)
    assert rank==tests["count_equal_or_better"]
    assert tests["empirical_rank_p"]==((1+rank)/(1+len(accepted)) if accepted else None)
    assert math.isclose(block["stress_pnl_uplift_usd"],pnl-base["models"]["stress"]["net_usd"],
                        abs_tol=1e-9)
    checked+=len(accepted)
    print(label,"verified",len(accepted),"matched schedules and all swap ledger joins.")
print("Audited",checked,"controls, source hashes, causal ranks, baseline replay, fee and swap postings.")

