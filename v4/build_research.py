"""Build the frozen overlap EA and quote replay from the earlier execution code."""
from hashlib import sha256
from pathlib import Path
import configparser

v4 = Path(__file__).resolve().parent
root = v4.parent
pins = dict(line.split()[::-1] for line in (v4/"frozen-inputs.sha256").read_text().splitlines())
for path in (v4/"PROTOCOL.md", root/"v3/StellarEURUSDH1.mq5",
             root/"v2/replay_ticks.py", root/"artifacts/stellar-news.csv"):
    if sha256(path.read_bytes()).hexdigest() != pins[path.name].lower():
        raise SystemExit(f"Frozen input changed: {path}")


def patch(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Expected one reference to {old!r}")
    return source.replace(old,new,1)


engine=(root/"v3/StellarEURUSDH1.mq5").read_text(encoding="utf-8-sig")
for old,new in (
    ('#property version "3.00"', '#property version "4.00"'),
    ("V3Signals.mqh","V4Signals.mqh"),
    ("EURUSD H1 pullback research","EURUSD overlap expansion research"),
    ("minute<525 || minute>630","minute<840 || minute>960"),
    ("const int hour,const int daily_lock","const int london_minute,const int daily_lock"),
    ("hour>=12 || hour<8","london_minute>=1005 || london_minute<840"),
    ("   if(stopped || daily || calendar!=0 || t.hour>=12)", "   const int london_minute=t.hour*60+t.min;\n   if(stopped || daily || calendar!=0 || london_minute>=1005)"),
    ("calendar,t.hour,daily","calendar,london_minute,daily"),
):
    engine=patch(engine,old,new)
(v4/"StellarEURUSDOverlap.mq5").write_text(engine,encoding="utf-8")

raw=(root/"v2/replay_ticks.py").read_text(encoding="utf-8-sig")
begin,end=raw.index("def signal_at("),raw.index("def replay_day(")
raw=raw[:begin]+'''def signal_at(bars, minute):
    recent = [bars.get(t) for t in range(minute-75, minute, 15)]
    if any(bar is None for bar in recent):
        return None
    signal = recent[-1]
    top = max(bar.high for bar in recent[:-1])
    bottom = min(bar.low for bar in recent[:-1])
    width = top-bottom
    size = signal.high-signal.low
    if not 6*PIP <= width <= 12*PIP or 4*size < 3*width:
        return None
    if 5*abs(signal.close-signal.open) < 3*size:
        return None
    if signal.close > signal.open and signal.close >= top+PIP:
        return 1, signal.close, (top+bottom)//2-PIP
    if signal.close < signal.open and signal.close <= bottom-PIP:
        return -1, signal.close, (top+bottom+1)//2+PIP
    return None


'''+raw[end:]
for old,new in (
    ("def replay_day(name, stress","def replay_day(stress"),
    ("signal_at(name, bars, minute)","signal_at(bars, minute)"),
    ("range(525, 631, 15)","range(840, 961, 15)"),
    ("server_clock(day,720)","server_clock(day,1005)"),
    ("for t in (420,735)","for t in (765,1020)"),
    ("server_clock(day,420) + np.arange(16)*BAR","server_clock(day,765) + np.arange(14)*BAR"),
    ("bars[420+15*index]","bars[765+15*index]"),
    ("server_clock(day,420)-epoch_ms(london_stamp(day,420))","server_clock(day,765)-epoch_ms(london_stamp(day,765))"),
    ('inputs = (("pullback",False),("reversal",False),("pullback",True),("reversal",True))','inputs = (False, True)'),
    ("for name, stress in inputs:","for stress in inputs:"),
    ('f"{name}-', 'f"overlap-'),
    ("for (name,stress),writer in zip(inputs,writers):","for stress,writer in zip(inputs,writers):"),
    ("replay_day(name,stress,day","replay_day(stress,day"),
):
    raw=patch(raw,old,new)
(v4/"replay_ticks.py").write_text(raw,encoding="utf-8")

for scenario in ("baseline","stress"):
    config=configparser.ConfigParser(interpolation=None)
    config.optionxform=str
    config.read(root/"v3/presets"/f"{scenario}.ini",encoding="utf-8-sig")
    label=f"stellar-v4-overlap-{scenario}"
    config["Tester"].update(Expert="StellarEURUSDOverlap.ex5",Report=label)
    config["TesterInputs"]["AuditFile"]=f"{label}.csv"
    with (v4/"presets"/f"{scenario}.ini").open("w",encoding="ascii") as stream:
        config.write(stream,space_around_delimiters=False)
    (v4/"presets"/f"{scenario}.set").write_text(
        "\n".join(f"{k}={v}" for k,v in config["TesterInputs"].items())+"\n",encoding="ascii")
