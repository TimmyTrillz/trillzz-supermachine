"""Explore printed account trajectories under additional fixed horizons and risk."""
import json
from pathlib import Path

import score
from collect import END, HERE, PROFILES, START, screen


def main():
    ledger=score.raw_ledger()
    report=[]
    scenarios=[(h,r) for h in (260,360) for r in (12.5,25.)]
    scenarios.extend((h,r) for h in (180,260) for r in (37.5,50.))
    for horizon,risk in scenarios:
        score.HORIZON=horizon
        before=len(report)
        for name,(symbol,_,__) in PROFILES.items():
            dates=list(screen.days(START[symbol],END))
            for minimum in ((.01,) if symbol=="XAUUSD" else (.01,.10)):
                runs={mode:score.replay(ledger[name,mode],dates,risk,minimum,60) for mode in score.MODES}
                split=score.SPLITS[symbol]
                stats={mode:dict(
                        first=score.statistics([r for r in ledger[name,mode] if r["date"]<split],risk,minimum),
                        second=score.statistics([r for r in ledger[name,mode] if r["date"]>=split],risk,minimum),
                        all=score.statistics(ledger[name,mode],risk,minimum))
                       for mode in score.MODES}
                repeat=any(r["fixed_passes"]>=2 or len(r["retrospectively_selected_disjoint_hits"])>=2 for r in runs.values())
                alternate={m:score.replay(ledger[name,m],dates,risk,minimum,30) for m in score.MODES} if repeat else None
                report.append(dict(setup=name,symbol=symbol,risk=risk,minimum=minimum,horizon=horizon,
                                   paths=runs,statistics=stats,inactivity_30=alternate))
        print(horizon,risk,sum(bool(r["paths"]["stress"]["passes"]) for r in report[before:]),"setups with stress hits",flush=True)
    output=dict(coverage="same historical sample as original",exploratory=True,results=report,
                hashes={p.name:score.sha(p) for p in (Path(__file__),HERE/"SENSITIVITY.md",HERE/"RESULTS.json")})
    (HERE/"SENSITIVITY.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
