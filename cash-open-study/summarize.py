"""Score frozen cash-open matches and the all-event cohort, with clustered intervals."""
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

YEARS=(date(2026,11,1)-date(2023,1,2)).days/365.2425
FIELDS=("signed_mid_pips","gross_pips","net_pips","mfe_pips","mae_pips")


def read(path):
    with (ART/path).open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def describe(rows):
    result={"n":len(rows)}
    for key in FIELDS:
        func=statistics.median if key in ("mfe_pips","mae_pips") else statistics.mean
        result[key]=round(func(float(row[key]) for row in rows),5) if rows else None
    return result


def clustered(rows,deltas):
    groups=defaultdict(lambda:[0,0.0,0.0])
    for row,delta in zip(rows,deltas):
        values=groups[row["quarter"]]
        values[0]+=1
        values[1]+=float(row["net_pips"])
        values[2]+=delta
    return len(groups),interval(groups)


def overlap(rows):
    chron=sorted((int(r["entry_ms"]),int(r["exit_ms"])) for r in rows)
    return sum(a[1]>=b[0] for a,b in zip(chron,chron[1:]))


def main():
    all_rows=read("outcomes.csv")
    index={(r["scenario"],r["slot"],r["date"]):r for r in all_rows}
    frozen=read("frozen-matches.csv")
    preflight=json.loads((ART/"preflight-manifest.json").read_text())
    scenarios={}
    exported=[]
    for cost in ("baseline","stress"):
        rows=[r for r in all_rows if r["scenario"]==cost]
        open_rows=[r for r in rows if r["slot"]=="open"]
        events=[r for r in open_rows if r["status"]=="eligible"]
        controls=[r for r in rows if r["slot"]=="control" and r["status"]=="eligible"]
        m_event,m_ctl,deltas,intact=[],[],[],[]
        for pair in frozen:
            if pair["scenario"]!=cost:
                continue
            e=index[(cost,"open",pair["event_date"])]
            c=index[(cost,"control",pair["control_date"])]
            row={**pair,"event_status":e["status"],"control_status":c["status"]}
            if e["status"]==c["status"]=="eligible":
                delta=round(float(e["net_pips"])-float(c["net_pips"]),4)
                m_event.append(e)
                m_ctl.append(c)
                deltas.append(delta)
                intact.append((e,c,delta))
                row.update({f"{prefix}_{key}":d[key] for prefix,d in (("event",e),("control",c)) for key in FIELDS})
                row["net_increment_pips"]=delta
            exported.append(row)
        e_n,e_ci=clustered(events,[0]*len(events))
        p_n,p_ci=clustered(m_event,deltas)
        annual=len(events)/YEARS
        scenarios[cost]={
            "event_status_counts":dict(Counter(r["status"] for r in open_rows)),
            "preflight":preflight["scenarios"][cost],
            "all_eligible_events":describe(events),"eligible_controls":len(controls),
            "all_event_quarters":e_n,"all_event_net_ci":e_ci["event_net"] if e_ci else None,
            "intact_pairs":len(intact),"intact_match_rate":len(intact)/len(events) if events else 0,
            "matched_event":describe(m_event),"matched_control":describe(m_ctl),
            "mean_paired_net_increment_pips":round(statistics.mean(deltas),5) if deltas else None,
            "matched_quarter_clusters":p_n,"matched_ci":p_ci,
            "same_date_pairs":sum(e["date"]==c["date"] for e,c,_ in intact),
            "mean_absolute_formation_gap_pips":round(statistics.mean(
                abs(abs(int(e["move_points2"]))-abs(int(c["move_points2"])))/20 for e,c,_ in intact),5) if intact else None,
            "overlapping_hold_windows":overlap(events+controls),"annualized_events":annual,
            "years_for_100":100/annual if annual else None,
            "by_year":{str(y):{"all_events":describe([e for e in events if e["date"].startswith(str(y))]),
                              "paired_net_increment":round(statistics.mean([d for e,c,d in intact if e["date"].startswith(str(y))]),5)
                              if any(e["date"].startswith(str(y)) for e,_,_ in intact) else None}
                       for y in range(2023,2027)},
        }
    b,s=scenarios["baseline"],scenarios["stress"]
    pos=lambda x: x is not None and x>0
    gate={
        "annual_stress_events_at_least_50":s["annualized_events"]>=50,
        "both_intact_match_rates_at_least_60_percent":min(b["intact_match_rate"],s["intact_match_rate"])>=.60,
        "positive_net_and_paired_increment_both_scenarios":all(pos(x) for x in
            (b["all_eligible_events"]["net_pips"],s["all_eligible_events"]["net_pips"],
             b["mean_paired_net_increment_pips"],s["mean_paired_net_increment_pips"])),
        "stress_has_at_least_eight_matched_quarters":s["matched_quarter_clusters"]>=8,
        "stress_confidence_lower_bounds_positive":bool(s["all_event_net_ci"] and s["matched_ci"]
            and s["all_event_net_ci"][0]>0 and s["matched_ci"]["net_difference"][0]>0),
        "stress_profitable_in_at_least_three_years":sum(pos(q["all_events"]["net_pips"]) for q in s["by_year"].values())>=3,
    }
    dates=[{r["date"] for r in all_rows if r["scenario"]==cost and r["slot"]=="open" and r["status"]=="eligible"}
           for cost in ("baseline","stress")]
    result={"calendar_opportunities":preflight["calendar_dates"],"dev_cutoff_exclusive":"2026-11-01",
            "primary_horizon":30,"shared_event_dates":len(dates[0]&dates[1]),
            "scenarios":scenarios,"gates":gate,"advance_to_ea_design":all(gate.values())}
    (ART/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    fields=("scenario","event_date","control_date","quarter","move_gap_pips","event_status","control_status",
            *(f"{prefix}_{key}" for prefix in ("event","control") for key in FIELDS),"net_increment_pips")
    with (ART/"paired-outcomes.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(exported)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
