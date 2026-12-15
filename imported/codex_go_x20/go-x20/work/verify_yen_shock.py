from collections import Counter
from datetime import date, datetime
from decimal import Decimal
import json
import math

from daily_breakout import NEW_YORK, OUTPUT, at, digest
from replay_carry import RATES_FILE, UNITS
from replay_yen_shock import ORIGINAL, RESULT, SPEC

a=json.loads(RESULT.read_text())
p=json.loads(ORIGINAL.read_text())
assert a["spec_sha256"]==digest(SPEC)
assert a["baseline_sha256"]==digest(ORIGINAL)
assert a["verified_swap_sha256"]==digest(RATES_FILE)
assert a["tick_provenance"]==p["quote_archive_provenance"]
assert a["holdout"]["quotes_opened"] is False
swap={r["date"]:r for r in json.loads(RATES_FILE.read_text())["date_requests"]}
nc=0
for label,cohort in a["cohorts"].items():
    baseline=p["cohorts"][label]
    base_rows=baseline["decisions"]
    candidate=cohort["candidate"]
    rows=candidate["decisions"]
    days=[r["date"] for r in rows]
    assert days==[r["date"] for r in base_rows]
    trade_days=[date.fromisoformat(x) for x in days]
    index={d:i for i,d in enumerate(days)}
    expected=Counter()
    for trade in candidate["trades"]:
        sym,side=trade["pair"],trade["direction"]
        term=trade["exit_hour_ny"]==16
        x,y=index[trade["entry"]],index[trade["exit"]]
        expected[(sym,side,y-x+int(term),(trade_days[y]-trade_days[x]).days,term)]+=1
        for mode,model in trade["models"].items():
            credit=Decimal(0)
            for leg in model["swap_entries"]:
                r=swap[leg["date"]]
                row=r["pairs"][sym]
                direct=Decimal(row["longCharge" if side>0 else "shortCharge"])/100
                assert leg["source_hash"]==r["sha256"]
                assert math.isclose(leg["usd_for_position"],float(direct),abs_tol=1e-12)
                credit+=direct
            assert math.isclose(model["financing_usd"],float(credit),abs_tol=1e-12)
    for fitted,base in zip(rows,base_rows,strict=True):
        assert fitted["baseline_target"]==base["target"]
        if "quote_close_utc" not in fitted:
            assert fitted["target"] is None
            continue
        assert datetime.fromisoformat(fitted["quote_close_utc"]).timestamp()*1000<at(date.fromisoformat(fitted["date"]),8,NEW_YORK)
        amt=fitted["last_mid"]/fitted["old_mid"]-1.0
        assert math.isclose(amt,fitted["five_session_usdjpy_return"],abs_tol=1e-12)
        guard=Decimal(str(fitted["last_mid"]))*100 <= Decimal(str(fitted["old_mid"]))*98
        assert fitted["target"]==(None if guard else base["target"])
    kept=cohort["controls"]
    unique=set()
    for d in kept["draws"]:
        if d["status"]=="rejected":
            assert d.get("reason")
            continue
        periods=tuple(tuple(x) for x in d["scheduled_runs"])
        assert periods not in unique
        unique.add(periods)
        assert d["filled_round_trips"]==len(candidate["trades"])
        assert d["turnover_base_units"]==len(candidate["trades"])*2*UNITS
        assert math.isclose(d["net_usd"],d["financing_usd"]-d["commission_usd"]+
                            d["spot_after_spread_slippage_usd"],abs_tol=1e-8)
        occupied=set()
        signature=Counter()
        schedule=[None]*len(days)
        for symbol,side,start,last in periods:
            x,y=index[start],index[last]
            terminal=y+1==len(days)
            exit_=trade_days[y if terminal else y+1]
            for i in range(x,y+1):
                assert i not in occupied and base_rows[i]["target"]==[symbol,side]
                occupied.add(i)
                schedule[i]=[symbol,side]
            signature[(symbol,side,y-x+1,(exit_-trade_days[x]).days,terminal)]+=1
        assert signature==expected
        assert schedule!=[q["target"] for q in rows]
        for i,item in enumerate(schedule):
            if i>0 and item is not None and item==schedule[i-1]:
                assert not any(index[p[2]]==i for p in periods)
        nc+=1
    assert len(unique)==kept["accepted_count"]
    if unique:
        ties=sum(x["net_usd"]>=candidate["models"]["stress"]["net_usd"]-1e-9
                 for x in kept["draws"] if x["status"]=="accepted")
        assert (1+ties)/(1+len(unique))==kept["empirical_p"]
    diff=candidate["models"]["stress"]["net_usd"]-baseline["models"]["stress"]["net_usd"]
    assert math.isclose(diff,cohort["stressed_paired_pnl_difference_usd"],abs_tol=1e-9)
    print(label,"exposure signature",sum(expected.values()),"trades",sum(k[2]*v for k,v in expected.items()),"active days","controls",len(unique))
print("Independently reconciled baseline, causal signal, financing and",nc,"exact randomized control calendars.")

