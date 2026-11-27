"""Audit recorded fills of the frozen Nasdaq direction router."""
import argparse
from datetime import date,timedelta
from decimal import Decimal
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = Decimal
BASE = D("5000")
COHORTS = {
    2015: ("quiet-gap", "frozen", "Fresh to router"),
    2016: ("nasdaq-regime", "routed", "Fresh to router"),
    2017: ("quiet-gap", "frozen", "Fresh to router"),
    2018: ("nasdaq-regime", "routed", "Fresh to router"),
    2019: ("nasdaq-regime", "routed", "Development diagnostic"),
    2020: ("nasdaq-regime", "routed", "Development diagnostic, partial"),
}


def decimal(value):
    return D(str(value))


def cash(value):
    return round(decimal(value), 2)


def load(year, lot):
    folder, leg, status = COHORTS[year]
    path = HERE.parent / folder / f"Q4-{year}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    use = data["accounts"][leg][lot] if leg=="routed" else data["accounts"][lot][leg]
    return path, data, use, status


def build(lot):
    quarters, winners = [], []
    for year in COHORTS:
        file, data, account, provenance = load(year, lot)
        trades = account["trades"]
        peak = BASE
        worst_marked = worst_closed = D(0)
        prior = {date.fromisoformat(account["start"]), date.fromisoformat(account["end"])}
        for index, trade in enumerate(trades):
            worst_marked = max(worst_marked, peak - decimal(trade["equity_low"]))
            closed = decimal(trade["balance"])
            peak = max(peak, closed)
            worst_closed = max(worst_closed, peak - closed)
            prior.add(date.fromisoformat(trade["date"]))
            if trade["pnl"] > 0:
                winners.append(dict(year=year,index=index,date=trade["date"],leg=trade["leg"],pnl=trade["pnl"]))
        marks = sorted(prior)
        expiry = next((a + timedelta(days=30) for a,b in zip(marks,marks[1:]) if (b-a).days>=30),None)
        recorded = sum((decimal(t["pnl"]) for t in trades), D(0))
        if abs(recorded-decimal(account["net"])) > D(".006"):
            raise ValueError(f"Recorded {year} fills do not reconcile")
        quarters.append(dict(year=year, provenance=provenance, fills=len(trades),
            net=account["net"], marked_drawdown=float(cash(worst_marked)),
            closed_drawdown=float(cash(worst_closed)), maximum_gap=account["maximum_gap"]["days"],
            expiry=str(expiry) if expiry else None, peak=account["peak"],
            quotes_with_no_route=sum(row["route"] is None for row in data["logs"]),
            source=str(file.relative_to(HERE.parent)), source_sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    winners.sort(key=lambda row: (-row["pnl"], row["date"], row["index"]))
    global_five = winners[:5]
    for q in quarters:
        year = q["year"]
        local = [row for row in winners if row["year"]==year][:5]
        removed_global = [row for row in global_five if row["year"]==year]
        q["wins_removed_in_quarter"]=len(local)
        q["net_without_quarter_top_five"]=float(cash(decimal(q["net"])-sum((decimal(r["pnl"]) for r in local), D(0))))
        q["net_without_global_top_five"]=float(cash(decimal(q["net"])-sum((decimal(r["pnl"]) for r in removed_global), D(0))))
    fresh = [q for q in quarters if q["provenance"] == "Fresh to router"]
    fresh_winners = [row for row in winners if row["year"] in {q["year"] for q in fresh}][:5]
    aggregates = {}
    for name, members, removed in (("all", quarters, global_five), ("fresh", fresh, fresh_winners)):
        net = sum((decimal(q["net"]) for q in members), D(0))
        removed_net = sum((decimal(row["pnl"]) for row in removed), D(0))
        aggregates[name] = dict(fills=sum(q["fills"] for q in members), net=float(net),
                                net_without_top_five=float(cash(net-removed_net)),
                                removed=removed)
    return dict(lot=lot, quarters=quarters, global_top_five=global_five, aggregates=aggregates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum",default="0.01",choices=("0.01","0.10"))
    args=parser.parse_args()
    result=build(args.minimum)
    print(json.dumps(result,indent=2))
