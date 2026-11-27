"""S014-S016: registered mechanisms that cannot be tested with the available data. Not implemented."""

BLOCKED = [
    {"id": "S014", "name": "Currency carry (interest-differential) premium", "family": "Carry / risk premium",
     "status": "BLOCKED_DATA",
     "hypothesis": "High-interest currencies earn excess returns over low-interest currencies (forward premium puzzle).",
     "rationale": "Lustig-Roussanov-Verdelhan (2011, RFS) common risk factors in currency markets; Mueller et al. (2017) "
                  "show FOMC-day returns rise with interest differentials.",
     "blocker": "Needs point-in-time policy rates or forward points/swap rates for USD, AUD, NZD, EUR, GBP. Not in DATA/. "
                "Carry P&L also requires the broker's actual swap/rollover charges, which are unknown.",
     "sources": "R025", "support": "DIRECT in literature; UNTESTABLE here"},
    {"id": "S015", "name": "Commodity terms-of-trade signal for AUD/NZD", "family": "Fundamental commodity linkage",
     "status": "BLOCKED_DATA",
     "hypothesis": "Commodity price moves (iron ore, coal for AUD; dairy for NZD) lead AUD and NZD.",
     "rationale": "Chen & Rogoff (2003) 'Commodity currencies' (citation NOT verified in this session).",
     "blocker": "Needs point-in-time commodity price series. Not available; using AUD itself as a proxy is rejected.",
     "sources": "R026", "support": "Literature citation unverified; UNTESTABLE here"},
    {"id": "S016", "name": "Safe-haven / risk-off USD demand", "family": "Risk sentiment",
     "status": "BLOCKED_DATA",
     "hypothesis": "When global risk appetite falls (VIX up, equities down), the USD appreciates against risk-sensitive "
                   "AUD/NZD.",
     "rationale": "Ranaldo & Söderlind (2010, Review of Finance) 'Safe Haven Currencies' (findings not retrieved; "
                  "bibliographic record verified).",
     "blocker": "Needs point-in-time VIX or equity index data. Not available.",
     "sources": "R027", "support": "Literature exists; UNTESTABLE here"},
]

for _b in BLOCKED:
    _b.setdefault("entry", ""); _b.setdefault("exit", ""); _b.setdefault("features", "")
    _b.setdefault("failure_regime", ""); _b.setdefault("falsifier", "")
