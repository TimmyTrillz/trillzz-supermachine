"""Match frozen candidates and summarize paired outcomes with quarter-cluster intervals."""
import csv
import json
import random
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE=Path(__file__).resolve().parent
ART=HERE/"artifacts"
HORIZONS=(15,30,60)
START,END=date(2023,1,2),date(2026,11,1)


def load_candidates():
    groups=defaultdict(dict)
    with (ART/"candidates.csv").open(encoding="utf-8",newline="") as stream:
        for row in csv.DictReader(stream):
            for col in ("london_minute","direction","width_points","break_points","horizon","entry_server_ms"):
                row[col]=int(row[col])
            for col in ("mid_pips","executable_pips","net_pips","mfe_pips","mae_pips","entry_spread_pips"):
                row[col]=float(row[col])
            key=tuple(row[k] for k in ("scenario","day","london_minute"))
            if row["horizon"] in groups[key]:
                raise ValueError(f"Duplicate candidate/horizon {key}")
            groups[key][row["horizon"]]=row
    if not groups or any(set(rows)!=set(HORIZONS) for rows in groups.values()):
        raise ValueError("Missing candidate horizons")
    return groups


def match(candidates):
    events=sorted((x for x in candidates if x[15]["kind"]=="event"),
                  key=lambda x:(x[15]["day"],x[15]["london_minute"]))
    first={}
    overlap=0
    previous=None
    for item in events:
        row=item[15]
        first.setdefault(row["day"],item)
        if previous and row["day"]==previous["day"] and row["entry_server_ms"]<previous["entry_server_ms"]+3600000:
            overlap+=1
        previous=row
    pool=defaultdict(list)
    for item in candidates:
        row=item[15]
        if row["kind"]=="control" and row["day"] not in first:
            pool[(row["quarter"],row["session"],row["direction"])].append(item)
    pairs,unmatched,used=[],[],set()
    for item in first.values():
        e=item[15]
        stratum=(e["quarter"],e["session"],e["direction"])
        choices=[]
        for control in pool[stratum]:
            c=control[15]
            time_diff=abs(e["london_minute"]-c["london_minute"])
            width_diff=abs(e["width_points"]-c["width_points"])
            break_diff=abs(e["break_points"]-c["break_points"])
            if c["day"] in used or time_diff>15 or width_diff>60 or break_diff>30:
                continue
            date_diff=abs((date.fromisoformat(e["day"])-date.fromisoformat(c["day"])).days)
            choices.append(((width_diff+break_diff,time_diff,date_diff,c["day"],c["london_minute"]),control))
        if choices:
            _,hit=min(choices,key=lambda choice:choice[0])
            used.add(hit[15]["day"])
            pairs.append((item,hit))
        else:
            unmatched.append(item)
    return events,list(first.values()),pairs,unmatched,overlap,sum(map(len,pool.values()))


def avg(values):
    return round(statistics.mean(values),4) if values else None


def desc(rows):
    return {
        "n":len(rows),
        **{k:avg([r[k] for r in rows]) for k in ("mid_pips","executable_pips","net_pips","entry_spread_pips")},
        **{f"median_{k}":round(statistics.median(r[k] for r in rows),4) if rows else None
           for k in ("mfe_pips","mae_pips")},
    }


def interval(data):
    if len(data)<2:
        return None
    rng=random.Random(20261126)
    values=list(data.values())
    estimates=[]
    for _ in range(2000):
        selected=rng.choices(values,k=len(values))
        count=sum(row[0] for row in selected)
        estimates.append(tuple(sum(row[i] for row in selected)/count for i in (1,2)))
    ordered=[sorted(row[i] for row in estimates) for i in (0,1)]
    return {key:[round(values[49],4),round(values[1949],4)]
            for key,values in zip(("event_net","net_difference"),ordered)}


def pair_stats(pairs,horizon,with_ci=False):
    ev=[e[horizon] for e,_ in pairs]
    ctl=[c[horizon] for _,c in pairs]
    differences=[e["net_pips"]-c["net_pips"] for e,c in zip(ev,ctl)]
    result={"event":desc(ev),"control":desc(ctl),"paired_net_delta_pips":avg(differences)}
    if with_ci:
        grouped=defaultdict(lambda:[0,0.0,0.0])
        for item,delta in zip(ev,differences):
            cluster=grouped[item["quarter"]]
            cluster[0]+=1
            cluster[1]+=item["net_pips"]
            cluster[2]+=delta
        result["quarter_clusters"]=len(grouped)
        result["quarter_bootstrap_95"]=interval(grouped)
    return result


def report(groups):
    out={}
    pair_rows=[]
    unmatched_rows=[]
    for scenario in ("baseline","stress"):
        candidates=[rows for key,rows in groups.items() if key[0]==scenario]
        all_events,first,pairs,unmatched,overlap,pool_count=match(candidates)
        event_year=lambda items:dict(sorted(Counter(item[15]["day"][:4] for item in items).items()))
        base=[(e[15],c[15]) for e,c in pairs]
        pace=len(first)*365.2425/(END-START).days
        item={
            "all_eligible_events":len(all_events),"first_event_days":len(first),
            "adjacent_same_day_overlapping_event_windows":overlap,
            "eligible_control_candidates":sum(x[15]["kind"]=="control" for x in candidates),
            "controls_from_non_event_dates":pool_count,"pairs":len(pairs),
            "unmatched_events":len(unmatched),"annualized_first_events":round(pace,2),
            "years_for_100_first_events":round(100/pace,2) if pace else None,
            "match_balance":{
                f"mean_absolute_{label}":avg([abs(e[field]-c[field])/unit for e,c in base])
                for label,field,unit in (("width_pips","width_points",10),("overshoot_pips","break_points",10),
                                         ("clock_minutes","london_minute",1),("entry_spread_pips","entry_spread_pips",1))
            },
            "year_counts":{"eligible":event_year(all_events),"first":event_year(first),
                           "matched":event_year([e for e,_ in pairs])},
            "first_event_day_returns":{str(h):desc([e[h] for e in first]) for h in HORIZONS},
            "horizons":{str(h):pair_stats(pairs,h,with_ci=True) for h in HORIZONS},
            "by_year":{}, "by_session":{},
        }
        for name,field,labels in (("by_year","day",("2023","2024","2025","2026")),
                                   ("by_session","session",("morning","overlap"))):
            for label in labels:
                part=[p for p in pairs if p[0][15][field].startswith(label)]
                item[name][label]={str(h):pair_stats(part,h) for h in HORIZONS}
        for i,(e,c) in enumerate(pairs,1):
            for minutes in HORIZONS:
                pair_rows.append({"scenario":scenario,"pair":i,"horizon":minutes,
                                  **{f"{kind}_{field}":rows[minutes][field]
                                     for kind,rows in (("event",e),("control",c))
                                     for field in ("day","quarter","session","london_minute","direction","width_points",
                                                   "break_points","entry_spread_pips","mid_pips","executable_pips",
                                                   "net_pips","mfe_pips","mae_pips")},
                                  "paired_net_delta_pips":round(e[minutes]["net_pips"]-c[minutes]["net_pips"],4)})
        unmatched_rows.extend({"scenario":scenario,**{k:r[15][k] for k in
                              ("day","quarter","session","london_minute","direction","width_points","break_points")}}
                              for r in unmatched)
        out[scenario]=item
    return out,pair_rows,unmatched_rows


def write_csv(path, rows):
    if rows:
        with path.open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


def main():
    scenarios,pairs,unmatched=report(load_candidates())
    baseline,stress=(scenarios[m]["horizons"]["30"] for m in ("baseline","stress"))
    positive=lambda value:value is not None and value>0
    ci=stress["quarter_bootstrap_95"]
    gate={
        "baseline_positive_net_and_delta":positive(baseline["event"]["net_pips"]) and positive(baseline["paired_net_delta_pips"]),
        "stress_positive_net_and_delta":positive(stress["event"]["net_pips"]) and positive(stress["paired_net_delta_pips"]),
        "stress_95_lower_bounds_above_zero":bool(ci and ci["event_net"][0]>0 and ci["net_difference"][0]>0),
        "eight_stressed_quarters":stress["quarter_clusters"]>=8,
        "three_positive_stressed_years":sum(positive(r["30"]["event"]["net_pips"])
                                             for r in scenarios["stress"]["by_year"].values())>=3,
        "minimum_stressed_frequency":scenarios["stress"]["annualized_first_events"]>=50,
    }
    result={"window":[str(START),str(END)],"end_is_exclusive":True,"primary_horizon_minutes":30,
            "analysis_classification":"development","scenarios":scenarios,
            "gates":gate,"advance_to_ea_design":all(gate.values())}
    (ART/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    write_csv(ART/"matched-horizons.csv",pairs)
    write_csv(ART/"unmatched-events.csv",unmatched)
    for scenario,item in scenarios.items():
        print(scenario,item["all_eligible_events"],item["first_event_days"],item["pairs"],item["annualized_first_events"])
        print([(h,s["event"]["net_pips"],s["control"]["net_pips"],s["paired_net_delta_pips"]) for h,s in item["horizons"].items()])
    print(gate)


if __name__=="__main__":
    main()
