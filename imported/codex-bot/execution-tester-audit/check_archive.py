"""Reconcile the archived v1 Phase 1 native orders on 2025 Q1 only."""

import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys


OUT = Path(__file__).resolve().parent
STAMP = r"(2025\.0[1-3]\.\d\d \d\d:\d\d:\d\d)"
ENTRY = re.compile(STAMP + r" +market (buy|sell) ([\d.]+) EURUSD sl: ([\d.]+) tp: ([\d.]+) \(([\d.]+) / ([\d.]+)\)")
FILL = re.compile(STAMP + r" +CTrade::OrderSend: market (buy|sell) ([\d.]+) EURUSD sl: [\d.]+ tp: [\d.]+ \[done at ([\d.]+)\]")
EXIT = re.compile(STAMP + r" +market (buy|sell) ([\d.]+) EURUSD, close #\d+ \(([\d.]+) / ([\d.]+)\)")
STOP = re.compile(STAMP + r" +stop loss triggered #\d+ (buy|sell) ([\d.]+) EURUSD ([\d.]+) sl: ([\d.]+)")
D = Decimal


def read_run(journal: Path):
    active = False
    with journal.open(encoding="utf-16") as handle:
        for line in handle:
            if "AuditFile=stellar-v1-phase1-baseline.csv" in line:
                active = True
            if active and "automatic testing finished" in line:
                return
            if active and "\tCore 2\t" in line:
                event = line.split("\tCore 2\t", 1)[1].strip()
                if re.match(STAMP, event):
                    yield event


journal = Path(sys.argv[1])
lines = list(read_run(journal))
with Path(sys.argv[2]).open(newline="", encoding="utf-8-sig") as handle:
    audited = {r[3]: r for r in csv.reader(handle) if len(r) >= 14 and r[2] == "closed" and re.match(STAMP, r[3])}

entries = {m[1]: m.groups() for line in lines if (m := ENTRY.match(line))}
fills = {m[1]: D(m[4]) for line in lines if (m := FILL.match(line))}
stops = {m[1]: m.groups() for line in lines if (m := STOP.match(line))}
market_exits = {m[1]: m.groups() for line in lines if (m := EXIT.match(line))}
assert set(entries) == set(fills) == set(audited) and entries, "Archived journal and closed audit disagree on fill timestamps"

rows = []
for at, (_, side, volume, stop, target, bid, ask) in entries.items():
    volume, stop, target, bid, ask = map(D, (volume, stop, target, bid, ask))
    fill = fills[at]
    expected_quote = ask if side == "buy" else bid
    pips = abs(fill - stop) / D("0.0001")
    per_lot = pips * 10 + 19
    closed = audited[at]
    assert D(closed[5]) == fill and D(closed[7]) == stop and D(closed[8]) == volume
    exit_at, exit_price, reason = closed[0], D(closed[6]), closed[-1]
    if reason == "4":
        assert exit_at in stops and D(stops[exit_at][-1]) == stop
    if exit_at in market_exits:
        _, exit_side, _, exit_bid, exit_ask = market_exits[exit_at]
        assert exit_price == D(exit_bid if exit_side == "sell" else exit_ask)
        assert exit_side != side
    rows.append({
        "entry": at, "side": side, "bid": str(bid), "ask": str(ask), "fill": str(fill),
        "stop": str(stop), "target": str(target), "lot": str(volume), "stop_pips": float(pips),
        "planned_risk": float(volume * per_lot), "next_step_risk": float((volume + D("0.01")) * per_lot),
        "hypothetical_minimum_020_risk": float(D("0.20") * per_lot), "exit": exit_at,
        "exit_price": str(exit_price), "exit_reason": reason,
        "correct_entry_quote": fill == expected_quote,
        "correct_protection": (stop < fill < target if side == "buy" else target < fill < stop)
        and target == fill + 2 * (fill - stop) and 6 <= pips <= 25,
    })

below_cap = sum(row["planned_risk"] <= 12.50 for row in rows)
rounds_down = sum(row["next_step_risk"] > 12.50 for row in rows)
examples = {rows[0]["entry"], next(row["entry"] for row in rows if row["side"] == "sell")}
examples |= {row["exit"] for row in rows if row["entry"] in examples}
representative = [line for line in lines if line[:19] in examples and any(p.match(line) for p in (ENTRY, FILL, STOP, EXIT))]
(OUT / "archive-examples.log").write_text("\n".join(representative) + "\n", encoding="utf-8")
summary = {
    "provenance": "Existing archived MetaQuotes-Demo v1 Phase 1 journal and workspace trade audit, 2025 Q1 only",
    "count": len(rows), "buys": sum(row["side"] == "buy" for row in rows),
    "correct_entries": sum(row["correct_entry_quote"] for row in rows),
    "correct_protection": sum(row["correct_protection"] for row in rows),
    "at_or_below_planned_cap": below_cap, "next_step_above_cap": rounds_down,
    "minimum_planned_risk": min(row["planned_risk"] for row in rows),
    "maximum_planned_risk": max(row["planned_risk"] for row in rows),
    "stop_exits": sum(row["exit_reason"] == "4" for row in rows),
    "market_exits": sum(row["exit"] in market_exits for row in rows),
    "unique_entry_dates": len({row["entry"][:10] for row in rows}),
    "minimum_hypothetical_020_risk": min(row["hypothetical_minimum_020_risk"] for row in rows),
    "fills": rows,
}
(OUT / "archive-reconciliation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in summary.items() if k != "fills"}, indent=2))
