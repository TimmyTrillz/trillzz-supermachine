"""Independent direct negative controls for the unmodified v4 implementation."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from paper4 import Hold, db, deliver, facts, mock_issue, origin, quote, recover, t0, tape


def close(path):
    with db(path) as c:
        deal, = [x for x in facts(c)[1].values() if x["side"] == "sell"]
    return deal


def blocked(fn, *args):
    try:
        fn(*args)
    except Hold as e:
        return str(e)
    raise AssertionError("Expected recovery fence")


with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    path = root / "authority"
    origin(path)
    feed = []
    for ev in tape()[:3]:
        deliver(path, feed, mock_issue(path, feed), ev, ev["ms"])
        feed.append(ev)
    earlier = mock_issue(path, feed)
    shutil.copyfile(path, root / "all-before")
    step = tape()[3]

    def keep(tag):
        if tag == "after_ingest":
            shutil.copyfile(path, root / "quote-before-effect")

    deliver(path, feed, earlier, step, step["ms"], keep)
    first = close(path)
    retained = mock_issue(path, feed + [step])

    shutil.copyfile(root / "all-before", path)
    full_rejected = blocked(recover, path, feed + [step], retained)
    deliver(path, feed, earlier, step, step["ms"])
    full_repeated = close(path)
    assert first == full_repeated

    shutil.copyfile(root / "quote-before-effect", path)
    selective_rejected = blocked(recover, path, feed + [step], retained)
    wrong = mock_issue(path, feed + [step])
    assert wrong["feed"] == retained["feed"] and wrong["through_ms"] == retained["through_ms"]
    assert wrong["history"] != retained["history"] and wrong["remaining"] == 1000
    later = quote(5, t0 + 6000, 110020, 110024)
    deliver(path, feed + [step], wrong, later, later["ms"])
    selective_repeated = close(path)
    assert selective_repeated["intent"] == first["intent"] and selective_repeated["execution"] == first["execution"]
    assert (first["time_ms"], first["fills"][0]["price"]) == (t0 + 5000, 109908)
    assert (selective_repeated["time_ms"], selective_repeated["fills"][0]["price"]) == (t0 + 6000, 110018)
    result = dict(full=dict(retained_fence=full_rejected, first=first, repeated=full_repeated),
                  selective=dict(retained_fence=selective_rejected, feed=retained["feed"],
                                 same_watermark=wrong["through_ms"], first=first, repeated=selective_repeated))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
print("Both v4 limits reproduced; retained authority checkpoint fences both.")
