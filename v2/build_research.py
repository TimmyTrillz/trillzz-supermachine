"""Generate the research EA from the pinned v1 execution engine and v2 signal include."""
from hashlib import sha256
from pathlib import Path

folder = Path(__file__).resolve().parent
root = folder.parent
pins = dict(line.split()[-1::-1] for line in (folder / "frozen-inputs.sha256").read_text().splitlines())
for name, location in (("StellarLiteORB.mq5", root), ("PROTOCOL.md", folder), ("stellar-news.csv", root / "artifacts")):
    actual = sha256((location / name).read_bytes()).hexdigest()
    if actual != pins[name].lower():
        raise SystemExit(f"Pinned research input changed: {location / name}")

source = (root / "StellarLiteORB.mq5").read_text(encoding="utf-8-sig")
source = source.replace('#property version "1.00"', '#property version "2.00"', 1)
start = source.index("void TryEntry(")
block_start = source.index("   MqlRates candle[];", start)
block_end = source.index("   const bool buy=signal_buy;", block_start)
source = source[:block_start] + """   if(signal_bar!=boundary)
   {
      signal_bar=boundary;
      if(!SelectResearchSignal(boundary,minute,signal_buy,signal_close,signal_stop))
      {
         attempted=boundary;
         return;
      }
      Log(now,"signal",signal_buy?"buy":"sell");
   }
""" + source[block_end:]
source = source.replace("void TryEntry(", '#include "V2Signals.mqh"\n\nvoid TryEntry(', 1)
guard = "   tester=(bool)MQLInfoInteger(MQL_TESTER);"
assert source.count(guard) == 1
source = source.replace(guard, guard + "\n   if(!tester) return INIT_PARAMETERS_INCORRECT;", 1)
source = source.replace('"London ORB"', '"EURUSD v2 research"', 1)
(folder / "StellarEURUSDResearch.mq5").write_text(source, encoding="utf-8", newline="\n")
