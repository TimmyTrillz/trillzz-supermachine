"""Directly exercise pinned Search D Python interfaces, with no strategy calls."""
import datetime as dt
import importlib
import inspect
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

baseline, fixtures, destination = map(Path, sys.argv[1:4])
sys.path.insert(0, str(baseline.resolve() / "risk_engine"))
from risk_engine import Account, Limits, Position
from state_store import Store, entry_allowed_now, reconcile, try_enter
from exposure import ExposureLimits, fail_closed

f = json.loads(fixtures.read_text(encoding="utf-8"))
epoch = dt.datetime(1970, 1, 1)
instant = lambda ms: epoch + dt.timedelta(milliseconds=ms)
stamp = instant(f["time"])
checks = []


def record(name, passed, actual):
    checks.append({"check": name, "status": "observed pass" if passed else "observed fail", "actual": actual})


def position(identifier="test-order", side=1):
    return Position(identifier, "EURUSD", side, 0.01, 1.10006, 1.09975, stamp, 100000)


def money(value):
    return round(value * 100)


prior = []
with tempfile.TemporaryDirectory(prefix="tb04-d004-") as tmp:
    for module in ("test_risk_engine", "test_state_store", "test_exposure"):
        src = importlib.import_module(module)
        for name, fn in inspect.getmembers(src, inspect.isfunction):
            if not name.startswith("test_"):
                continue
            try:
                fn()
                prior.append({"check": name, "status": "pass"})
            except Exception as exc:
                prior.append({"check": name, "status": "fail", "errorType": type(exc).__name__})

    gaps = []
    for c in f["gapCases"]:
        symbol = c["symbol"]
        scale = f["instruments"][symbol]
        point = 10 ** -scale["digits"]
        vpp = scale["pointValueNumerator"] / scale["pointValueDenominator"] / point
        side = 1 if c["side"] == "buy" else -1
        opening = c["expected"][0]
        acc = Account(lim=Limits(min_hold_s=60))
        p = Position("gap", symbol, side, 0.01, opening * point, c["stop"] * point, stamp, vpp)
        acc.on_open(p, stamp)
        entry_mark = c["ticks"][0]["bid" if side > 0 else "ask"]
        gap = c["ticks"][1]
        mark = gap["bid" if side > 0 else "ask"]
        at_gap = acc.can_close("gap", instant(gap["timeMs"]))
        hit = mark <= c["stop"] if side > 0 else mark >= c["stop"]
        allowed = acc.can_close("gap", stamp + dt.timedelta(seconds=2))
        record(symbol + " 2s discretionary gate", not allowed, allowed)
        record(symbol + " 5s close eligibility after stop crossing", hit and at_gap, {"stopCrossed":hit,"canClose":at_gap})
        gaps.append({"symbol":symbol,"entryTimeMs":f["time"],"entryPoints":opening,"entryFeeBookedCents":0,
          "entryBalanceCents":money(acc.balance),"entryEquityCents":money(acc.equity({symbol:entry_mark*point})),
          "gapTimeMs":gap["timeMs"],"gapBid":gap["bid"],"gapAsk":gap["ask"],"stop":c["stop"],
          "allowedAtGap":at_gap,"exitPriceFromOriginalAccountInterface":None,
          "gapEquityCentsBeforeAnyExit":money(acc.equity({symbol:mark*point})),
          "laterRecoveredPrice":c["ticks"][2]["bid" if side>0 else "ask"],
          "allowedAfterRecoveryAt20Seconds":acc.can_close("gap",stamp+dt.timedelta(seconds=20))})

    for label,on,age in (("disconnect",False,0),("stale",True,301),("missing",True,None),("future",True,-1)):
        allowed, reason, marked=entry_allowed_now(on,age,stamp,stamp)
        record(label+" signal quote",not allowed,{"allowed":allowed,"reason":reason,"marked":marked})
    allowed=entry_allowed_now(True,0,stamp+dt.timedelta(milliseconds=1),stamp)[0]
    record("future closed bar",not allowed,allowed)
    zero=fail_closed(0,0,0.0001,100000,5,100000,ExposureLimits())
    record("zero quote admission",zero is not None,zero)
    nan=fail_closed(1.1,1.10004,0.0001,float("nan"),5,100000,ExposureLimits())
    record("NaN conversion",nan is not None,nan)
    try:
        invalid=fail_closed(1.1,1.10004,0,100000,5,100000,ExposureLimits())
        record("invalid pip returns a refusal",invalid is not None,invalid)
    except ZeroDivisionError:
        record("invalid pip returns a refusal",False,{"errorType":"ZeroDivisionError"})

    p=Path(tmp)/"reservation.json"
    store=Store(str(p))
    acc=Account()
    acted=set()
    # Supply a valid non-weekend time to the independent order-admission method.
    normal=dt.datetime(2025,3,28,12)
    p.parent.mkdir(exist_ok=True)
    store.save(acc,acted,{})
    lot,_=try_enter(acc,acted,"stable-id",normal,1.10006,1.09975,100000,{},"EURUSD",1)
    assert lot>0
    try:
        with patch("state_store.os.fsync",side_effect=OSError("fixture-write")):
            store.save(acc,acted,{})
    except OSError:
        restarted,seen,_,snap=store.load()
        reopened,_=try_enter(restarted,seen,"stable-id",normal,1.10006,1.09975,100000,{},"EURUSD",1)
        record("failed persistence fences duplicate on restart",reopened==0,{"snapshot":snap,"reopenedLots":reopened})
    else:
        raise AssertionError("Injected write failure did not fire")
    store.save(acc,acted,{})
    restored,seen,_,_=store.load()
    dup,_=try_enter(restored,seen,"stable-id",normal,1.10006,1.09975,100000,{"EURUSD":1.1},"EURUSD",1)
    record("committed duplicate suppression",dup==0,{"reopenedLots":dup})
    if (bak:=Path(str(p)+".bak")).exists():
        with patch("state_store.os.replace",side_effect=OSError("fixture-rename")):
            try:
                store.save(acc,acted,{})
            except OSError:
                renamed=store.load()
                record("rename error fences subsequent admission",bool(renamed[0].halted),{"snapshot":renamed[3],"halted":bool(renamed[0].halted)})
        p.write_text("{",encoding="utf-8")
        recovered=store.load()
        record("corrupt primary blocks via backup",bool(recovered[0].halted),{"snapshot":recovered[3],"halted":bool(recovered[0].halted)})
        bak.write_text("{",encoding="utf-8")
        failed=store.load()
        record("unreadable primary and backup block",bool(failed[0].halted),{"snapshot":failed[3],"halted":bool(failed[0].halted)})
    p.unlink()
    if bak.exists():
        bak.unlink()
    store.save(acc,acted,{})
    corrupt=json.loads(p.read_text())
    corrupt["version"]=999
    p.write_text(json.dumps(corrupt),encoding="utf-8")
    restored,_,_,_=store.load()
    record("wrong schema fences",bool(restored.halted),{"loadedVersion":999,"halted":bool(restored.halted)})
    record("lots-only reconciliation detects identity/side/stop disagreement",bool(reconcile(restored,{"stable-id":lot})),
      {"observableFields":["id","lots"],"sideStopAndExpiryUnsupported":True})


def quick(events):
    account=Account()
    for event in sorted(events,key=lambda d:d["closedMs"]):
        p=position(event["id"])
        opening=instant(event["openedMs"])
        p.opened=opening
        account.on_open(p,opening)
        account.on_close(p.id,p.entry+event["profitCents"]/100/(p.value_per_point_per_lot*p.lots),instant(event["closedMs"]))
    return {"quickCloses":account.quick,"totalCloses":account.closed,"countPercent":100*account.quick/account.closed,
      "warns":"QUICK_STRIKE_WARNING" in account.check(stamp+dt.timedelta(seconds=100),{})}


reported=quick(f["cycle"])
record("profit-weighted Quick Strike 40%",reported["countPercent"]==40,reported)
quick_loss=quick(f["cycle"]+[f["quickLoss"]])
record("quick losses excluded",quick_loss["quickCloses"]==reported["quickCloses"],quick_loss)
boundary=[{"raw":row,"original":quick([dict(f["cycle"][0],closedMs=row["closedMs"]),*f["cycle"][1:]])}
          for row in f["rawBoundary"]]
with destination.open("x",encoding="utf-8") as out:
    json.dump({"runtime":sys.version.split()[0],"originalSuite":prior,"checks":checks,"gapInterface":gaps,"quickStrikeBoundary":boundary},out,indent=2)
    out.write("\n")
print(json.dumps({"runtime":sys.version.split()[0],"originalPass":sum(x["status"]=="pass" for x in prior),
    "originalFail":sum(x["status"]=="fail" for x in prior),"auditPass":sum(x["status"]=="observed pass" for x in checks),
    "auditFail":sum(x["status"]=="observed fail" for x in checks)}))
