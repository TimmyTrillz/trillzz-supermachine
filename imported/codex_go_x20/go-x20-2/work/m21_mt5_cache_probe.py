from datetime import datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/mt5-python"))
import MetaTrader5 as mt5

from m21_quote_replay import quote_window
import daily_breakout as engine


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    out = ROOT / "outputs"
    cache = ROOT / "work/m21-mt5-portable"
    original = Path(os.environ["APPDATA"]) / (
        "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/"
        "bases/MetaQuotes-Demo/ticks/AUDUSD")
    frozen = json.loads((out / "m21-execution-results.json").read_bytes())
    prior = json.loads((out / "m21-dukascopy-coverage.json").read_bytes())
    assert digest(out / "m21-point-in-time-calendar.json") == prior["frozen_calendar_sha256"]
    assert digest(out / "m21-audit-spec.txt") == prior["frozen_spec_sha256"]
    assert digest(out / "m21-execution-results.json") == prior["previous_coverage_sha256"]
    assert not frozen["return_replay_run"] and not prior["return_replay_run"]
    failures = set(prior["remaining_failed_dates"])
    cache_months = {d[:7].replace("-", "") + ".tkc" for d in failures}
    source_files = {name: {"source_bytes": (original / name).stat().st_size,
                           "sha256": digest(original / name)} for name in sorted(cache_months)}
    target = cache / "bases/MetaQuotes-Demo/ticks/AUDUSD"
    assert all(digest(target / n) == x["sha256"] for n, x in source_files.items())
    report = {"source": "MetaQuotes-Demo local cache copied into isolated portable terminal",
              "files": source_files, "decision": "BLOCKED", "frozen_signal_count": 57,
              "frozen_calendar_sha256": prior["frozen_calendar_sha256"],
              "frozen_spec_sha256": prior["frozen_spec_sha256"], "ledger": [],
              "returns_run": False, "holdout_opened": False,
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    attached = mt5.initialize(str(cache / "terminal64.exe"), portable=True, timeout=8000)
    initialized_error = mt5.last_error() if not attached else None
    if attached:
        try:
            info = mt5.terminal_info()
            isolated = info is not None and Path(info.data_path).resolve() == cache.resolve()
            safe = isolated and not info.trade_allowed and not info.connected
            report["terminal"] = {"is_portable_copy": isolated,
                                  "trade_allowed": bool(info.trade_allowed) if info else None,
                                  "connected": bool(info.connected) if info else None}
            if not safe:
                report["blocker"] = "Offline, trading-disabled portable instance could not be confirmed."
            # The cached native timestamp convention is unresolved for these historical dates.
            # Treat any apparently valid endpoints as provisional until its clock is corroborated.
            for row in prior["ledger"]:
                if row["date"] not in failures:
                    continue
                rec = {k: row[k] for k in ("date", "entry_utc", "exit_utc")}
                if not safe:
                    rec["coverage"] = "unverified terminal state"
                else:
                    start, end = (datetime.fromisoformat(row[k]) for k in ("entry_utc", "exit_utc"))
                    ticks = mt5.copy_ticks_range("AUDUSD", start, end + timedelta(seconds=5), mt5.COPY_TICKS_INFO)
                    rec["rows"] = 0 if ticks is None else len(ticks)
                    if ticks is None or not len(ticks):
                        rec.update(coverage="no readable tick rows", terminal_error=list(mt5.last_error()))
                    else:
                        valid = (np.isfinite(ticks["bid"]) & np.isfinite(ticks["ask"])
                                 & (ticks["bid"] > 0) & (ticks["ask"] >= ticks["bid"]))
                        q = ticks[valid]
                        if len(q) and np.all(np.diff(q["time_msc"]) >= 0):
                            series = engine.Quotes(q["time_msc"], q["bid"], q["ask"])
                            _, status = quote_window(series, round(start.timestamp() * 1000),
                                                     round(end.timestamp() * 1000))
                        else:
                            status = "no ordered valid quotes"
                        rec.update(coverage="timestamp provenance unresolved", provisional_api_clock_status=status)
                report["ledger"].append(rec)
        finally:
            mt5.shutdown()
    else:
        report["blocker"] = "MetaTrader Python reader could not attach to the isolated portable terminal."
        report["initialize_error"] = initialized_error
        report["ledger"] = [{**{k: r[k] for k in ("date", "entry_utc", "exit_utc")},
                             "coverage": "unverified because reader could not attach"}
                            for r in prior["ledger"] if r["date"] in failures]
    assert all(digest(original / n) == x["sha256"] for n, x in source_files.items())
    (out / "m21-mt5-cache-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("files",)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
