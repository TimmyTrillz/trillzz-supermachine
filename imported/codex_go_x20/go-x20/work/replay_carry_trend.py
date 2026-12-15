from datetime import date, timedelta
import json
import math

import carry_cache
from daily_breakout import (
    BEGIN, COHORTS, END, NEW_YORK, OUTPUT, at, bootstrap, digest, load_tick_days, summarize_bar, utc, weekdays,
)
from replay_carry import PAIRS, USDJPY, MODES, RATES_FILE, choose, combine, orders, published_rates, summarize

WARMUP_MONTHS=[(2025, m) for m in (10,11,12)]
WARMUP_START=date(2025,10,1)
ORIGINAL=OUTPUT/"daily-fx-carry-results.json"
SPEC=OUTPUT/"daily-fx-carry-trend-spec.txt"


def build_selector(data, history_days, eval_days):
    # Compute every decision from closes only appended after that day's cutoff.
    history={symbol:[] for symbol in PAIRS}
    eligible=set(eval_days)
    views={}
    for day in history_days:
        if day in eligible:
            views[day] = {symbol:tuple(history[symbol][-50:]) for symbol in PAIRS}
        for symbol in PAIRS:
            q=data[symbol][day]
            bar,_=summarize_bar(day,q,monday_feed=True)
            if bar is not None:
                history[symbol].append((day,bar[2],int(q.t[-1])))

    def selector(day,rates):
        winner,source=choose(day,rates)
        if not winner:
            return None,{**source,"carry_winner":None,"trend_filter":"carry in cash"}
        symbol,side=winner
        closes=views[day][symbol]
        result={**source,"carry_winner":winner,"eligible_closes":len(closes)}
        if len(closes)<50 or (day-closes[-1][0]).days>4:
            return None,{**result,"trend_filter":"insufficient or stale trend data"}
        last_day,last_close,observed=closes[-1]
        assert observed<at(day,8,NEW_YORK)
        close_sum=sum(x[1] for x in closes)
        allow=(50*last_close-close_sum)*side>0
        result.update(trend_filter="allowed" if allow else "trend veto",
                      trend_bar_date=last_day.isoformat(),trend_quote_utc=utc(observed),
                      last_midclose=last_close/2e6,sma_50=close_sum/(100e6),
                      lookback_closes=[[d.isoformat(), price/2e6] for d,price,_ in closes])
        return (winner if allow else None),result
    return selector


def replay(data,rates,selector,original=None):
    cohorts={}
    for label,(start,end) in COHORTS.items():
        days=list(weekdays(start,end))
        trades,decision,missed=orders(data,rates,days,selector)
        ledger=[{"symbol":t.open.symbol,"side":t.open.side,
                 "entry_day":t.open.day.isoformat(),"exit_day":t.close.day.isoformat(),
                 "exit_hour_ny":t.close.hour,"entry_decision_rate":t.source,"models":{}}
                for t in trades]
        modes={}
        for mode in MODES:
            result,details=summarize(data,rates,trades,days,mode)
            modes[mode]=result
            for t,m in zip(ledger,details):
                t["models"][mode]=m
            if original is not None:
                prior=original["cohorts"][label]["models"][mode]
                for field in ("net_usd","financing_usd","commission_usd","max_drawdown_usd",
                              "worst_risk_day_loss_usd","spot_after_spread_and_slippage_usd"):
                    assert math.isclose(prior[field],result[field],abs_tol=1e-9),(label,mode,field)
                assert result["daily"]==prior["daily"]
        if original is not None:
            prior=original["cohorts"][label]
            assert len(ledger)==prior["trade_count"]
            assert json.loads(json.dumps(decision))==prior["decisions"]
            assert ledger==prior["ledger"]
            assert missed==prior["missed_intents"]
        cohorts[label] = {"trade_count":len(trades),"ledger":ledger,"decisions":decision,
                          "missed_intents":missed,"models":modes}
        verdict="original" if original is not None else "trend"
        print(verdict,label,len(trades),[(name,round(modes[name]["net_usd"],4),
                         round(modes[name]["max_drawdown_usd"],4)) for name in MODES],flush=True)
    full=combine(cohorts)
    checks={
        "base_and_stress_positive_each_block":all(
            c["models"][m]["net_usd"]>0 for c in cohorts.values() for m in ("base","stress")),
        "stressed_drawdown_at_most_30_usd":full["stress"]["max_drawdown_usd"]<=30,
        "positive_stress_lower_confidence_bound":full["stress"]["bootstrap_daily_mean_ci95_usd"][0]>0,
    }
    return {"cohorts":cohorts,"full":full,"gates":checks,"passes":all(checks.values())}


def deltas(original,trend):
    comparison={}
    all_daily=[]
    for label in COHORTS:
        a,b=original["cohorts"][label],trend["cohorts"][label]
        x,y=a["models"]["stress"],b["models"]["stress"]
        assert x["daily"].keys()==y["daily"].keys()
        diff=[y["daily"][d]["change_usd"]-x["daily"][d]["change_usd"] for d in x["daily"]]
        all_daily.extend(diff)
        comparison[label]={"trade_difference":b["trade_count"]-a["trade_count"],
                           "stress_net_delta":y["net_usd"]-x["net_usd"],
                           "stress_drawdown_delta":y["max_drawdown_usd"]-x["max_drawdown_usd"],
                           "daily_stress_difference_ci95":bootstrap(diff)}
    x,y=original["full"]["stress"],trend["full"]["stress"]
    comparison["full"]={"stress_net_delta":y["net_usd"]-x["net_usd"],
                        "stress_drawdown_delta":y["max_drawdown_usd"]-x["max_drawdown_usd"],
                        "daily_stress_difference_ci95":bootstrap(all_daily)}
    return comparison


def main():
    prior=json.loads(ORIGINAL.read_text())
    assert prior["financing_archive_sha256"]==digest(RATES_FILE)
    eval_days=list(weekdays(BEGIN,END))
    history=list(weekdays(WARMUP_START,END))
    feeds,source,warmup={}, {}, {}
    for s in (*PAIRS,USDJPY):
        if s==USDJPY:
            feeds[s],source[s]=load_tick_days(s,eval_days,carry_cache.MONTHS,carry_cache.read)
        else:
            feeds[s],meta=load_tick_days(s,history,WARMUP_MONTHS+carry_cache.MONTHS,carry_cache.read)
            warmup[s],source[s]=meta[:len(WARMUP_MONTHS)],meta[len(WARMUP_MONTHS):]
        assert source[s]==prior["quote_archive_provenance"][s]
    rates=published_rates()
    selector=build_selector(feeds,history,eval_days)
    old=replay(feeds,rates,choose,original=prior)
    new=replay(feeds,rates,selector)
    report={"spec_sha256":digest(SPEC),"original_results_sha256":digest(ORIGINAL),
            "verified_swap_sha256":digest(RATES_FILE),"2026_tick_provenance":source,
            "warmup_tick_provenance":warmup,"original_replay_reconciled":True,
            "execution_models":MODES,"original":old,"trend":new,
            "filtered_minus_original":deltas(old,new)}
    (OUTPUT/"daily-fx-carry-trend-results.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(report["filtered_minus_original"],new["gates"],flush=True)


if __name__=="__main__":
    main()

