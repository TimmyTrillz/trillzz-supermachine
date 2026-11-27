"""S009 — Home-currency weakness during home trading hours (market segmentation)."""
from .common import allowed, mk

SPEC = {
    "id": "S009", "name": "Home-hours currency weakness", "family": "Time-of-day segmentation",
    "hypothesis": "A currency tends to depreciate during its own domestic business hours, because local participants "
                  "are net buyers of foreign currency while they are active.",
    "rationale": "Ranaldo (2009, JBF) documents home currencies weakening in domestic hours and strengthening in "
                 "foreign hours across years and pairs, attributed to domestic-currency bias plus segmentation; "
                 "Breedon-Ranaldo (2013, JMCB) find the same pattern in order flow (participants are net buyers of FX "
                 "in their own hours).",
    "features": "Clock only (EU-DST broker clock); ATRd for stop sizing.",
    "entry": "EUR & GBP leg: SELL EURUSD and GBPUSD on the completed 09:45 broker bar (enter at London 08:00 open). "
             "AUD & NZD leg: SELL AUDUSD and NZDUSD on the completed 00:45 broker bar (enter 01:00 broker, after rollover, "
             "inside Sydney/Wellington business hours).",
    "exit": "EUR/GBP: time exit after 20 bars (London 08:00-13:00, before US participation). AUD/NZD: 32 bars "
            "(broker 01:00-09:00). Stop/target k*ATRd (wide, mostly time exits).",
    "failure_regime": "News in home hours dominating (central-bank decisions); pattern arbitraged since 2009 publication.",
    "sources": "R013;R014",
    "falsifier": "Zero-cost diagnostic return not negative for home currency in both years.",
}

PARAMS = {"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ("EU", "AP")}
VARIANTS = [
    {"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ("EU",)},
    {"k_stop": 0.75, "k_tgt": 0.75, "eu_hold": 20, "ap_hold": 32, "legs": ("AP",)},
]


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        eu = s in ("EURUSD", "GBPUSD")
        if (eu and "EU" not in p["legs"]) or (not eu and "AP" not in p["legs"]):
            continue
        hh, hold = (9, p["eu_hold"]) if eu else (0, p["ap_hold"])
        for i in range(b.n):
            t = b.ts[i]
            if t.hour == hh and t.minute == 45 and allowed(ctx, s, i):
                atr = ctx.atrd[s][i]
                out.append(mk(s, i, "SELL", p["k_stop"] * atr, p["k_tgt"] * atr, hold))
    return out
