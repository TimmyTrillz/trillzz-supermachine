"""Match one non-release date per release and apply the frozen advancement screen."""
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE=Path(__file__).resolve().parent
ART=HERE/"artifacts"
sys.path.insert(0,str(HERE.parent/"event-study"))
from analyze import interval

START,END=date(2023,1,2),date(2026,11,1)
YEARS=(END-START).days/365.2425
NUMBERS=("early_pips","signed_mid_pips","executable_pips","net_pips","mfe_pips","mae_pips","entry_spread_pips")


def load():
    with (ART/"observations.csv").open(encoding="utf-8",newline="") as stream:
        rows=list(csv.DictReader(stream))
    for r in rows:
        r["weekday"]=int(r["weekday"])
        if r["status"]=="eligible":
            for key in NUMBERS:
                r[key]=float(r[key])
    return rows


def stats(items):
    result={"n":len(items)}
    for key in NUMBERS:
        measure=statistics.median if key in ("mfe_pips","mae_pips") else statistics.mean
        result[f"median_{key}" if measure==statistics.median else key]=measure([r[key] for r in items]) if items else None
    return result


def clustered(items,pairs):
    groups=defaultdict(lambda:[0,0.0,0.0])
    for obs,delta in zip(items,pairs):
        group=groups[obs["quarter"]]
        group[0]+=1
        group[1]+=obs["net_pips"]
        group[2]+=delta
    return len(groups),interval(groups)


def match(events,controls):
    pool=defaultdict(list)
    for row in controls:
        pool[(row["quarter"],row["weekday"],row["side"])].append(row)
    used=set()
    pairs=[]
    unmatched=[]
    for event in events:
        key=(event["quarter"],event["weekday"],event["side"])
        date_e=date.fromisoformat(event["date"])
        rank=lambda ctl:(abs(abs(event["early_pips"])-abs(ctl["early_pips"])),
                         abs((date_e-date.fromisoformat(ctl["date"])).days),ctl["date"])
        candidates=[c for c in pool[key] if c["date"] not in used and rank(c)[0]<=8]
        if candidates:
            picked=min(candidates,key=rank)
            used.add(picked["date"])
            pairs.append((event,picked))
        else:
            unmatched.append(event)
    return pairs,unmatched


def output_csv(path,rows,fields):
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows=load()
    by_scenario={}
    all_pairs=[]
    unmatched_rows=[]
    for scenario in ("baseline","stress"):
        releases=[r for r in rows if r["kind"]=="release" and r["scenario"]==scenario]
        events=[r for r in releases if r["status"]=="eligible"]
        controls=[r for r in rows if r["kind"]=="control" and r["scenario"]==scenario and r["status"]=="eligible"]
        pairs,unmatched=match(events,controls)
        matched_events=[e for e,_ in pairs]
        matched_controls=[c for _,c in pairs]
        deltas=[e["net_pips"]-c["net_pips"] for e,c in pairs]
        n_q,ci=clustered(matched_events,deltas)
        eligible_nq,eligible_ci=clustered(events,[0]*len(events))
        shock_balance=[abs(e["early_pips"]-c["early_pips"]) for e,c in pairs]
        by_year={}
        for year in ("2023","2024","2025","2026"):
            ye=[e for e in events if e["date"].startswith(year)]
            ym=[(e,c) for e,c in pairs if e["date"].startswith(year)]
            by_year[year]={
                "verified_releases":sum(r["date"].startswith(year) for r in releases),
                "eligible_release":stats(ye),
                "matched_release":stats([e for e,_ in ym]),
                "paired_net_delta":statistics.mean([e["net_pips"]-c["net_pips"] for e,c in ym]) if ym else None,
            }
        by_scenario[scenario]={
            "verified_release_count":len(releases),"release_status_counts":dict(Counter(r["status"] for r in releases)),
            "eligible_release_count":len(events),"eligible_control_count":len(controls),
            "matched_pairs":len(pairs),"unmatched_releases":len(unmatched),
            "observed_eligible_events_per_year":len(events)/YEARS,
            "years_for_100_eligible_events":100*YEARS/len(events) if events else None,
            "all_eligible_release":stats(events),"all_eligible_quarter_clusters":eligible_nq,
            "all_eligible_net_ci":eligible_ci["event_net"] if eligible_ci else None,
            "matched_release":stats(matched_events),"matched_control":stats(matched_controls),
            "mean_absolute_early_move_difference_pips":statistics.mean(shock_balance) if shock_balance else None,
            "paired_net_increment_pips":statistics.mean(deltas) if deltas else None,
            "matched_quarter_clusters":n_q,"matched_ci_95":ci,"overlapping_windows_within_scenario":0,
            "by_year":by_year,
        }
        for e,c in pairs:
            all_pairs.append({"scenario":scenario,"event_date":e["date"],"control_date":c["date"],
                              "quarter":e["quarter"],"weekday":e["weekday"],"side":e["side"],
                              **{f"{prefix}_{key}":r[key] for prefix,r in (("event",e),("control",c)) for key in NUMBERS},
                              "paired_net_delta_pips":round(e["net_pips"]-c["net_pips"],4)})
        unmatched_rows.extend({"scenario":scenario,"date":r["date"],"quarter":r["quarter"],"weekday":r["weekday"],
                               "side":r["side"],"early_pips":r["early_pips"],"net_pips":r["net_pips"]} for r in unmatched)
    b,s=by_scenario["baseline"],by_scenario["stress"]
    good=lambda value:value is not None and value>0
    ci=s["matched_ci_95"]
    gates={
        "annual_50_eligible_stressed_releases":s["observed_eligible_events_per_year"]>=50,
        "baseline_matched_positive_net_and_increment":good(b["matched_release"]["net_pips"]) and good(b["paired_net_increment_pips"]),
        "stress_matched_positive_net_and_increment":good(s["matched_release"]["net_pips"]) and good(s["paired_net_increment_pips"]),
        "stress_lower_confidence_bounds_positive":bool(ci and ci["event_net"][0]>0 and ci["net_difference"][0]>0),
        "at_least_eight_stress_matched_quarters":s["matched_quarter_clusters"]>=8,
        "at_least_three_stress_positive_years":sum(good(y["matched_release"]["net_pips"]) for y in s["by_year"].values())>=3,
    }
    results={"window":[str(START),str(END)],"end_exclusive":True,"primary_horizon_minutes":30,
             "calendar_ceiling_per_year":12,"calendar_ceiling_years_for_100":100/12,
             "observed_publications_per_year":b["verified_release_count"]/YEARS,
             "scenarios":by_scenario,"gates":gates,"advance_to_ea_design":all(gates.values())}
    output_csv(ART/"matched-pairs.csv",all_pairs,("scenario","event_date","control_date","quarter","weekday","side",
                *(f"{p}_{k}" for p in ("event","control") for k in NUMBERS),"paired_net_delta_pips"))
    output_csv(ART/"unmatched-releases.csv",unmatched_rows,("scenario","date","quarter","weekday","side","early_pips","net_pips"))
    (ART/"summary.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
