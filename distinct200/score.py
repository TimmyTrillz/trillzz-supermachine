"""Score the frozen 200-rule catalog against precomputed bid/ask paths."""
import ast
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import date
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from data import HERE, MARKETS, CROSS, PROFILES, screen, unit_risk

FUNCTIONS = {"abs": abs, "min": min, "max": max, "sign": lambda x: (x > 0) - (x < 0)}
SPLITS = {"AUDUSD":"2024-01-01","EURUSD":"2026-02-01","GBPUSD":"2026-05-01",
          "NZDUSD":"2026-05-01","Cross FX":"2026-06-01"}
MODEL_NAMES = tuple(screen.MODELS)


def catalog():
    family, rules = -1, []
    allowed = (ast.Expression, ast.IfExp, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.Compare,
               ast.Call, ast.Name, ast.Load, ast.Constant, ast.Tuple, ast.And, ast.Or, ast.Not,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub,
               ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq, ast.In)
    for row in (HERE/"CATALOG.txt").read_text(encoding="utf-8").splitlines():
        if not row or row.startswith("#"):
            continue
        if row.startswith("["):
            family += 1
            label = row.strip("[]")
            continue
        name, expr = row.split("|", 1)
        parsed = ast.parse(expr, mode="eval")
        nodes = list(ast.walk(parsed))
        if any(not isinstance(node, allowed) for node in nodes):
            raise ValueError(name)
        if any(isinstance(n, ast.Call) and (not isinstance(n.func, ast.Name) or n.func.id not in FUNCTIONS)
               for n in nodes):
            raise ValueError(name)
        fields = {node.id for node in nodes if isinstance(node, ast.Name)} - set(FUNCTIONS)
        rules.append(dict(id=len(rules)+1, family=family, label=label, name=name, expr=expr, fields=fields,
                          code=compile(parsed,"CATALOG.txt","eval"), profile=PROFILES[family]))
    assert len(rules) == len({r["expr"] for r in rules}) == len({r["name"] for r in rules}) == 200
    assert set(Counter(r["family"] for r in rules).values()) == {20}
    return rules


def direction(rule, features):
    if not rule["fields"] <= features.keys():
        return 0
    value = eval(rule["code"], {"__builtins__":{}, **FUNCTIONS}, features)
    return (value > 1e-9) - (value < -1e-9)


def load():
    values = {}
    for p in MARKETS:
        with gzip.open(HERE/f"{p}-WINDOWS.jsonl.gz","rt",encoding="utf-8") as archive:
            values[p]={r["date"]:r for r in map(json.loads,archive)}
        assert all(d < "2026-11-01" for d in values[p])
    values["Cross FX"] = dict.fromkeys(sorted(set.intersection(*(set(values[p]) for p in CROSS))))
    return values


def merge_features(values, stamp, target, hour, cross):
    own = values[target][stamp]["frames"].get(str(hour), {})
    if not own:
        return {}
    day = date.fromisoformat(stamp)
    features = dict(own, wd=day.weekday(), dom=day.day)
    if cross:
        for prefix, pair in zip(("x_", "y_"), (p for p in CROSS if p != target)):
            frame = values[pair][stamp]["frames"].get(str(hour), {})
            if not frame:
                return {}
            features.update((prefix+k,v) for k,v in frame.items())
        for prefix in ("", "x_", "y_"):
            for name in ("d","b","c","jump"):
                features[prefix+"r"+name]=10_000*features[prefix+name]/features[prefix+"last"]
    return features


def score_rule(rule, sleeve, markets, target):
    result = {mode:[] for mode in MODEL_NAMES}
    hour = rule["profile"][0]
    profile = "/".join(map(str,rule["profile"]))
    is_cross = sleeve == "Cross FX"
    for stamp in markets[sleeve]:
        record = markets[target][stamp]["trades"].get(profile)
        if not record:
            continue
        score = direction(rule,merge_features(markets,stamp,target,hour,is_cross))
        if not score:
            continue
        for mode, outcomes in record.items():
            result[mode].append(dict(date=stamp,side=score,control=outcomes[str(-score)]["pnl"],
                                     **outcomes[str(score)]))
    return result


def spans(dates):
    group, out = [], []
    for stamp in dates:
        day=date.fromisoformat(stamp)
        if group and (day-group[-1]).days > 5:
            out.append(group)
            group=[]
        group.append(day)
    if group:
        out.append(group)
    return out


def challenge(rows, segments, stop, idle=30):
    lookup={r["date"]:r for r in rows}
    results, p1, best = Counter(),0,0.
    for segment in segments:
        starts = len(segment)-179
        if starts <= 0:
            continue
        sequence=[(i,lookup[d.isoformat()]) for i,d in enumerate(segment) if d.isoformat() in lookup]
        offsets=[i for i,_ in sequence]
        dates=[day.toordinal() for day in segment]
        for start in range(starts):
            end=start+180
            balance, wins, quick, stage, traded, last = 5000., 0., 0., 1, 0, start
            outcome="unfinished"
            for i in range(bisect_left(offsets,start),len(sequence)):
                day,r=sequence[i]
                if day>=end:
                    break
                if dates[day]-dates[last]>=idle:
                    outcome="inactivity"
                    break
                budget=min(12.5,balance-4750-.01)
                volume=math.floor(budget/unit_risk(stop))/100
                if volume<.01:
                    continue
                scale=volume/r["volume"]
                worst=r["low"]*scale
                if worst<=-200 or balance+worst<=4600:
                    outcome="hard_breach"
                    break
                if balance+worst<=4750:
                    outcome="internal_floor"
                    break
                if worst<=-37.50:
                    outcome="internal_daily_stop"
                    break
                pnl=r["pnl"]*scale
                balance+=pnl
                last=day
                traded+=int(abs(pnl)>1e-8)
                if pnl>0:
                    wins+=pnl
                    if r["quick"]:
                        quick+=pnl
                if stage==1:
                    best=max(best,balance-5000)
                if balance>=(5400 if stage==1 else 5200) and traded>=2 and quick<.3*wins:
                    if stage==2:
                        outcome="joint_pass"
                        break
                    p1+=1
                    balance,wins,quick,stage,traded,last=5000.,0.,0.,2,0,min(day+1,end-1)
            if outcome=="unfinished" and dates[end-1]-dates[last]>=idle:
                outcome="inactivity"
            results[outcome]+=1
    return dict(starts=results.total(),phase1=p1,joint=results["joint_pass"],best_phase1=round(best,2),
                outcomes=dict(results))


def familywise(packages, markets):
    rng=np.random.default_rng(271126)
    observed=np.zeros(len(packages))
    maxima_source=np.zeros((4999,len(packages)))
    for cohort in (("AUDUSD",),("EURUSD","GBPUSD","NZDUSD","Cross FX")):
        ids=[i for i,p in enumerate(packages) if p["sleeve"] in cohort]
        dates=sorted(set().union(*({d for d in markets[s] if d>=SPLITS[s]} for s in cohort)))
        day_index={d:i for i,d in enumerate(dates)}
        centered=np.zeros((len(dates),len(ids)))
        admission=np.zeros_like(centered)
        for j,i in enumerate(ids):
            p=packages[i]
            active=[day_index[d] for d in markets[p["sleeve"]] if d>=SPLITS[p["sleeve"]]]
            a=np.zeros(len(dates))
            for row in p["rows"]["stress"]:
                if row["date"] in day_index and row["date"]>=SPLITS[p["sleeve"]]:
                    a[day_index[row["date"]]]=row["pnl"]
            sample=a[active]
            if sample.size and sample.std()>0:
                observed[i]=sample.mean()/sample.std()
                centered[active,j]=(sample-sample.mean())/sample.std()
                admission[active,j]=1
        draw=rng.integers(0,len(dates),(4999,math.ceil(len(dates)/10),1))
        sequence=((draw+np.arange(10))%len(dates)).reshape(4999,-1)[:,:len(dates)]
        frequencies=np.array([np.bincount(row,minlength=len(dates)) for row in sequence])
        maxima_source[:,ids]=(frequencies@centered)/np.maximum(1,frequencies@admission)
    null_max=maxima_source.max(axis=1)
    return [(1+int(np.count_nonzero(null_max>=x)))/5000 for x in observed]


def signature(rows):
    return hashlib.sha256(json.dumps([(r["date"],r["side"]) for r in rows],separators=(",",":")).encode()).hexdigest()


def write_files(packages, markets):
    p_values=familywise(packages,markets)
    segments={s:spans(values) for s,values in markets.items()}
    results=[]
    fields=["id","sleeve","target","mode","date","side","control","pnl","low","high","drawdown",
            "volume","entry","exit","quick","reason"]
    with gzip.open(HERE/"TRADES.csv.gz","wt",encoding="utf-8",newline="") as stream:
        audit=csv.DictWriter(stream,fieldnames=fields)
        audit.writeheader()
        for package,pvalue in zip(packages,p_values):
            s,target,r,rows=(package[k] for k in ("sleeve","target","rule","rows"))
            metrics, sims = {},{}
            for mode,trades in rows.items():
                for trade in trades:
                    audit.writerow(dict(id=r["id"],sleeve=s,target=target,mode=mode,**trade))
                split=SPLITS[s]
                metrics[mode]=dict(all=screen.metrics(trades),
                    first=screen.metrics([t for t in trades if t["date"]<split]),
                    second=screen.metrics([t for t in trades if t["date"]>=split]))
                sims[mode]=challenge(trades,segments[s],r["profile"][2])
            sample=all(m["all"]["trades"]>=100 and min(m[k]["trades"] for k in ("first","second"))>=35
                       for m in metrics.values())
            gates=dict(sample=sample, positive=all(m[k]["net"]>0 for m in metrics.values() for k in ("first","second")),
                       pf=(metrics["base"]["all"]["pf"] or 0)>=1.2, concentration=metrics["stress"]["all"]["without_top5"]>0,
                       adjusted=pvalue<=.05,
                       target=all(v["starts"] and v["joint"]/v["starts"]>=.6 and
                                  v["outcomes"].get("hard_breach",0)/v["starts"]<=.05 for v in sims.values()))
            result=dict(id=r["id"],name=r["name"],family=r["label"],sleeve=s,target=target,
                        profile=r["profile"],metrics=metrics,accounts=sims,p_adjusted=pvalue,
                        gates=gates,qualifies=all(gates.values()),
                        signature={mode:signature(trades) for mode,trades in rows.items()})
            if any(v["phase1"] for v in sims.values()):
                result["idle60"]={mode:challenge(t,segments[s],r["profile"][2],60) for mode,t in rows.items()}
            results.append(result)
            if len(results)%100==0:
                print("Scored",len(results),"market sleeves",flush=True)
    return results


def main():
    rules=catalog()
    markets=load()
    packages=[]
    for r in rules:
        if r["family"]>=8:
            assignments=[("Cross FX",target) for target in CROSS]
        else:
            assignments=[(m,m) for m in MARKETS]
        for sleeve,target in assignments:
            packages.append(dict(sleeve=sleeve,target=target,rule=r,rows=score_rule(r,sleeve,markets,target)))
    results=write_files(packages,markets)
    paths=(Path(__file__),HERE/"data.py",HERE/"CATALOG.txt",HERE/"PROTOCOL.md",HERE/"SOURCES.json",
           HERE/"TRADES.csv.gz",HERE.parent/"artifacts/stellar-news.csv")
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (HERE/"RESULTS.json").write_text(json.dumps(dict(rules=len(rules),sleeves=len(results),
        holdout_opened=False,hashes=hashes,results=results),indent=2)+"\n",encoding="utf-8")
    print(len(rules),"rules;",len(results),"sleeves;",sum(r["qualifies"] for r in results),"qualifiers")


if __name__=="__main__":
    main()
