import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/pytkc-python"))
from pytkc import TKCFile
from m21_quote_replay import quote_window
import daily_breakout as engine
from m21_dukascopy_coverage import CACHE, DTYPE, hour_path

OUT = ROOT / "outputs"
SOURCE = Path(os.environ["APPDATA"]) / (
    "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks/AUDUSD")
CLOCK_REFERENCE = {"2023-09-25": "2023-09-24T21:00:00+00:00",
                   "2024-01-15": "2024-01-14T22:00:00+00:00",
                   "2024-03-29": "2024-03-24T21:00:00+00:00"}


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def ms(s):
    return round(datetime.fromisoformat(s).timestamp() * 1000)


def raw_utc(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat(timespec="milliseconds")


def pilot_check():
    path = (Path.home() / "Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100"
            "/external_data/mt5_demo/pilot/ticks_AUDUSD_20240513.csv")
    with path.open(newline="") as stream:
        valid = {(int(r["time_msc_server"]), round(float(r["bid"]) * 100000),
                  round(float(r["ask"]) * 100000)) for r in csv.DictReader(stream)
                 if float(r["bid"]) > 0 and float(r["ask"]) >= float(r["bid"])}
    start = min(row[0] for row in valid)
    end = max(row[0] for row in valid)
    tkc = SOURCE / "202405.tkc"
    native = {(t.timestamp_ms, round(t.bid * 100000), round(t.ask * 100000))
              for t in TKCFile(tkc) if start <= t.timestamp_ms <= end}
    assert native == valid and len(valid) > 100000
    return {"matching_timestamp_bid_ask_records": len(valid), "pilot_sha256": digest(path),
            "cache_sha256": digest(tkc)}


def check_day(row):
    day = row["date"]
    file = SOURCE / (day[:7].replace("-", "") + ".tkc")
    initial = digest(file)
    parsed = TKCFile(file)
    assert parsed.symbol == "AUDUSD"
    ticks = parsed.ticks()
    t = np.array([r.timestamp_ms for r in ticks], dtype=np.int64)
    assert np.all(np.diff(t) >= 0)
    reopen = datetime.fromisoformat(CLOCK_REFERENCE[day])
    before = CACHE / hour_path(reopen - timedelta(hours=1))
    after = CACHE / hour_path(reopen)
    ref = {}
    if before.is_file() and after.is_file():
        raw_before, raw_after = before.read_bytes(), after.read_bytes()
        if not raw_before and raw_after:
            records = np.frombuffer(lzma.decompress(raw_after), dtype=DTYPE)
            first_after = int(records["ms"][0]) + round(reopen.timestamp() * 1000)
            sunday_first = [int(x) for x in t[np.flatnonzero(np.diff(t) > 86_400_000) + 1]
                            if abs(first_after - x) < 5 * 3_600_000]
            if len(sunday_first) == 1:
                raw_reopen = sunday_first[0]
                possible = [offset for offset in (0, 2, 3)
                            if abs(raw_reopen - offset * 3_600_000 - first_after) < 300_000]
                ref = {"dukascopy_first_tick_utc": raw_utc(first_after),
                       "mt5_server_clock_open": raw_utc(raw_reopen).removesuffix("+00:00"),
                       "dukascopy_prior_hour_sha256": digest(before), "dukascopy_opening_hour_sha256": digest(after),
                       "consistent_offsets_hours": possible}
    begin, end = ms(row["entry_utc"]), ms(row["exit_utc"])
    status = "server clock unconfirmed"
    result = {"date": day, "cache_month": file.name, "cache_sha256": initial, "cache_rows": len(t),
              "clock_reference": ref, "entry_utc": row["entry_utc"], "exit_utc": row["exit_utc"]}
    if len(ref.get("consistent_offsets_hours", [])) == 1:
        offset = ref["consistent_offsets_hours"][0] * 3_600_000
        a,b = np.searchsorted(t, [begin + offset, end + offset + 60_000])
        selected = ticks[a:b]
        bid = np.array([r.bid for r in selected])
        ask = np.array([r.ask for r in selected])
        valid = np.isfinite(bid) & np.isfinite(ask) & (bid > 0) & (ask >= bid)
        clock = t[a:b][valid] - offset
        if len(clock):
            _, status = quote_window(engine.Quotes(clock, bid[valid], ask[valid]), begin, end)
        else:
            status = "empty quote window"
        waits = {}
        for label, target in (("entry", begin), ("exit", end)):
            for mode, delay in (("base",250), ("stress",1000)):
                point = np.searchsorted(clock, target + delay)
                waits[f"{mode}_{label}_wait_ms"] = int(clock[point] - target) if point < len(clock) else None
        included = clock[clock <= end + 5000]
        result.update(offset_hours=offset//3_600_000, valid_rows=len(clock), endpoint_wait_ms=waits,
                      max_in_window_gap_ms=int(np.diff(included).max()) if len(included)>1 else None)
    assert digest(file) == initial
    result["coverage"] = status
    return result


def main():
    m = OUT / "m21-dukascopy-coverage.json"
    prior = json.loads(m.read_bytes())
    assert digest(OUT / "m21-point-in-time-calendar.json") == prior["frozen_calendar_sha256"]
    assert digest(OUT / "m21-audit-spec.txt") == prior["frozen_spec_sha256"]
    assert len(prior["remaining_failed_dates"]) == 3 and not prior["return_replay_run"]
    calibration = pilot_check()
    rows = []
    for row in prior["ledger"]:
        if row["date"] in prior["remaining_failed_dates"]:
            rows.append(check_day(row))
    failed = [row["date"] for row in rows if row["coverage"] != "covered"]
    decision = "BLOCKED" if failed else "STAGE ONE PASSED"
    report = {"decision": decision, "source": "MetaQuotes-Demo local AUD/USD monthly files, decoded offline",
              "alternate_native_reader_blocker": "Isolated portable terminal IPC initialization timed out",
              "decoder": "pytkc 0.3.0, pinned wheel and native export parity check",
              "calibration": calibration, "frozen_calendar_sha256": prior["frozen_calendar_sha256"],
              "frozen_spec_sha256": prior["frozen_spec_sha256"], "frozen_signal_count": 57,
              "failed_dates": failed, "ledger": rows, "returns_run": False, "holdout_opened": False,
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    (OUT / "m21-mt5-cache-audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
