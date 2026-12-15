from datetime import date,datetime,timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import math

from daily_breakout import NEW_YORK, weekdays
from replay_carry import MODES, PAIRS, UNITS, at

root=Path(__file__).resolve().parents[1]
out=root/"outputs"
report=json.loads((out/"daily-fx-carry-results.json").read_text())
swap=json.loads((out/"daily-fx-carry-verified-swap.json").read_text())
assert sha256((out/"daily-fx-carry-spec.txt").read_bytes()).hexdigest()==report["spec_sha256"]
assert sha256((out/"daily-fx-carry-verified-swap.json").read_bytes()).hexdigest()==report["financing_archive_sha256"]

rates={}
for row in swap["date_requests"]:
    raw=(root/"work"/"oanda-carry-snapshots"/f"{row['date']}.json").read_bytes()
    payload=json.loads(raw)
    assert sha256(raw).hexdigest()==row["sha256"]
    assert payload["timestamp"]==row["returned_timestamp"]
    assert payload["divisionId"]==4 and payload["tradingGroupId"]==1
    assert row["same_17ny_close"]
    assert row["pairs"] == {x["instrument"].replace("/",""):x for x in payload["financingRates"]
                            if x["instrument"].replace("/","") in PAIRS}
    rates[row["date"]]=row
for sources in report["quote_archive_provenance"].values():
    for f in sources:
        assert sha256((root/"work"/"quotes"/f["archive"]).read_bytes()).hexdigest()==f["sha256"]

check_counts=0
for cohort in report["cohorts"].values():
    for decision in cohort["decisions"]:
        when=decision["date"]
        assert decision["funding_date"] == max(k for k in rates if k < when)
        row=rates[decision["funding_date"]]
        best=max((Decimal(row["pairs"][s][d+"Rate"]),-PAIRS.index(s),side,s)
                 for s in PAIRS for side,d in ((1,"long"),(-1,"short")))
        target=[best[3],best[2]] if best[0]>0 else None
        assert target==decision["target"]
        assert row["returned_timestamp"]==decision["stamp"]
        assert int(datetime.fromisoformat(decision["stamp"]).timestamp()*1000)<at(date.fromisoformat(when),8,NEW_YORK)
    for name,(delay,slippage,fee,apply) in MODES.items():
        net_total=0
        for trade in cohort["ledger"]:
            model=trade["models"][name]
            side=trade["side"]
            label="long" if side>0 else "short"
            start=date.fromisoformat(trade["entry_day"])
            end=date.fromisoformat(trade["exit_day"])
            ref=list(weekdays(start,end-timedelta(days=1)))
            entries=model["swap_entries"]
            assert [date.fromisoformat(q["date"]) for q in entries]==ref
            total=Decimal(0)
            for day,x in zip(ref,entries):
                archive=rates[day.isoformat()]
                rate=archive["pairs"][trade["symbol"]]
                delta=Decimal(rate[label+"Charge"])*UNITS/Decimal(rate["units"])
                total+=delta
                assert x["source_hash"]==archive["sha256"]
                assert x["published_days"]==rate["days"]
                assert math.isclose(x["usd_for_position"],float(delta),abs_tol=1e-12)
                check_counts+=1
            for edge,day,hour in (("entry",start,8),("exit",end,trade["exit_hour_ny"])):
                event=datetime.fromisoformat(model[edge+"_utc"])
                diff=round(event.timestamp()*1000)-at(day,hour,NEW_YORK)
                assert delay<=diff<=60_000
            yen=((model["exit_quote"]-model["entry_quote"])*side-2*slippage*.01)*UNITS
            spot=yen/model["exit_usdjpy_ask" if yen>=0 else "exit_usdjpy_bid"]
            financing=float(total) if apply else 0.0
            net = spot+financing-fee
            assert math.isclose(model["net_usd"],net,abs_tol=1e-9)
            net_total+=net
        assert math.isclose(net_total,cohort["models"][name]["net_usd"],abs_tol=1e-9)
        assert math.isclose(net_total,sum(x["change_usd"] for x in cohort["models"][name]["daily"].values()),abs_tol=1e-9)
print("Checked all raw financing and quote hashes, decisions, local order clocks, carry postings, quote conversion and ledger reconciliation.",check_counts,"scenario/rollover joins verified.")

