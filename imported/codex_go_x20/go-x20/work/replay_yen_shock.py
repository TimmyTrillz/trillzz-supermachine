from collections import Counter
from datetime import date
import json
import math
import random

import numpy as np

import carry_cache
from daily_breakout import (
    BEGIN, END, COHORTS, NEW_YORK, OUTPUT, at, bootstrap, digest, load_tick_days,
    summarize_bar, utc, weekdays,
)
from replay_carry import (
    PAIRS, USDJPY, MODES, RATES_FILE, UNITS, choose, combine, orders, published_rates, summarize, trace,
)

SPEC = OUTPUT/"fx-yen-shock-spec.txt"
ORIGINAL = OUTPUT/"daily-fx-carry-results.json"
RESULT = OUTPUT/"fx-yen-shock-results.json"
MODES_USED = ("base","stress")
N_CONTROLS = 39
MAX_STATES = 600_000
SEEDS = {"jan_may":20261126,"jun_oct":20261127}


def make_filter(feed, history_days, eval_days):
    history = []
    states = {}
    eval_set = set(eval_days)
    for day in history_days:
        if day in eval_set:
            states[day] = tuple(history[-6:])
        q = feed[day]
        bar,_ = summarize_bar(day,q,monday_feed=True)
        if bar:
            history.append((day,bar[2],int(q.t[-1])))

    def selector(day, rates):
        target,source = choose(day,rates)
        lead = states[day]
        source = {**source,"baseline_target":target}
        if len(lead)<6 or (day-lead[-1][0]).days>4:
            return None,{**source,"filter":"insufficient or stale USDJPY data"}
        old,latest = lead[0],lead[-1]
        assert latest[2] < at(day,8,NEW_YORK)
        observed_return = latest[1]/old[1]-1.0
        veto = 100*latest[1] <= 98*old[1]
        source.update(filter="yen shock" if veto else "allowed",
                      five_session_usdjpy_return=observed_return,
                      quote_close_utc=utc(latest[2]),last_date=latest[0].isoformat(),
                      lookback_date=old[0].isoformat(),last_mid=latest[1]/2e6,old_mid=old[1]/2e6)
        return (None if veto else target),source
    return selector


def serial_shape(t, index):
    a,b = index[t.open.day],index[t.close.day]
    final = t.close.hour==16
    return (t.open.symbol,t.open.side,b-a+int(final),(t.close.day-t.open.day).days,final)


def shape_signature(trades, days):
    index = {d:i for i,d in enumerate(days)}
    return Counter(serial_shape(t,index) for t in trades)


def shape_rows(signature):
    return [{"symbol":p,"side":s,"active_weekdays":n,"calendar_days":d,
             "terminal_close":end,"trades":count} for (p,s,n,d,end),count in sorted(signature.items())]


def occupied_span(start,length):
    return ((1<<length)-1)<<start


def generate_controls(days, baseline, signature, original_mask, seed):
    rng = random.Random(seed)
    n = len(days)
    slots = {}
    for shape in signature:
        p,s,length,calendar,terminal = shape
        slot=[]
        for start in range(n-length+1):
            end=start+length
            if (end==n)!=terminal:
                continue
            exit_day=days[-1] if terminal else days[end]
            if (exit_day-days[start]).days!=calendar:
                continue
            if all(base==(p,s) for base in baseline[start:end]):
                mask=occupied_span(start,length)
                slot.append((start,mask,mask|(mask<<1)|(mask>>1)))
        slots[shape]=slot

    templates = sorted(signature.elements(),key=lambda s:(len(slots[s]),-s[2],s))
    used_keys = {}
    prev_match = {}
    chosen=[]
    status={"search_nodes":0,"search_restarts":1,"matched_sets_found":0,
            "candidate_calendar_skipped":0,"budget_exhausted":False,"exhaustive_search":False,
            "shape_domain_counts":[{"shape":list(s),"placements":len(slots[s])} for s in slots]}
    seen=set()

    def visit(i, used):
        status["search_nodes"]+=1
        if status["search_nodes"]>MAX_STATES:
            status["budget_exhausted"]=True
            return
        if i==len(templates):
            z=tuple(sorted((s[0],s[1],j,j+s[2]) for s,j in chosen))
            if z in seen:
                return
            seen.add(z)
            schedule=[None]*n
            for sym,side,a,b in z:
                schedule[a:b]=[(sym,side)]*(b-a)
            if schedule==original_mask:
                status["candidate_calendar_skipped"]+=1
                return
            status["matched_sets_found"]+=1
            yield schedule,z
            return

        shape=templates[i]
        sym_side=shape[:2]
        last=prev_match.get(shape,-1)
        keymask=used_keys.get(sym_side,0)
        valid=[(j,mask,touch) for j,mask,touch in slots[shape]
               if j>last and not mask&used and not touch&keymask]
        rng.shuffle(valid)
        for j,mask,_ in valid:
            prev_match[shape]=j
            used_keys[sym_side]=keymask|mask
            chosen.append((shape,j))
            yield from visit(i+1,used|mask)
            chosen.pop()
            used_keys[sym_side]=keymask
            prev_match[shape]=last
            if status["budget_exhausted"]:
                return

    return visit(0,0),status


class ReplayMemo:
    def __init__(self, tracer=trace):
        self.saved={}
        self.hits=0
        self.tracer=tracer

    def __call__(self,data,rates,trade,mode,days):
        op,cl=trade.open,trade.close
        key=(op.day,cl.day,op.symbol,op.side,mode,op.fills[mode],cl.fills[mode])
        if key in self.saved:
            self.hits+=1
            return self.saved[key]
        result=self.tracer(data,rates,trade,mode,days)
        self.saved[key]=result
        return result


def run_variant(data,rates,trades,days,memo):
    ledger=[{"pair":t.open.symbol,"direction":t.open.side,"entry":t.open.day.isoformat(),
             "exit":t.close.day.isoformat(),"exit_hour_ny":t.close.hour,"models":{}} for t in trades]
    models={}
    for mode in MODES_USED:
        models[mode],records=summarize(data,rates,trades,days,mode,memo)
        for row,detail in zip(ledger,records):
            row["models"][mode]=detail
    return models,ledger


def randomized(data,rates,days,baseline_rows,candidate_rows,candidate_trades,seed,memo):
    baseline=[x["target"] for x in baseline_rows]
    original_mask=[x["target"] for x in candidate_rows]
    desired=shape_signature(candidate_trades,days)
    pool,stats=generate_controls(days,baseline,desired,original_mask,seed)
    results=[]
    accepted=[]
    for i,(schedule,spans) in enumerate(pool,1):
        planned=dict(zip(days,schedule))
        def control(day, path_rates):
            pre,source=choose(day,path_rates)
            target=planned[day]
            assert target is None or pre==target
            return target,source

        saved={"id":f"{seed}-{i:04d}",
               "scheduled_runs":[[s,d,days[a].isoformat(),days[b-1].isoformat()] for s,d,a,b in spans]}
        try:
            fitted,_,missed=orders(data,rates,days,control)
        except ValueError as error:
            results.append({**saved,"status":"rejected","reason":str(error)})
            continue
        if missed or shape_signature(fitted,days)!=desired:
            results.append({**saved,"status":"rejected",
                            "reason":"filled exposure or turnover failed exact matching","missed":missed})
            continue
        summary,records=summarize(data,rates,fitted,days,"stress",memo)
        turnover=2*UNITS*len(fitted)
        saved.update(status="accepted",net_usd=summary["net_usd"],
                     max_drawdown_usd=summary["max_drawdown_usd"],
                     worst_risk_day_loss_usd=summary["worst_risk_day_loss_usd"],
                     financing_usd=summary["financing_usd"],commission_usd=summary["commission_usd"],
                     spot_after_spread_slippage_usd=summary["spot_after_spread_and_slippage_usd"],
                     filled_round_trips=len(fitted),turnover_base_units=turnover,
                     held_rollovers=sum(len(x["swap_entries"]) for x in records))
        assert turnover==2*UNITS*len(candidate_trades)
        results.append(saved)
        accepted.append(saved)
        if len(accepted)%10==0:
            print("controls",seed,len(accepted),"matches",len(memo.saved),"memo hits",memo.hits,flush=True)
        if len(accepted)==N_CONTROLS:
            break
    else:
        stats["exhaustive_search"]=not stats["budget_exhausted"]
    return {"seed":seed,"target_count":N_CONTROLS,"accepted_count":len(accepted),
            "draws":results,"target_signature":shape_rows(desired),"search":stats}


def distribution(values):
    if not values:
        return None
    return {key:float(v) for key,v in zip(("min","p05","median","p95","max"),
                                         np.quantile(values,[0,.05,.5,.95,1]))}


def compare_period(label, days, data, rates, selector, prior):
    memo=ReplayMemo()
    original,orig_decision,orig_missed=orders(data,rates,days,choose)
    treatments,new_decision,new_missed=orders(data,rates,days,selector)
    a,old_ledger=run_variant(data,rates,original,days,memo)
    b,new_ledger=run_variant(data,rates,treatments,days,memo)
    prev=prior["cohorts"][label]
    assert not orig_missed and len(original)==prev["trade_count"]
    assert json.loads(json.dumps(orig_decision))==prev["decisions"]
    for mode in a:
        m=prev["models"][mode]
        assert a[mode]["daily"]==m["daily"]
        assert math.isclose(a[mode]["net_usd"],m["net_usd"],abs_tol=1e-9)
        assert math.isclose(a[mode]["max_drawdown_usd"],m["max_drawdown_usd"],abs_tol=1e-9)
    print(label,"candidate",len(treatments),b["stress"]["net_usd"],"drawdown",b["stress"]["max_drawdown_usd"],flush=True)
    controls=randomized(data,rates,days,orig_decision,new_decision,treatments,SEEDS[label],memo)
    kept=[x for x in controls["draws"] if x["status"]=="accepted"]
    candidate=b["stress"]["net_usd"]
    tied_or_better=sum(x["net_usd"]>=candidate-1e-9 for x in kept)
    p=(1+tied_or_better)/(1+len(kept)) if kept else None
    daily={k:b["stress"]["daily"][k]["change_usd"]-a["stress"]["daily"][k]["change_usd"]
           for k in a["stress"]["daily"]}
    print(label,"controls",len(kept),"empirical p",p,flush=True)
    controls.update(stress_net_distribution=distribution([x["net_usd"] for x in kept]),
                    stress_drawdown_distribution=distribution([x["max_drawdown_usd"] for x in kept]),
                    equal_or_above_candidate=tied_or_better,empirical_p=p)
    return {
        "baseline":{"models":a,"trades":old_ledger,"decisions":orig_decision},
        "candidate":{"models":b,"trades":new_ledger,"decisions":new_decision,"missed_orders":new_missed},
        "controls":controls,"stressed_paired_pnl_difference_usd":sum(daily.values()),
        "stressed_paired_daily_usd":daily,"paired_daily_ci95":bootstrap(list(daily.values())),
    }


def main():
    prior=json.loads(ORIGINAL.read_text())
    assert prior["financing_archive_sha256"]==digest(RATES_FILE)
    dates=list(weekdays(BEGIN,END))
    signal_dates=list(weekdays(date(2025,12,1),END))
    data,source={},{}
    for s in (*PAIRS,USDJPY):
        data[s],source[s]=load_tick_days(s,dates,carry_cache.MONTHS,carry_cache.read)
        assert source[s]==prior["quote_archive_provenance"][s]
    usd_close,catalog=load_tick_days(USDJPY,signal_dates,[(2025,12)]+carry_cache.MONTHS,carry_cache.read)
    selector=make_filter(usd_close,signal_dates,dates)
    del usd_close
    rates=published_rates()
    cohorts={}
    for label,(start,end) in COHORTS.items():
        cohorts[label]=compare_period(label,list(weekdays(start,end)),data,rates,selector,prior)
    combined={
        key:combine({label:{"models":cl[key]["models"]} for label,cl in cohorts.items()}, MODES_USED)
        for key in ("baseline","candidate")
    }
    pair_ci=bootstrap([x for c in cohorts.values() for x in c["stressed_paired_daily_usd"].values()])
    net=combined["candidate"]["stress"]
    gates={
        "positive_base_and_stress_each_period":all(
            c["candidate"]["models"][mode]["net_usd"]>0 for c in cohorts.values() for mode in MODES_USED),
        "positive_paired_stress_uplift_each_period":all(
            c["stressed_paired_pnl_difference_usd"]>0 for c in cohorts.values()),
        "stress_drawdown_at_most_30_all_and_each":net["max_drawdown_usd"]<=30 and all(
            c["candidate"]["models"]["stress"]["max_drawdown_usd"]<=30 for c in cohorts.values()),
        "positive_candidate_stressed_ci95_lower":net["bootstrap_daily_mean_ci95_usd"][0]>0,
        "positive_paired_daily_ci95_lower":pair_ci[0]>0,
        "minimum_exact_stress_controls_each_period":all(
            c["controls"]["accepted_count"]==N_CONTROLS for c in cohorts.values()),
        "empirical_p_no_more_than_point_05_each_period":all(
            c["controls"]["empirical_p"] is not None and c["controls"]["empirical_p"]<=.05
            for c in cohorts.values()),
    }
    report={"spec_sha256":digest(SPEC),"baseline_sha256":digest(ORIGINAL),
            "verified_swap_sha256":digest(RATES_FILE),"tick_provenance":source,
            "usd_jpy_warmup_provenance":catalog[0],"models":{m:MODES[m] for m in MODES_USED},
            "cohorts":cohorts,"combined":combined,"pooled_paired_ci95":pair_ci,
            "development_gates":gates,"development_pass":all(gates.values()),
            "holdout":{"reserved":"Jan–Sep 2025","quotes_opened":False,"outcomes_run":False},
            "decision":"HOLDOUT PENDING" if all(gates.values()) else "NO CANDIDATE"}
    RESULT.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(report["decision"],gates,flush=True)


if __name__=="__main__":
    main()

