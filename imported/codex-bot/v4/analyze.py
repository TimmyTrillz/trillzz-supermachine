"""Summarize overlap development trades and apply the frozen gates."""
import csv
import json
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v2"))
from compare import replay, scenario, stats

ART = HERE/"artifacts"
START, SLICE, END = date(2023,1,2),date(2025,1,1),date(2026,11,1)


def excursions(path, start, days):
    daily = dict(days)
    moves = []
    exits = defaultdict(list)
    exit_requests = {}
    with path.open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.reader(stream):
            if len(row)<4:
                continue
            if row[2]=="exit_request":
                exit_requests[row[0]]=row[3]
            if row[2]!="closed":
                continue
            day=datetime.strptime(row[0],replay.STAMP).date()
            if not start<=day<END or daily.get(day) is None:
                continue
            moves.append((-float(row[9]),float(row[10])))
            key={"4":"stop","5":"target"}.get(row[13],exit_requests.get(row[0],"other"))
            exits[key].append(daily[day])
    return {
        "excursion_pips":{
            "median_adverse":statistics.median(x[0] for x in moves) if moves else None,
            "median_favorable":statistics.median(x[1] for x in moves) if moves else None,
            "max_adverse":max((x[0] for x in moves),default=None),
            "max_favorable":max((x[1] for x in moves),default=None),
        },
        "exit_reasons":{k:stats(v) for k,v in exits.items()},
    }


def evaluate(start):
    baseline_path,stress_path=(ART/f"overlap-{rule}.csv" for rule in ("baseline","stress"))
    variants={}
    for label,path,stress,shock in (
        ("baseline",baseline_path,False,False),("stress",stress_path,True,False),
        ("stress_missed_fills",stress_path,True,True),
    ):
        value,days=scenario(path,start,END,stress,shock)
        value.update(excursions(path,start,days))
        variants[label]=value
        if label=="baseline":
            baseline_days=days
    b,s=variants["baseline"],variants["stress"]
    pace=b["trades"]*365.2425/(END-start).days
    result={"start":str(start),"end_exclusive":str(END),**variants,
            "annualized_fills":round(pace,2),"years_for_100":round(100/pace,2) if pace else None}
    if start==SLICE:
        passed=(b["expectancy_usd"] is not None and b["expectancy_usd"]>0
                and s["expectancy_usd"] is not None and s["expectancy_usd"]>0
                and (b["profit_factor"] is None or b["profit_factor"]>=1.20))
        result["development_gate_passed"]=passed
        if passed:
            result["challenge_and_funded_development_replay"]=replay.summarize(baseline_days)
            result["stress_challenge_and_funded_development_replay"]=replay.summarize(
                scenario(stress_path,start,END,stress=True)[1])
    return result


def main():
    data={"comparable_development":evaluate(SLICE),"full_development":evaluate(START),
          "final_validation":"sealed from 2026-11-01"}
    native=ART/"native-reconciliation.json"
    if native.exists():
        data["native_reconciliation"]={k:v for k,v in json.loads(native.read_text()).items() if k!="details"}
    (ART/"summary.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    for window in ("comparable_development","full_development"):
        item=data[window]
        print(window,{rule:{key:item[rule][key] for key in
                            ("trades","net_usd","expectancy_usd","profit_factor","intraday_drawdown_usd")}
                      for rule in ("baseline","stress","stress_missed_fills")})
        print("fills per year",item["annualized_fills"],"years per 100",item["years_for_100"])


if __name__=="__main__":
    main()
