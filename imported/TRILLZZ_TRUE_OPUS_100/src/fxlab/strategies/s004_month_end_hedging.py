"""S004 — Month-end equity-hedging rebalancing flow. BLOCKED: required data not available."""

SPEC = {
    "id": "S004", "name": "Month-end equity-hedge rebalancing at the London fix",
    "family": "Institutional rebalancing flow", "status": "BLOCKED_DATA",
    "hypothesis": "When foreign equities outperform US equities over a month, foreign investors' hedge rebalancing "
                  "at the month-end 4pm fix pushes the foreign currency down into the fix.",
    "rationale": "Melvin & Prins (2015) identify hedging direction from past equity returns and find month-end "
                 "pre-fix currency moves consistent with it.",
    "blocker": "Needs point-in-time equity index returns (e.g. S&P 500 vs Euro Stoxx / FTSE / ASX in USD). Only FX bars "
               "are available. Using FX itself as a proxy would be an invented proxy and is rejected per the brief.",
    "sources": "R005",
}
PARAMS, VARIANTS = None, []


def generate(ctx, p):
    raise NotImplementedError("S004 is blocked: equity index data not available")
