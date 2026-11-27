# TRILLZZ — FX research (True Opus lineage, the HOME project)

This folder is the single home of TRILLZZ research. Other TRILLZZ folders (Sonnet duel, first Opus duel, Arena workspace,
SUPERMACHINE, QS10/R/D zips) are history: do not open them. The one exception is the shared registry
(`C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY/`), which you read before any new idea.

## Goal
Find an after-cost FX edge that survives an honest gate, then forward-test it on the owner's MT5 demo. No FundedNext
account has been bought; buying one is the owner's decision after demo evidence, never yours.

## Status (keep this short; details live in outputs/FINAL_STATUS.md and the registry)
- Shared registry: 68 executed tests, 56 mechanisms, 37 closed (DO_NOT_RETEST), **0 validated**.
- Main structural finding: costs are 23-39% of an hourly move but 1-3% of a weekly one, and the P0 $12.50 per-trade
  stop is hit ~88% of the time on monthly-horizon trades. Intraday dies on cost; slow horizons die on P0.
- **2026-11-26 owner chose Risk Sleeve C** for slow (>= 5 trading day) strategies, research + demo only:
  $50/trade, 3 open, $150 at risk, $100 daily, $300 overall, $5,000 notional, 0.01 lot, take-profit >= 3R (default 4R).
  Sealed `outputs/risk_sleeve_c/` (08b9f71d); code `src/fxlab/risk_policies.py` (verifies the seal). P0 unchanged.

## Roadmap (where "done" is)
1. Idea gate (`trillzz-gate`) -> 2. one sealed backtest -> 3. 6-month demo forward test (`trillzz-forward-test`)
-> 4. owner decides about a challenge. As of 2026-11-26 nothing has passed stage 1.

## Hard rules (never break, never relax silently)
1. **Never open 2025+ prices** (any source). Development data ends 2024-12-31.
2. **No downloads, purchases, account logins or live orders without explicit owner approval in chat.**
3. **Demo only.** Never ask for FundedNext or broker credentials. Never copy the account number or IP from MT5 logs.
4. **Ledgers are append-only.** Never overwrite engines (`src/fxlab/engine*.py`), frozen files, registers or seals.
   Supersede with a banner + archive, never edit in place.
5. **Preregister and seal before computing any number from a new test** (use the `trillzz-gate` skill).
   A criterion that fails as written stays failed: report the trade-off, don't move the bar.
6. **Risk limits are the owner's** (P0: $1,000 notional cap, $12.50 risk/trade, $50 daily, $150 overall, floating
   equity; Sleeve C as above). Never change them; a different budget needs an owner decision recorded in the ledger
   and a new seal.
7. A new parameter set on a DO_NOT_RETEST mechanism is **not** a new idea.
8. Never call anything profitable, validated or "a bot" without reproducible after-cost evidence on unseen data.
9. Never write into the MT5 data folder except `MQL5\Files\TRILLZZ_OPUS` output by our own scripts; never open other
   projects' `TRZ_*` files there.

## Skills (use them instead of re-deriving procedure)
- `trillzz-gate` — before ANY new hypothesis: registry lookup, power/MDE vs cost ceiling, preregister, seal.
- `trillzz-costs` — the single source of truth for spreads, commission, swaps, slippage and the server clock.
- `trillzz-mt5` — compile and run MQL5 scripts on the demo terminal, import outputs.
- `trillzz-closeout` — end of every batch: tests, ledger, status, model ID, registry rebuild, handoff zip.
- `trillzz-status` — plain-English "where am I, what's next" for the owner (use it whenever they're unsure).
- `trillzz-forward-test` — stage 3: frozen strategy -> demo EA -> sealed 6-month pass/fail.
- `trillzz-team` — FIRST in every session: read LANES.md + the other chats' state; MT5 safety with a live bot; owner-talk rules.
- `trillzz-idea-screen` — 10-minute kill/park/go screen for any idea (counting, data, lanes) before the gate.
- `trillzz-challenge-math` — pass odds for the FundedNext 2-phase challenge vs the luck baseline (zero edge passes ~22%
  in 6 months at 1% risk, 20 trades/month); ~Sharpe 1.2 at 20 trades/month needed for 50%.

## Environment
- Python: system `python -I` for stdlib scripts. pandas is not installed system-wide; if needed use
  `C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe -I`.
- Tests: `python -m pytest -q tests -p no:cacheprovider` (expect all pass + 5 strict xfails; count rises over time).
- Data: `DATA/*_M15_BID_DEV_ONLY.csv` (2022-10..2024-12, 4 pairs) and
  `external_data/mt5_demo/hist/` (MetaQuotes-Demo M15 2010-2024, 8 symbols).

## Style
The owner is a beginner in quant terms: explain in plain English, lead with the verdict, keep chat short and put
detail in files. End each batch with WHAT DONE / VERIFIED / BLOCKED / NEXT.
**Next prompts (changed 2026-11-27, owner-approved):** give a copy-paste "Next prompt" (in a code block) only when it is
the next `APPROVED` item in `org/QUEUE.md` of the GitHub repo, or when the owner asks for one. Otherwise end with
"Waiting for: <decision or item>". When you do give one, put one or two plain-English lines above it saying what it is
for. It never asks to retest closed ideas, move sealed goalposts or skip the gate.
**Shared files (from 2026-11-27):** `TARGET.md`, `risk/RISK_POLICY.md`, `org/ROLES.md` (this project = research lead),
`org/QUEUE.md`, `research/combined_attempt_register.csv`, `docs/REVIEWER_PROTOCOL.md`. They override older notes.

## Finish line (2026-11-26)
The owner agreed before the final test (S-MT2, sealed f19e62e0): it did not win, so **the strategy search on free
data is stopped**. Reopen only with genuinely new inputs: new data, a new account size, a new mechanism not in the
registry, or live demo evidence. Results and charts are in `outputs/PROJECT_AUDIT_20261126.md` and the Backtest Lab
artifact (https://claude.ai/artifact/8nUVweRw4VFc6K9PoBxs4c).
