"""M59 point-in-time clock and execution coverage, with a gated bid/ask replay."""
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from zipfile import ZipFile
from zoneinfo import ZoneInfo
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SPEC = OUT / "m59-fixing-bidask-spec.txt"
DOWNLOADS = Path.home() / "Downloads"
OPUS = DOWNLOADS / "TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100"
M15 = OPUS / "HISTORICAL_DEVELOPMENT_DATA_MetaQuotesDemo_M15_2010-2024_AUDUSD_NZDUSD_EURUSD_GBPUSD.zip"
SONNET = DOWNLOADS / ("TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/"
                      "TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/SONNET_100/outputs")
SOURCE = Path(os.environ["APPDATA"]) / ("MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/"
                                       "bases/MetaQuotes-Demo/ticks")
SERVER = ZoneInfo("Europe/Helsinki")
NEW_YORK = ZoneInfo("America/New_York")
UTC = timezone.utc
PAIRS = ("EURUSD", "GBPUSD")
YEARS = (2015, 2016, 2017)
MODES = {"base": (250, .1), "stress": (1000, .3)}
COMMAND = "python -B work/m59_fixing_preflight.py"
sys.path.insert(0, str(ROOT / "work/pytkc-python"))
sys.path.insert(0, str(ROOT.parent / "go-x20/work"))
from pytkc.decoder import _classify_block, _read_header
from followup_replay import settle


def digest(data):
    return sha256(data).hexdigest()


def ms(stamp):
    return round(stamp.timestamp()*1000)


def native(day, h, m=0):
    return ms(datetime.combine(day, time(h, m), UTC))


def stamp_utc(value):
    label = datetime.fromtimestamp(int(value)/1000, UTC).replace(tzinfo=SERVER)
    return label.astimezone(UTC).isoformat(timespec="milliseconds")


def tape(blob, pair):
    # Same TKC block classification and same-size grouping as pytkc. Use
    # array decoding to avoid allocating a Python object for every quote.
    if _read_header(blob)[1] != pair:
        raise ValueError("wrong native symbol")
    view = memoryview(blob)
    groups = defaultdict(lambda: ([], []))
    for match in re.finditer(rb"\x78(?=[\x01\x5e\x9c\xda])", blob):
        start = match.start()
        try:
            raw = zlib.decompress(view[start:start+2_000_000])
        except zlib.error:
            continue
        if len(raw) < 8 or len(raw) % 8:
            continue
        kind = _classify_block(raw)
        if kind in ("timestamps", "prices"):
            groups[len(raw)][int(kind == "prices")].append(raw)
    parts = []
    for stamps, prices in groups.values():
        for t, bid, ask in zip(stamps, prices[::2], prices[1::2]):
            parts.append((np.cumsum(np.frombuffer(t, dtype="<i8")),
                          np.frombuffer(bid, dtype="<f8"), np.frombuffer(ask, dtype="<f8")))
    if not parts:
        raise ValueError("no readable tick records")
    t, bid, ask = (np.concatenate(column) for column in zip(*parts))
    valid = np.isfinite(bid) & np.isfinite(ask) & (bid > 0) & (ask >= bid)
    indices = np.flatnonzero(valid)
    indices = indices[np.argsort(t[indices], kind="stable")]
    if not len(indices):
        raise ValueError("no ordered valid bid/ask")
    return SimpleNamespace(t=t[indices], bid=bid[indices], ask=ask[indices]), int((~valid).sum())


def references(archive, pair, year):
    name = f"data/{pair}_M15_{year}.csv"
    blob = archive.read(name)
    anchors = defaultdict(list)
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8-sig")))
    for row in reader:
        label = row["server_time"]
        if label[-5:] in {"10:00", "13:00", "16:00"}:
            day = date.fromisoformat(label[:10].replace(".", "-"))
            anchors[day.month].append((native(day, int(label[-5:-3])), float(row["open"])))
    return anchors, digest(blob)


def clock_check(market, anchors):
    times, prices = np.array(anchors).T
    results = []
    for offset in range(-3, 4):
        target = times.astype(np.int64) + offset*3_600_000
        idx = np.searchsorted(market.t, target).clip(max=len(market.t)-1)
        valid = (market.t[idx] >= target) & (market.t[idx]-target <= 30_000)
        error = abs(market.bid[idx[valid]]-prices[valid]) * 10_000
        results.append({"offset_hours": offset, "compared_opens": len(error),
                        "median_error_pips": float(np.median(error)) if len(error) else None})
    centered = results[3]
    comparators = [r for r in results if r["offset_hours"] and r["compared_opens"] >= 20]
    passes = (centered["compared_opens"] >= 20 and centered["median_error_pips"] <= .5 and comparators
              and all(r["median_error_pips"] >= centered["median_error_pips"] + 1 for r in comparators))
    return bool(passes), results


def windows(day):
    close_ny = datetime.combine(day, time(17), NEW_YORK).astimezone(SERVER).replace(tzinfo=UTC)
    close = ms(close_ny)
    e_start, e_end, l_start = native(day, 9), native(day, 15, 15), native(day, 18)
    placebo_close = native(day, 8, 45)
    return {"signal_e": (-1, e_start, e_end, False),
            "signal_l": (1, l_start, close, True),
            "control_e": (-1, placebo_close-(e_end-e_start), placebo_close, False),
            "control_l": (1, placebo_close-(close-l_start), placebo_close, True)}


def coverage_check(t, start, end, hard_cutoff):
    request = end-5000 if hard_cutoff else end
    bounds = {}
    for model, (latency, _) in MODES.items():
        a, b = map(int, np.searchsorted(t, (start+latency, request+latency)))
        if a == len(t) or t[a] > start+5000:
            return None, f"{model} entry"
        if b == len(t) or t[b] > request+5000 or (hard_cutoff and t[b] >= end) or a >= b:
            return None, f"{model} exit"
        if np.diff(t[a:b+1]).max() > 3_600_000:
            return None, f"{model} gap"
        bounds[model] = (a, b)
    return bounds, "covered"


def original_roster():
    spec = (SONNET / "M59_FROZEN_SPEC.md").read_bytes()
    assert digest(spec) == (SONNET / "M59_FROZEN_SPEC.sha256").read_text().split()[0].lower()
    legs = defaultdict(set)
    with (SONNET / "M59_LEDGER.csv").open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = row["pair"], date.fromisoformat(row["server_date"][:10])
            if key[0] in PAIRS and key[1].year in YEARS:
                legs[key].add(row["leg"])
    return {key for key, found in legs.items() if len(found) == 2}, digest(spec)


def month_rows(market, days, pair, roster, month_status):
    rows = []
    for day in days:
        row = {"date": day.isoformat(), "pair": pair,
               "original_pair_day": (pair, day) in roster, "windows": {}}
        rows.append(row)
        if not row["original_pair_day"] or month_status != "verified":
            row["status"] = "original pair-day absent" if not row["original_pair_day"] else month_status
            continue
        for name, (side, start, end, cutoff) in windows(day).items():
            bounds, status = coverage_check(market.t, start, end, cutoff)
            row["windows"][name] = {"side": side, "scheduled_entry_utc": stamp_utc(start),
                                    "scheduled_end_utc": stamp_utc(end), "bounds": bounds, "status": status}
        row["signal_covered"] = all(row["windows"][k]["status"] == "covered" for k in ("signal_e", "signal_l"))
        row["status"] = ("matched" if all(w["status"] == "covered" for w in row["windows"].values())
                         else "control coverage" if row["signal_covered"] else "signal coverage")
    return rows


def summarize(rows):
    eligible = [r for r in rows if r["original_pair_day"]]
    covered = [r for r in rows if r.get("signal_covered")]
    matched = [r for r in rows if r["status"] == "matched"]
    return {"original_signal_dates": len({r["date"] for r in eligible}),
            "original_pair_days": len(eligible), "covered_signal_pair_days": len(covered),
            "matched_distinct_dates": len({r["date"] for r in matched}), "matched_pair_days": len(matched),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "window_failures": dict(Counter(k+" "+w["status"] for r in rows for k, w in r["windows"].items()
                                             if w["status"] != "covered"))}


def replay(market, row):
    market.mid = (market.bid+market.ask)/2
    legs = {}
    for name, w in row["windows"].items():
        results = {}
        for model, (_, slip) in MODES.items():
            a, b = w["bounds"][model]
            # One half-spread per quoted side, with another 50% in stress.
            extra = .25 * ((market.ask[a]-market.bid[a])+(market.ask[b]-market.bid[b]))*10_000
            outputs = settle(market, w["side"], a, b, 1.4+(extra if model == "stress" else 0), slip)
            for label, index in (("entry_time", a), ("exit_time", b)):
                outputs[label] = stamp_utc(market.t[index])
            results[model] = outputs
        legs[name] = results
    row["results"] = legs
    row["net"] = {m: sum(legs[k][m]["net"] for k in ("signal_e", "signal_l")) for m in MODES}
    row["uplift"] = {m: row["net"][m]-sum(legs[k][m]["net"] for k in ("control_e", "control_l"))
                     for m in MODES}


def save(file, data):
    (OUT / file).write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def main():
    roster, spec_hash = original_roster()
    ledger, receipts = [], []
    with ZipFile(M15) as bars:
        for year in YEARS:
            for pair in PAIRS:
                anchors, m15_hash = references(bars, pair, year)
                for month in range(1, 13):
                    day = date(year, month, 1)
                    days = []
                    while day.month == month:
                        if day.weekday() < 5:
                            days.append(day)
                        day += timedelta(days=1)
                    path = SOURCE / pair / f"{year}{month:02}.tkc"
                    receipt = {"pair": pair, "archive": path.name, "M15_sha256": m15_hash}
                    market = None
                    try:
                        blob = path.read_bytes()
                        receipt["sha256"] = digest(blob)
                        market, invalid = tape(blob, pair)
                        del blob
                        clock_ok, proof = clock_check(market, anchors[month])
                        receipt.update(invalid_quotes=invalid, raw_clock_comparison=proof,
                                       status="verified" if clock_ok else "clock unverified")
                    except (OSError, ValueError) as exc:
                        receipt.update(status="source unavailable", failure=str(exc))
                    receipts.append(receipt)
                    ledger.extend(month_rows(market, days, pair, roster, receipt["status"]))
            print(year, summarize([r for r in ledger if r["date"].startswith(str(year))]), flush=True)
    annual = {str(y): summarize([r for r in ledger if r["date"].startswith(str(y))]) for y in YEARS}
    for summary in annual.values():
        summary["matched_pair_days_shortfall"] = max(0, 200-summary["matched_pair_days"])
    periods = {"2015": annual["2015"], "2016–2017": summarize([r for r in ledger if r["date"][:4] != "2015"])}
    passes = all(not s["matched_pair_days_shortfall"] for s in annual.values())
    data = {"mechanism": "SON-M59-SPEC / M59", "decision": "PREFLIGHT PASS" if passes else "BLOCKED",
            "holdout_opened": False, "returns_opened": False, "reproduction": COMMAND,
            "annual": annual, "periods": periods, "archives": receipts, "ledger": ledger,
            "spec_sha256": digest(SPEC.read_bytes()), "original_spec_sha256": spec_hash,
            "script_sha256": digest(Path(__file__).read_bytes()),
            "prior_decisions": {"M31": "BLOCKED", "M23": "BLOCKED", "M55 v1": "SHELVED"}}
    save("m59-fixing-bidask-preflight.json", data)
    if not passes:
        return
    matched = [r for r in ledger if r["status"] == "matched"]
    sources = {(s["pair"], s["archive"]): s["sha256"] for s in receipts if s["status"] == "verified"}
    books = defaultdict(list)
    for row in matched:
        books[row["pair"], row["date"][:7].replace("-", "")+".tkc"].append(row)
    for key, rows in books.items():
        blob = (SOURCE / key[0] / key[1]).read_bytes()
        assert digest(blob) == sources[key]
        market, _ = tape(blob, key[0])
        del blob
        for row in rows:
            replay(market, row)
    weekly = defaultdict(list)
    for row in matched:
        day = date.fromisoformat(row["date"])
        weekly[day-timedelta(days=day.weekday())].append(row["net"]["base"])
    totals = np.array([sum(group) for group in weekly.values()])
    sizes = np.array([len(group) for group in weekly.values()])
    sample = np.random.default_rng(20261126).integers(0, len(totals), size=(4000, len(totals)))
    ci = np.quantile(totals[sample].sum(axis=1)/sizes[sample].sum(axis=1), [.0025, .9975]).tolist()
    outcomes = {}
    for label, years in (("2015", ("2015",)), ("2016", ("2016",)), ("2017", ("2017",)),
                         ("2016–2017", ("2016", "2017")), ("pooled", tuple(map(str, YEARS)))):
        group = [r for r in matched if r["date"][:4] in years]
        outcomes[label] = {metric: {mode: sum(r[metric][mode] for r in group)/10 for mode in MODES}
                           for metric in ("net", "uplift")}
    passed = (ci[0] > 0 and outcomes["pooled"]["net"]["stress"] > 0
              and all(outcomes[str(y)]["net"]["base"] > 0 for y in YEARS))
    data.update(returns_opened=True, decision="PASS DEVELOPMENT" if passed else "ECONOMIC GATES FAILED",
                net_interval_pips=ci, outcomes_usd=outcomes)
    save("m59-fixing-bidask-results.json", data)
    print(data["decision"], json.dumps(outcomes), flush=True)


if __name__ == "__main__":
    main()
