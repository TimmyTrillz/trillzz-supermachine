"""S003 — Post-fix USD reversal (dealer inventory around the London 4pm WM/R fix)."""
from .common import allowed, mk

SPEC = {
    "id": "S003", "name": "Post-London-fix dollar reversal", "family": "Benchmark fixing / dealer inventory",
    "hypothesis": "The USD tends to weaken in the 1-2 hours after the London 4pm fix (XXXUSD rises), reversing pre-fix "
                  "dollar strength.",
    "rationale": "Krohn-Mueller-Whelan (2024, JF) report USD appreciation before major fixes and depreciation after them "
                 "across 21 years, attributed to dealers hedging inventory taken on to meet fix demand for dollars. "
                 "London 16:00 = broker 18:00 all year under the EU-DST broker clock. Persistence: fix demand is "
                 "benchmark-driven and price-insensitive.",
    "features": "Clock only (bar 18:00 broker = London 16:00-16:15) and ATRd for stop sizing.",
    "entry": "Signal on the completed 18:00 broker bar (fix window ends 16:02:30 London inside this bar); BUY all four "
             "XXXUSD at 18:15 open.",
    "exit": "Time exit after hold_bars; stop k_stop*ATRd; target k_tgt*ATRd.",
    "failure_regime": "Post-2015 fix-window reform (5-minute window) may have diluted the effect; US data days.",
    "sources": "R003;R006",
    "falsifier": "Zero-cost diagnostic return after the fix not positive in both years.",
}

PARAMS = {"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": False, "fix_hhmm": (18, 0)}
VARIANTS = [
    {"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": True, "fix_hhmm": (18, 0)},
    # Tokyo 09:55 JST fix = 00:55 UTC = broker 02:55 (winter) / 03:55 (summer): bar containing it ends the window.
    {"hold_bars": 8, "k_stop": 0.5, "k_tgt": 0.5, "require_prefix_drop": False, "fix_hhmm": "TOKYO"},
]


def generate(ctx, p):
    from .. import tz
    out = []
    for s, b in ctx.data.items():
        for i in range(b.n):
            t = b.ts[i]
            if p["fix_hhmm"] == "TOKYO":
                hh = 2 + (tz.broker_offset_hours(t) - 2)  # 02:45 bar winter, 03:45 bar summer
                if not (t.hour == hh and t.minute == 45):
                    continue
            else:
                hh, mm = p["fix_hhmm"]
                if not (t.hour == hh and t.minute == mm):
                    continue
            if not allowed(ctx, s, i):
                continue
            if p["require_prefix_drop"]:
                if i - 4 < 0 or not (b.c[i] < b.o[i - 4]):  # XXXUSD fell over the hour into/including the fix
                    continue
            atr = ctx.atrd[s][i]
            out.append(mk(s, i, "BUY", p["k_stop"] * atr, p["k_tgt"] * atr, p["hold_bars"]))
    return out
