# Work queue (owned by the research lead; reviewer and owner sign off)

Statuses: `PROPOSED` → `APPROVED` (reviewer) → `OWNER-YES` → `RUNNING` → `DONE: PASS/FAIL`. One item runs at a time.

| # | Item | Role | Status | Notes |
|---|---|---|---|---|
| 1 | **CVM-OOS**: run CVM's frozen rules, unchanged, on currencies it has never traded (e.g. SEK, NOK), 2010–2024, stress costs | Research lead (prereg), builder or research lead (run) | PROPOSED by reviewer | Kill line must be written before running, e.g. "net after stress ≤ 0, or twin p > 0.05 → CVM's post-2010 edge treated as not real". First confirm free official data exists for every input (rates, CPI, FX) with no 2025+ rows |
| 2 | CVM demo forward test: report the 2026-12-01 rebalance | CVM demo operator | RUNNING | Mechanics check only; no profit claim from the forward test |
| 3 | Owner decisions: (a) CVM risk exception or not; (b) pay for news-surprise data (~$69 check) or CLS order-flow quote | Owner | WAITING | Recorded in `risk/RISK_POLICY.md` and `docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md` §6 |
| 4 | Do **not** open 2025+ data for the AUDJPY M80 variant | — | REJECTED by reviewer | M80 failed on edge per unit of cost; one leg doesn't change that |
