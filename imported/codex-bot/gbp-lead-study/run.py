"""Check synchronized formation quotes, freeze matches, then score archived EUR/USD outcomes."""

import argparse
from collections import Counter, defaultdict
from datetime import date
import importlib.util
import json
from pathlib import Path
import runpy
import sys
from statistics import mean


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "artifacts"
FX = ROOT / "cross-market-study/collect.py"
SCORER = ROOT / "pre-fix-drift-study/run.py"
spec = importlib.util.spec_from_file_location("cross_quotes", FX)
quotes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quotes)
server_clock = sys.modules["replay_ticks"].server_clock
epoch_ms = sys.modules["replay_ticks"].epoch_ms
london_stamp = sys.modules["replay_ticks"].london_stamp
from_path = runpy.run_path(str(SCORER))
checksum, write_json, describe, interval = (
    from_path[k] for k in ("checksum", "write_json", "describe", "interval")
)
AUDIT_TAPE, AUDIT_SUMMARY, CALENDAR, BOOTSTRAP = (
    from_path[k] for k in ("TAPE", "AUDIT_SUMMARY", "CALENDAR", "BOOTSTRAP")
)
SCENARIOS, YEARS, SEALED, ENTRY_STATUSES = (
    from_path[k] for k in ("SCENARIOS", "YEARS", "SEALED", "ENTRY_STATUSES")
)
INPUTS = (HERE/"PROTOCOL.md", HERE/"run.py", FX, SCORER, ROOT/"cash-open-study/collect.py",
          ROOT/"v4/replay_ticks.py", AUDIT_TAPE, AUDIT_SUMMARY, CALENDAR, BOOTSTRAP)


def write_log(name, rows):
    path = ART / name
    path.write_text("".join(json.dumps(r)+"\n" for r in rows), encoding="utf-8")
    return checksum(path)


def formation(day):
    utc = epoch_ms(london_stamp(day, 885))
    start = server_clock(day, 885)
    end = start + 900_000
    row = {"date": str(day), "utc_start_ms": utc, "broker_start_ms": start}
    for symbol, key in (("EURUSD", "eur"), ("GBPUSD", "gbp")):
        try:
            times, bid, ask = quotes.tape(symbol, start-10_000, end-1)
        except RuntimeError:
            if quotes.mt5.last_error()[0] != -4:
                raise
            row[f"{key}_ticks"] = 0
            continue
        row[f"{key}_ticks"] = len(times)
        left, right = quotes.np.searchsorted(times, [start,end])-1
        if left >= 0 and right >= 0 and times[left] >= start-10_000 and times[right] >= end-10_000:
            row[f"{key}_start_ms"], row[f"{key}_end_ms"] = int(times[left]), int(times[right])
            row[f"{key}_move_points2"] = round((bid[right]+ask[right]-bid[left]-ask[left])*100_000)
    row["joint"] = all(f"{key}_start_ms" in row for key in ("eur","gbp"))
    if row["joint"]:
        for field in ("start_ms","end_ms"):
            row[f"skew_{field}"] = abs(row[f"eur_{field}"]-row[f"gbp_{field}"])
    return row


def coverage():
    dates = [date.fromisoformat(r["date"]) for r in quotes.cash.read_csv(CALENDAR)]
    if len(dates) != 961 or dates != sorted(set(dates)) or str(dates[0]) != "2023-01-03" or str(dates[-1]) != "2026-10-30":
        raise RuntimeError("Unexpected development dates")
    mt5 = quotes.mt5
    if not mt5.initialize("C:/Program Files/MetaTrader 5/terminal64.exe", timeout=30_000):
        raise RuntimeError(mt5.last_error())
    restore = []
    try:
        account = mt5.account_info()
        if not account or account.server != "MetaQuotes-Demo":
            raise RuntimeError("Expected MetaQuotes-Demo history")
        for name in ("EURUSD", "GBPUSD"):
            symbol = mt5.symbol_info(name)
            if symbol is None or symbol.digits != 5 or symbol.trade_contract_size != 100_000:
                raise RuntimeError(f"Unexpected contract: {name}")
            if not symbol.visible:
                if not mt5.symbol_select(name, True):
                    raise RuntimeError(f"Could not access {name} quotes")
                restore.append(name)
        items = []
        for day in dates:
            items.append(formation(day))
            if len(items) % 250 == 0:
                print(f"Formation windows checked: {len(items)}", flush=True)
    finally:
        for name in restore:
            mt5.symbol_select(name, False)
        mt5.shutdown()
    ART.mkdir(exist_ok=True)
    digest = write_log("formation.jsonl", items)
    joint = [r for r in items if r["joint"]]
    def counts(rows):
        n = sum(r["joint"] for r in rows)
        return {"scheduled":len(rows), "joint":n, "rate":n/len(rows)}
    annual = {year:counts([r for r in items if r["date"].startswith(year)]) for year in YEARS}
    pooled = counts(items)
    report = {"archive_sha256":digest, "pooled":pooled, "annual":annual,
              "coverage_passed":pooled["rate"]>=.90 and all(r["rate"]>=.85 for r in annual.values())}
    if joint:
        report["skew_ms"] = {
            field:{"median":float(quotes.np.median([r[f"skew_{field}"] for r in joint])),
                   "max":max(r[f"skew_{field}"] for r in joint)}
            for field in ("start_ms","end_ms")
        }
    write_json(ART/"coverage.json", report)
    print(json.dumps(report, indent=2))


def load_coverage():
    report = json.loads((ART/"coverage.json").read_text())
    path = ART/"formation.jsonl"
    if not report["coverage_passed"] or checksum(path) != report["archive_sha256"]:
        raise RuntimeError("Formation coverage failed or changed")
    return [json.loads(line) for line in path.read_text().splitlines()]


def load_audit(preflight_only):
    if checksum(AUDIT_TAPE) != json.loads(AUDIT_SUMMARY.read_text())["windows_log_sha256"]:
        raise RuntimeError("Feasibility audit quote archive changed")
    out = {}
    with AUDIT_TAPE.open(encoding="utf-8") as stream:
        for line in stream:
            r = json.loads(line)
            if r["date"] >= SEALED:
                raise RuntimeError("Quote row outside the development seal")
            if r["london_clock"] == "15:00":
                out[r["scenario"],r["date"]] = {k:r[k] for k in ("status","entry_spread_pips") if k in r} if preflight_only else r
    return out


def match(events, controls):
    pools = defaultdict(dict)
    for r in controls:
        pools[r["quarter"],r["small"]][r["date"]] = r
    for e in events:
        pool = pools[e["quarter"],e["small"]]
        if not pool:
            continue
        d = date.fromisoformat(e["date"])
        def rank(c):
            return (abs(e["eur_move_points2"]-c["eur_move_points2"]),
                    d.weekday()!=date.fromisoformat(c["date"]).weekday(),
                    abs((d-date.fromisoformat(c["date"])).days), c["date"])
        c = min(pool.values(), key=rank)
        move_gap = rank(c)[0]
        if move_gap <= 30:
            del pool[c["date"]]
            yield {"scenario":e["scenario"], "event":e["date"], "control":c["date"],
                   "side":e["side"], "gap_pips":move_gap/20}


def preflight():
    formation_rows, tape = load_coverage(), load_audit(True)
    rows, pairs = [], []
    report = {"scenarios":{}}
    for scenario in SCENARIOS:
        events, controls = [], []
        for r in formation_rows:
            day = r["date"]
            status = tape[scenario,day]["status"]
            row = {"scenario":scenario, "date":day, "status":status if r["joint"] else "coverage_missing"}
            if r["joint"] and status in ENTRY_STATUSES:
                cal = date.fromisoformat(day)
                move = r["gbp_move_points2"]
                event = abs(move) >= 100
                row.update(quarter=f"{cal.year}Q{(cal.month-1)//3+1}", small=abs(r["eur_move_points2"])<40,
                           event=event, eur_move_points2=r["eur_move_points2"], gbp_move_points2=move)
                if event:
                    row["side"] = 1 if move>0 else -1
                    events.append(row)
                else:
                    controls.append(row)
            rows.append(row)
        selected = list(match(events,controls))
        pairs.extend(selected)
        report["scenarios"][scenario] = {
            "events":len(events), "controls":len(controls), "pairs":len(selected),
            "match_rate":len(selected)/len(events) if events else 0,
            "by_year":{y:sum(r["date"].startswith(y) for r in events) for y in YEARS},
            "small_events":sum(r["small"] for r in events),
        }
    report["passed"] = (min(report["scenarios"]["stress"]["by_year"].values())>=50
                        and all(r["match_rate"]>=.60 for r in report["scenarios"].values()))
    report["hashes"] = {"preflight-rows.jsonl":write_log("preflight-rows.jsonl", rows),
                        "pairs.jsonl":write_log("pairs.jsonl",pairs)}
    write_json(ART/"preflight.json", report)
    print(json.dumps(report, indent=2))


def score(row, side):
    move = side*(row["exit_bid"]+row["exit_ask"]-row["entry_bid"]-row["entry_ask"])/20
    entry, exit = ("entry_ask","exit_bid") if side == 1 else ("entry_bid","exit_ask")
    gross = side*(row[exit]-row[entry])/10
    return {"date":row["date"], "side":side, "midpoint_pips":move, "gross_pips":gross,
            "net_pips":round(move-row["break_even_pips"],5)}


def clustered(rows, deltas):
    clusters = {}
    for row, delta in zip(rows,deltas):
        d=date.fromisoformat(row["date"])
        totals=clusters.setdefault((d.year,(d.month-1)//3),[0,0.0,0.0])
        totals[0]+=1
        totals[1]+=row["net_pips"]
        totals[2]+=delta
    return len(clusters), interval(clusters)


def outcomes():
    load_coverage()
    pre = json.loads((ART/"preflight.json").read_text())
    if not pre["passed"]:
        raise RuntimeError("Frequency or matching gate failed before signed outcome access")
    files = {}
    for name, digest in pre["hashes"].items():
        path = ART/name
        if checksum(path) != digest:
            raise RuntimeError(f"Changed preflight artifact {name}")
        files[name] = [json.loads(line) for line in path.read_text().splitlines()]
    tape = load_audit(False)
    report = {"scenarios":{}}
    event_log, paired_log = [], []
    for scenario in SCENARIOS:
        inputs = [r for r in files["preflight-rows.jsonl"] if r["scenario"]==scenario and r.get("event")]
        records = {r["date"]:score(tape[scenario,r["date"]],r["side"]) for r in inputs if r["status"]=="usable"}
        event_log.extend({"scenario":scenario, **r} for r in records.values())
        intact, controls, deltas = [], [], []
        for p in files["pairs.jsonl"]:
            if p["scenario"]!=scenario:
                continue
            e, c = records.get(p["event"]), tape[scenario,p["control"]]
            paired = {**p,"intact":e is not None and c["status"]=="usable"}
            if paired["intact"]:
                control = score(c,p["side"])
                intact.append(e)
                controls.append(control)
                deltas.append(e["net_pips"]-control["net_pips"])
                paired.update(event_return=e, control_return=control, net_increment=deltas[-1])
            paired_log.append(paired)
        events = list(records.values())
        n, event_ci = clustered(events,[0]*len(events))
        k, pair_ci = clustered(intact,deltas)
        report["scenarios"][scenario] = {
            "events":describe(events), "paired_event":describe(intact), "paired_control":describe(controls),
            "paired_coverage":len(intact)/len(events) if events else 0,
            "paired_net":mean(deltas) if deltas else None,
            "all_event_clusters":n, "matched_clusters":k,
            "net_ci95":event_ci["event_net"] if event_ci else None,
            "paired_ci95":pair_ci["net_difference"] if pair_ci else None,
            "annual":{y:describe([e for e in events if e["date"].startswith(y)]) for y in YEARS},
            "small_moves":describe([records[r["date"]] for r in inputs if r["small"] and r["date"] in records]),
        }
    all_modes, stress = report["scenarios"].values(), report["scenarios"]["stress"]
    pos = lambda x: x is not None and x>0
    report["gates"] = {
        "annual_count":all(x["n"]>=50 for x in stress["annual"].values()),
        "both_match_rates":all(r["paired_coverage"]>=.60 for r in all_modes),
        "positive_after_costs_and_increment":all(pos(r["events"]["net_pips"]) and pos(r["paired_net"]) for r in all_modes),
        "stress_clusters":stress["matched_clusters"]>=8,
        "stress_ci":all(ci and ci[0]>0 for ci in (stress["net_ci95"],stress["paired_ci95"])),
        "stress_three_years":sum(pos(x["net_pips"]) for x in stress["annual"].values())>=3,
    }
    report["advance"] = all(report["gates"].values())
    write_log("outcomes.jsonl", event_log)
    write_log("paired-outcomes.jsonl", paired_log)
    write_json(ART/"summary.json",report)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("coverage","preflight","outcomes"))
    stage = parser.parse_args().stage
    pins = (HERE/"frozen-inputs.sha256").read_text().splitlines()
    if pins != [f"{checksum(p)}  {p.relative_to(ROOT).as_posix()}" for p in INPUTS]:
        raise RuntimeError("Frozen inputs changed")
    {"coverage":coverage,"preflight":preflight,"outcomes":outcomes}[stage]()
