# Work queue (owned by the research lead; reviewer and owner sign off)

Statuses: `PROPOSED` → `APPROVED` (reviewer) → `OWNER-YES` → `RUNNING` → `DONE: PASS/FAIL`. One item runs at a time.

| # | Item | Role | Status | Notes |
|---|---|---|---|---|
| A | **IDX-VOLTREND** (Codex Chat 1): Nasdaq 100 long only when above its 100-day average and volatility is below its 1-year median (frozen NDX-TREND-VOL-V1) | Builder | PROPOSED | Equity risk premium, volatility-managed, multi-day holds |
| B | **IDX-OVERNIGHT** (Codex Chat 2): US index CFDs held close→open | Builder | DONE:FAIL | M82 idea screen failed power and the $50/month gross ceiling at $10k notional; no price test. See outputs/idea_screens/M82_IDX_OVERNIGHT_SCREEN_20261127.md |
| E | **EMOM** economic momentum (Chat 3 rules + Chat 4 point-in-time data and CVM+EMOM combination), $10k sizing basis | Builder | APPROVED by reviewer (docs/reviews/EMOM_PREREG_REVIEW_2.md; seal ABE369B3…, commit df5ba78) — OWNER-YES 2026-11-27 ("Yes, run it once") → RUNNING (Chat 3) | Dahlquist & Hasseltoft 2020; see research/FX_RESEARCH_SWEEP_20261127.md; missing: (1) baseline spec frozen from the paper with table refs, (2) Chat 4 point-in-time data MANIFEST at C:\Users\joshp\trillzz-shared\data\emom (git: data/emom on claude/vibrant-keller-u7v0e5) |
| C | **CVM-OOS** (Codex Chat 3) = item 1 below | Builder | DONE: UNDERPOWERED (not run) | Reviewer power check: ~22% with SEK+NOK; ~7 new currencies needed for 50%. Owner: Chat 3 gets ONE last FX idea, then the lane is declared exhausted if it fails |
| D | **CB-PREDRIFT** (Codex Chat 4): index and FX drift in the 24h before scheduled central-bank decisions (Fed, ECB, BoE, BoJ, BoC, RBA, RBNZ, SNB) | Builder | KILLED ON PAPER (Fed) | Pre-FOMC drift disappeared after 2015 (Kurov, Wolfe & Gilbert 2021). Chat 4 picks its own next event idea, with post-2015 evidence |
| 1 | **CVM-OOS**: run CVM's frozen rules, unchanged, on currencies it has never traded (e.g. SEK, NOK), 2010–2024, stress costs | Research lead (prereg), builder or research lead (run) | PROPOSED by reviewer | Kill line must be written before running, e.g. "net after stress ≤ 0, or twin p > 0.05 → CVM's post-2010 edge treated as not real". First confirm free official data exists for every input (rates, CPI, FX) with no 2025+ rows |
| 2 | CVM demo forward test: report the 2026-12-01 rebalance | CVM demo operator | RUNNING | Mechanics check only; no profit claim from the forward test |
| 3 | Owner decisions: (a) CVM risk exception or not; (b) paid data | Owner | (b) DECIDED 2026-11-27: no paid data until profitable; M36/M37 parked. $10k basis approved for monthly FX. (a) still WAITING | Recorded in `risk/RISK_POLICY.md` and `docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md` §6 |
| 4 | Do **not** open 2025+ data for the AUDJPY M80 variant | — | REJECTED by reviewer | M80 failed on edge per unit of cost; one leg doesn't change that |
