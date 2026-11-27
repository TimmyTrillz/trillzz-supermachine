"""Pre-registered v7 portfolio policy: basket classification of the frozen strategies (from their written specs).

Frozen in outputs/V7_PORTFOLIO_POLICY.md before the v7 rerun. Classification follows each strategy's SPEC text, not
results:
  ALL_OR_NONE (one economic bet expressed through several legs that must coexist):
    S003 "BUY all four XXXUSD" after the London fix (a dollar-basket reversal bet)
    S007 "SELL AUDUSD and BUY NZDUSD" (two-leg relative value)
    S008 "BUY top-ranked pair, SELL bottom-ranked pair" (two-leg cross-sectional)
    S011 "BUY all four XXXUSD" (dollar-basket FOMC premium, as in Mueller et al.'s DOL portfolio)
  INDEPENDENT (per-pair signals that are separate bets on each pair's own condition):
    S001, S002, S005, S006, S009 (per-pair home-hours legs), S010, S012, S013
Legs of an ALL_OR_NONE basket = all frozen signals of that strategy sharing the same signal bar time.
"""
from .engine_v7 import Intent

BASKET_STRATEGIES = {"S003", "S007", "S008", "S011"}


def build_intents(sid, signals, prep, exit_at=None, lots=0.01):
    out = []
    for g in signals:
        t = prep.data[g.symbol].ts[g.i]
        if sid in BASKET_STRATEGIES:
            out.append(Intent(sid, t.isoformat(), "ALL_OR_NONE", g, lots, (exit_at or {}).get((g.symbol, g.i))))
        else:
            out.append(Intent(sid, f"{g.symbol}@{t.isoformat()}", "INDEPENDENT", g, lots, (exit_at or {}).get((g.symbol, g.i))))
    return out
