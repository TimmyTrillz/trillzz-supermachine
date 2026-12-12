# trading bot (project memory index)
- Goal: build a profitable trading bot that can pass a $5,000 FundedNext Stellar Lite challenge.
- Owner rule (2026-12-12): nothing paid, free data only. Wants an intensive search (hundreds+ strategies) until several winners exist.
- Owner wants Claude to handle everything itself. Laptop MT5 has a CVM demo bot that starts with the default profile: never launch it with Algo Trading on.
- Searches must not report back until proven deployable winners exist (only real blockers), and must never go idle between batches. Don't discard ideas that make sense; diagnose, fix and retest near-misses.
- Owner rule 12:48 / 13:01: NO crypto work until 1-2 bots are live; FX first.
- 13:00 owner directive TB-EXEC-002 (see ../DIRECTIVES/TB-EXEC-002.md) sets current roles: A = simulator audit and trend/carry; B = stock gap validation; C = high-frequency untested edges; D = combined portfolio and bot engineering; ChatGPT = independent review (TB04).
- Owner 13:41: FOREX ONLY (no stocks, indices, gold, crypto). Lanes: A = simulator V4 + real FX costs + scoring; B = FX mean reversion and central-bank events; C = multi-day FX; D = FX portfolio + paper EA. Owner sends ChatGPT directives (TB-EXEC-00x) to all lanes + mirror.
- Files here: strategy-learnings.md (full log), fundednext-rules.md, research-data-and-costs.md, forward-shadow.md, lane-a-trend-carry.md, thread-c-avenues.md, search-d-portfolio.md, search-b-fx.md, fx-costs.md (shared FX cost model v3)
