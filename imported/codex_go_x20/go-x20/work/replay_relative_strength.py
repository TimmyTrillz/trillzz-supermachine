from collections import Counter
from datetime import date, datetime
from functools import partial
import json
import math
import random
from sys import argv

import numpy as np

import carry_cache
from carry_quote_tapes import QuoteTapeCache
from daily_breakout import (
    BEGIN, COHORTS, END, NEW_YORK, OUTPUT, at, bootstrap, digest, load_tick_days,
    summarize_bar, utc, weekdays,
)
from replay_carry import (
    MODES, PAIRS, RATES_FILE, UNITS, USDJPY, choose, combine, orders, summarize, trace,
)
from replay_yen_shock import ReplayMemo, distribution, occupied_span, run_variant, shape_rows, shape_signature

SPEC=OUTPUT/"fx-relative-strength-spec.txt"
ORIGINAL=OUTPUT/"daily-fx-carry-results.json"
RESULT=OUTPUT/"fx-relative-strength-results.json"
HOLDOUT_RESULT=OUTPUT/"fx-relative-strength-holdout-results.json"
HOLDOUT_RATES=OUTPUT/"fx-relative-strength-holdout-swaps.json"
MODELS=("base","stress")
SEEDS={"jan_may":20261126,"jun_oct":20261127,"holdout":20261128}
COUNT=39
MAX_STATES=600_000
MAX_RESTARTS=2_000


def make_strength_selector(data,history_days,test_days):
    history={symbol:[] for symbol in PAIRS}
    target_days=set(test_days)
    signals={}
    for day in history_days:
        if day in target_days:
            prior={s:history[s][-21:] for s in PAIRS}
            if any(len(x)<21 or (day-x[-1][0]).days>4 for x in prior.values()):
                signals[day]=(None,{"status":"insufficient or stale history","both_pairs_eligible":False})
            else:
                evidence={}
                ratios=[]
                for i,(s,bars) in enumerate(prior.items()):
                    old,last=bars[0],bars[-1]
                    assert last[2]<at(day,8,NEW_YORK)
                    evidence[s]={"first_day":old[0].isoformat(),"last_day":last[0].isoformat(),
                                 "last_quote_utc":utc(last[2]),
                                 "first_mid":old[1]/2e6,"last_mid":last[1]/2e6,
                                 "return_20_sessions":last[1]/old[1]-1,
                                 "eligible_bar_count":len(bars)}
                    ratios.append((last[1]/old[1],-i,s))
                ratio,_,best=max(ratios)
                winner=(best,1) if ratio>1 else None
                signals[day]=(winner,{"status":"holding positive winner" if winner else "nonpositive returns",
                                      "both_pairs_eligible":True,"ranks":evidence})
        for sym in PAIRS:
            q=data[sym][day]
            bar,_=summarize_bar(day,q,monday_feed=True)
            if bar is not None:
                history[sym].append((day,bar[2],int(q.t[-1])))

    def select(day,rates):
        return signals[day]
    return select


def random_schedules(days,eligible,target_signature,candidate_schedule,seed):
    rng=random.Random(seed)
    n=len(days)
    valid_slots={}
    for shape in target_signature:
        sym,side,length,calendar,terminal=shape
        found=[]
        for start in range(n-length+1):
            end=start+length
            if (end==n)!=terminal:
                continue
            exit_day=days[-1] if terminal else days[end]
            if (exit_day-days[start]).days!=calendar or not all(eligible[start:end]):
                continue
            mask=occupied_span(start,length)
            found.append((start,mask,mask|(mask<<1)|(mask>>1)))
        valid_slots[shape]=found
    templates=sorted(target_signature.elements(),key=lambda s:(len(valid_slots[s]),-s[2],s))
    logged=set()
    state={"nodes":0,"restarts":0,"exact_space_exhausted":False,"state_budget_exhausted":False,
           "candidate_calendar_skipped":0,"duplicate_calendars_skipped":0,
           "shape_domain_counts":[{"shape":list(s),"placements":len(rows)}
                                  for s,rows in valid_slots.items()]}

    def walk(i,used,by_pair,last_index,chosen):
        state["nodes"]+=1
        if state["nodes"]>MAX_STATES:
            state["state_budget_exhausted"]=True
            return
        if i==len(templates):
            spans=tuple(sorted(chosen))
            if spans in logged:
                state["duplicate_calendars_skipped"]+=1
                return
            logged.add(spans)
            schedule=[None]*n
            for s,d,a,b in spans:
                schedule[a:b]=[(s,d)]*(b-a)
            if schedule==candidate_schedule:
                state["candidate_calendar_skipped"]+=1
                return
            yield schedule,spans
            return
        shape=templates[i]
        pair=shape[:2]
        start_min=last_index.get(shape,-1)
        prior=by_pair.get(pair,0)
        options=[(p,m) for p,m,touch in valid_slots[shape]
                 if p>start_min and not (used&m) and not (prior&touch)]
        rng.shuffle(options)
        for p,m in options:
            yield from walk(i+1,used|m,by_pair|{pair:prior|m},
                           last_index|{shape:p},chosen+[(shape[0],shape[1],p,p+shape[2])])
            if state["state_budget_exhausted"]:
                return

    def next_calendars():
        while state["restarts"]<MAX_RESTARTS:
            state["restarts"]+=1
            trial=walk(0,0,{},{},[])
            found=next(trial,None)
            trial.close()
            if found is None:
                state["exact_space_exhausted"]=not state["state_budget_exhausted"]
                break
            yield found
    return next_calendars(),state


def run_controls(data,rates,days,candidate_decisions,trades,seed,memo):
    target=shape_signature(trades,days)
    sched=[d["target"] for d in candidate_decisions]
    eligible=[d["both_pairs_eligible"] for d in candidate_decisions]
    generated,search=random_schedules(days,eligible,target,sched,seed)
    variants,accepted=[],[]
    for i,(draw,spans) in enumerate(generated,1):
        targets=dict(zip(days,draw))
        def select(day, path_rates):
            return targets[day],{}
        row={"id":f"{seed}-{i:04d}","scheduled_runs":[
            [pair,side,days[a].isoformat(),days[b-1].isoformat()] for pair,side,a,b in spans]}
        try:
            control,_,misses=orders(data,rates,days,select)
        except ValueError as error:
            variants.append({**row,"status":"rejected","reason":str(error)})
            continue
        if misses or shape_signature(control,days)!=target:
            variants.append({**row,"status":"rejected","reason":"actual fills failed exact matching",
                             "missed_orders":misses})
            continue
        stats,details=summarize(data,rates,control,days,"stress",memo)
        row.update(status="accepted",net_usd=stats["net_usd"],
                   max_drawdown_usd=stats["max_drawdown_usd"],
                   financing_usd=stats["financing_usd"],commission_usd=stats["commission_usd"],
                   spot_usd=stats["spot_after_spread_and_slippage_usd"],
                   filled_round_trips=len(control),turnover_base_units=2*UNITS*len(control),
                   held_rollovers=sum(len(r["swap_entries"]) for r in details),
                   unmatched_quote_events=sum(r["unmatched_valuation_events"] for r in details))
        variants.append(row)
        accepted.append(row)
        if len(accepted)%10==0:
            print("controls",seed,len(accepted),"tried",i,"cached trade paths",len(memo.saved),flush=True)
        if len(accepted)==COUNT:
            break
    return {"target":COUNT,"accepted":len(accepted),"seed":seed,"draws":variants,
            "matched_holding_signature":shape_rows(target),"search":search,
            "net_distribution":distribution([x["net_usd"] for x in accepted]),
            "drawdown_distribution":distribution([x["max_drawdown_usd"] for x in accepted])}


def compare(label,days,data,rates,selector,saved=None):
    tape=QuoteTapeCache()
    memo=ReplayMemo(partial(trace,mark_path=tape))
    benchmark,base_decisions,base_misses=orders(data,rates,days,choose)
    candidate,candidate_decisions,candidate_misses=orders(data,rates,days,selector)
    old,old_ledger=run_variant(data,rates,benchmark,days,memo)
    new,new_ledger=run_variant(data,rates,candidate,days,memo)
    if saved is not None:
        assert json.loads(json.dumps(base_decisions))==saved["decisions"]
        assert len(benchmark)==saved["trade_count"]
        assert base_misses==saved["missed_intents"]
        for mode in MODELS:
            ref=saved["models"][mode]
            assert old[mode]["daily"]==ref["daily"]
            assert old[mode]["max_drawdown_usd"]==ref["max_drawdown_usd"]

    print(label,"relative-strength stress net",new["stress"]["net_usd"],
          "drawdown",new["stress"]["max_drawdown_usd"],"trades",len(candidate),flush=True)
    comparisons=run_controls(data,rates,days,candidate_decisions,candidate,SEEDS[label],memo)
    good=[x for x in comparisons["draws"] if x["status"]=="accepted"]
    better=sum(x["net_usd"]>=new["stress"]["net_usd"]-1e-9 for x in good)
    p=(1+better)/(1+len(good)) if good else None
    comparisons.update(count_equal_or_better=better,empirical_rank_p=p)
    a,b=old["stress"]["daily"],new["stress"]["daily"]
    changes={d:b[d]["change_usd"]-a[d]["change_usd"] for d in a}
    print(label,"controls",len(good),"p",p,"uplift",sum(changes.values()),flush=True)
    return {"baseline":{"models":old,"trades":old_ledger,"decisions":base_decisions,"missed":base_misses},
            "candidate":{"models":new,"trades":new_ledger,"decisions":candidate_decisions,
                         "missed":candidate_misses},"controls":comparisons,
            "stress_pnl_uplift_usd":sum(changes.values()),
            "stress_paired_daily_uplift_usd":changes,"paired_ci95":bootstrap(list(changes.values()))}


def rollup(cohorts,variant):
    models={key:{"models":c[variant]["models"]} for key,c in cohorts.items()}
    if len(models)>1:
        return combine(models,MODELS)
    c=next(iter(models.values()))["models"]
    return {m:{**{k:v for k,v in v.items() if k!="daily"},
               "bootstrap_daily_mean_ci95_usd":bootstrap([p["change_usd"] for p in v["daily"].values()])}
            for m,v in c.items()}


def decide(cohorts):
    total={v:rollup(cohorts,v) for v in ("baseline","candidate")}
    paired=bootstrap([p for c in cohorts.values() for p in c["stress_paired_daily_uplift_usd"].values()])
    stress=total["candidate"]["stress"]
    gates={
        "positive_base_stress_each":all(c["candidate"]["models"][m]["net_usd"]>0
                                        for c in cohorts.values() for m in MODELS),
        "positive_stressed_uplift_each":all(c["stress_pnl_uplift_usd"]>0 for c in cohorts.values()),
        "drawdown_at_most_30_each_and_full":stress["max_drawdown_usd"]<=30 and all(
            c["candidate"]["models"]["stress"]["max_drawdown_usd"]<=30 for c in cohorts.values()),
        "positive_absolute_ci_lower":stress["bootstrap_daily_mean_ci95_usd"][0]>0,
        "positive_paired_ci_lower":paired[0]>0,
        "control_count_39_each":all(c["controls"]["accepted"]==COUNT for c in cohorts.values()),
        "matched_p_at_most_0_05_each":all(
            c["controls"]["empirical_rank_p"] is not None and c["controls"]["empirical_rank_p"]<=.05
            for c in cohorts.values()),
    }
    return total,paired,gates


def rate_source(path):
    archive=json.loads(path.read_text())
    return {date.fromisoformat(r["date"]):r for r in archive["date_requests"]
            if r.get("same_17ny_close") and set(PAIRS)<=r["pairs"].keys()}


def load_and_run(phase,cohorts,months,warm_months,warm_start,rates_path,prior=None):
    if prior:
        assert prior["financing_archive_sha256"]==digest(rates_path)
    start=min(a for a,b in cohorts.values())
    finish=max(b for a,b in cohorts.values())
    days=list(weekdays(start,finish))
    history=list(weekdays(warm_start,finish))
    feeds,provenance,warm={},{},{}
    for sym in (*PAIRS,USDJPY):
        if sym==USDJPY:
            feeds[sym],provenance[sym]=load_tick_days(sym,days,months,carry_cache.read)
        else:
            feeds[sym],files=load_tick_days(sym,history,warm_months+months,carry_cache.read)
            warm[sym],provenance[sym]=files[:len(warm_months)],files[len(warm_months):]
        if prior:
            assert provenance[sym]==prior["quote_archive_provenance"][sym]
    rates=rate_source(rates_path)
    selector=make_strength_selector(feeds,history,days)
    results={}
    for key,(a,b) in cohorts.items():
        saved=prior["cohorts"][key] if prior else None
        results[key]=compare(key,list(weekdays(a,b)),feeds,rates,selector,saved)
    totals,pair_ci,gates=decide(results)
    advance=all(gates.values())
    report={"phase":phase,"frozen_spec_sha256":digest(SPEC),"swap_file_sha256":digest(rates_path),
            "execution_models":{m:MODES[m] for m in MODELS},"quote_provenance":provenance,
            "warmup_provenance":warm,"cohorts":results,"combined":totals,
            "paired_daily_ci95_full":pair_ci,"gates":gates,"pass":advance,
            "holdout_opened":phase=="holdout","decision":(
                ("ADVANCE" if phase=="holdout" else "HOLDOUT PENDING") if advance else "NO CANDIDATE")}
    print(report["decision"],gates,flush=True)
    return report


def main():
    if len(argv)>1 and argv[1]=="--holdout":
        dev=json.loads(RESULT.read_text())
        assert dev["pass"] and dev["frozen_spec_sha256"]==digest(SPEC)
        report=load_and_run("holdout",{"holdout":(date(2025,1,1),date(2025,9,30))},
                   [(2025,m) for m in range(1,10)],[(2024,11),(2024,12)],date(2024,11,1),
                   HOLDOUT_RATES)
        HOLDOUT_RESULT.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    else:
        prior=json.loads(ORIGINAL.read_text())
        report=load_and_run("development",COHORTS,carry_cache.MONTHS,[(2025,10),(2025,11),(2025,12)],
                   date(2025,10,1),RATES_FILE,prior)
        RESULT.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")


if __name__=="__main__":
    main()

