"""Build a single, tester-only candidate from the hash-pinned v2 engine."""
from hashlib import sha256
from pathlib import Path
import configparser

v3 = Path(__file__).resolve().parent
root = v3.parent
v2 = root / "v2"
pins = dict(line.split()[::-1] for line in (v3 / "frozen-inputs.sha256").read_text().splitlines())
for source_file in (
    v3 / "PROTOCOL.md", v2 / "StellarEURUSDResearch.mq5", v2 / "V2Signals.mqh",
    v2 / "replay_ticks.py", root / "artifacts/stellar-news.csv",
):
    if sha256(source_file.read_bytes()).hexdigest() != pins[source_file.name].lower():
        raise SystemExit(f"Frozen input changed: {source_file}")


def rewrite(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected exactly one reference to {old!r}")
    return source.replace(old, new, 1)


signals = (v2 / "V2Signals.mqh").read_text(encoding="utf-8-sig")
signals = signals[signals.index("bool ReadClosedBars("):signals.index("bool ReversalSignal(")]
signals += """// A bar opening on the current hour is still forming.
bool SelectResearchSignal(const datetime boundary,const int london_minute,bool &buy,double &close,double &stop)
{
   if(!PullbackSignal(boundary,buy,close,stop)) return false;
   const datetime last_hour=boundary-boundary%3600-3600;
   MqlRates hours[];
   if(CopyRates(_Symbol,PERIOD_H1,last_hour,3,hours)!=3) return false;
   for(int i=0;i<3;i++)
      if(hours[i].time!=last_hour-(2-i)*3600) return false;
   const double first=hours[0].close, middle=hours[1].close, latest=hours[2].close;
   if(buy) return first<middle && middle<latest && latest-first>=10*Pip-1e-10;
   return first>middle && middle>latest && first-latest>=10*Pip-1e-10;
}
"""
(v3 / "V3Signals.mqh").write_text(signals, encoding="utf-8")
engine = (v2 / "StellarEURUSDResearch.mq5").read_text(encoding="utf-8-sig")
engine = rewrite(engine, '#property version "2.00"', '#property version "3.00"')
engine = rewrite(engine, 'V2Signals.mqh', 'V3Signals.mqh')
engine = rewrite(engine, "EURUSD v2 research", "EURUSD H1 pullback research")
(v3 / "StellarEURUSDH1.mq5").write_text(engine, encoding="utf-8")

raw = (v2 / "replay_ticks.py").read_text(encoding="utf-8-sig")
raw = rewrite(raw, "found = signal_at(name, bars, minute)", """found = signal_at(name, bars, minute)
        if found is not None:
            hour = minute // 60 * 60
            closes = [bars.get(t) for t in (hour-135,hour-75,hour-15)]
            if any(bar is None for bar in closes):
                continue
            first, middle, latest = (bar.close for bar in closes)
            # Require actual ticks in each H1 candle. The last available bid
            # in the completed hour is its close, even if its final M15 is empty.
            direction = found[0]
            if direction*(middle-first)<=0 or direction*(latest-middle)<=0 or direction*(latest-first)<10*PIP:
                continue""")
# Derive H1 closes directly from each observed hour, using the v2 tick arrays.
raw = rewrite(raw, "bars.get(t) for t in (hour-135,hour-75,hour-15)", "bars.get(('h1', t)) for t in (hour-180,hour-120,hour-60)")
raw = rewrite(raw, "for t in (420,735)", "for t in (300,735)")
raw = rewrite(raw, "            utc = times -", """            for hour in range(300,601,60):
                first, last = np.searchsorted(times, [server_clock(day,hour),server_clock(day,hour+60)])
                if last>first:
                    last_bid = int(bid[last-1])
                    bars[("h1",hour)] = Bar(last_bid,last_bid,last_bid,last_bid)
            utc = times -""")
raw = rewrite(raw, '(("pullback",False),("reversal",False),("pullback",True),("reversal",True))',
              '(("pullback",False),("pullback",True))')
raw = rewrite(raw, 'target = args.output/f"{name}-', 'target = args.output/f"h1-{name}-')
(v3 / "replay_ticks.py").write_text(raw, encoding="utf-8")

for scenario in ("baseline", "stress"):
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read(v2 / "presets" / f"pullback-{scenario}.ini", encoding="utf-8-sig")
    label = f"stellar-v3-h1-pullback-{scenario}"
    cfg["Tester"].update(Expert="StellarEURUSDH1.ex5", Report=label)
    cfg["TesterInputs"].pop("Candidate")
    cfg["TesterInputs"]["AuditFile"] = f"{label}.csv"
    with (v3 / "presets" / f"{scenario}.ini").open("w",encoding="ascii") as stream:
        cfg.write(stream,space_around_delimiters=False)
    (v3 / "presets" / f"{scenario}.set").write_text(
        "\n".join(f"{k}={v}" for k,v in cfg["TesterInputs"].items())+"\n",encoding="ascii")
