# Operating architecture — evidence to execution

```
Source archives (immutable, provenance + SHA256)
    -> point-in-time normalizer (correct timestamps, Bid/Ask, contract metadata)
    -> research hypotheses in separate PRs (no lookahead)
    -> reference execution engine (spread, costs, slippage, quote side, latency)
    -> walk-forward/OOS + bootstrap + broker min-lot feasibility
    -> independent challenger audit (Claude / Codex switch reviewer roles)
    -> versioned strategy specification (frozen JSON, not an AI prompt)
    -> MQL4/5 native EA implementation and reference parity tests
    -> persistent per-account equity/risk reservation + no-order kill switch
    -> native Strategy Tester REAL TICKS with authentic broker specs
    -> demo forward test and broker reconciliation
    -> authorised account deployment on supported VPS / MetaTrader
    -> monitoring, incident response, disabled-by-default changes
```

**AI never submits trading orders.** Claude/Codex may propose changes, review data, write tests, and create PRs; a separate, compiled, deterministic EA runs approved strategies. Do not use black-box LLM predictions directly in an EA or require internet inference to decide trades. No API keys/trading login, personal identifiers, or broker passwords in repository or agent prompts.

**Separation of duties**: Claude proposes economic models and writes falsification criteria; Codex codes and executes unit/backtest tests. Then have Claude critique the implementation and Codex critique research leakage. Their agreement is not independent market validation; use immutable raw data, rerunnable code and real fills.

**Accounts**: each account has its own terminal runtime/session, EA magic number, trade ledger, unique strategy ID, symbol permissions, position sizing based on verified contract, daily reset at correct broker server time, daily floating equity and global exposure protection. A shared offline R&D codebase is fine, but **do not create a shared live trade-signal copier for funded accounts**. Same platform binary with a selector is acceptable only when its behaviour is genuinely a different compliant strategy and firm approves. No deliberate cosmetic desynchronization or cross-account hedge scheme.

**Deployment**: research on cloud/Windows, compile with proper MetaEditor, smoke-test demo, never deploy to evaluation/funded trading without explicit human authorization. iPhone can inspect logs/alerts but cannot host MT4 EA. Fallback-safe on restart, disconnect, quote staleness, margin rejection, failed SL/TP, daylight-saving and daily reset. Disable new entries on malfunction; do not promise that shutdown can guarantee closure during disconnections or gaps.

**Scale path**: R&D engine -> 1 validated strategy / 1 demo -> 1 approved $5k challenge -> 1 funded account (if passed) -> only then additional genuinely distinct strategy/account development. At ten accounts, aggregate sizing must reflect **correlation of symbols, strategies, broker/provider, and shared infrastructure**, not just 10 independent max-risk allowances.
