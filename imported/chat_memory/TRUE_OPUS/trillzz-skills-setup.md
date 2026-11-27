---
name: trillzz-skills-setup
description: 2026-11-26 TRILLZZ skills + CLAUDE.md built; True Opus folder is the single home project; use skills instead of long kickoff prompts
metadata:
  node_type: memory
  type: project
  originSessionId: dba1fed2-1776-4715-b200-32bd509157da
  modified: 2026-11-26T14:07:38.014Z
---

Built 2026-11-26 at the owner's request ("you're my Claude specialist"; frustrated by disorganisation and 0 results):
- `CLAUDE.md` in the True Opus project root. It holds the hard rules and declares this folder the single HOME project; the other lineages are history.
- Personal skills in `~/.claude/skills/`:
  - `trillzz-gate`: registry lookup, then power/MDE vs cost ceiling, then preregister and seal. Scripts: `registry_lookup.py`, `seal.py`.
  - `trillzz-costs`: C14, spreads, swaps, clocks.
  - `trillzz-mt5`: compile, run, import.
  - `trillzz-closeout`: tests, ledger, status, registry rebuild, then `handoff.py` for the checkpoint + verified zip.

**Strategic point told to the owner:** costs kill intraday trading, and the P0 $12.50 per-trade stop kills slow horizons (88% of stops hit). Deciding on a separate slow-horizon risk budget is the owner's call, and it is blocking. Recommended: stop running Sonnet/Opus duels, keep one lineage, and use a second model only as a referee.

**Why:** before this, there were no skills and no CLAUDE.md. Every session re-derived the rules from long kickoff prompts, and 22 mechanisms were tested twice across projects.

**How to apply:** invoke `trillzz-gate` before any new idea and `trillzz-closeout` at the end of each batch. Keep kickoff prompts short. If a rule changes, update CLAUDE.md or the skill rather than the prompt.

Related: [[trillzz-opus-duel-progress]], [[trillzz-shared-registry]]

**2026-11-26 update:** the owner chose Risk Sleeve C and asked for take-profits of 3-4x risk. The rule is now target >= 3R, default 4R, fixed per strategy before testing. I told them the ratio does not create an edge.
- Sealed at `outputs/risk_sleeve_c/` (seal 08b9f71d).
- Ledger row: POLICY_SLEEVE_C.
- Code: `src/fxlab/risk_policies.py`. Tests: `tests/test_risk_sleeve_c.py`. The suite is now 201 passed + 5 xfailed.
- New skills: `trillzz-status` (plain-English recap, with a `status_facts.py` script) and `trillzz-forward-test` (stage 3: demo EA plus sealed 6-month pass/fail; needs the owner's yes for demo orders).
- The owner is confused by jargon. Use `trillzz-status` style: verdict first, analogies, 1-2 choices.

**M01 gate (2026-11-26, sealed 72554366, src/m01_tsmom_gate.py):** FAIL on power.
- Monthly 12-month TSMOM on 7 USD pairs, 2011-24, Sleeve C.
- S_req 0.227 vs ceiling 0.15 and literature 0.115.
- Cost is only 3.7% of RMS. Sleeve C stop-hit is 2-13%, so it passes.
- m_eff is 2.36, giving about 397 independent trades; about 83 years would be needed.
- Lesson: slow ideas can't be proven by backtest on free data at the project bar.
- Open owner choice: change the evidence standard (literature + demo forward test) or stop slow gating.
- The shared registry has not been updated with this result yet; do it at closeout.

**M01 replay (2026-11-26, owner override "yes go on", sealed 5ab97972, src/m01_tsmom_replay.py):**
- Descriptive only; the gate FAIL stands.
- Result: S-M01A shut down on 2013-09-16 at Sleeve C -$300. 96 trades; net -$300; gross -$235; peak +$304 in 2011-08.
- Only USDJPY was positive.
- Ledger: REJECT_REPLAY_SHUTDOWN. Tests: 205 passed + 5 xfailed.
- Never rerun with tweaks.
- The demo EA for M01 is moot.
- Shared registry not yet updated (closeout pending).

**M30 COT gate (2026-11-26, owner approved CFTC download "1"):**
- CFTC TFF 2006-24: 9 zips in external_data/raw/cftc_tff (MANIFEST). Loader src/fxlab/cot.py. Gate src/m30_cot_gate.py, sealed 66637ea9.
- Result: FAIL, narrow. S_req 0.157 vs 0.15. N_eff 1031 passes; cost/RMS 0.039; Sleeve C OK. Not rescued.
- Lesson: the weekly horizon is the sweet spot for power and cost, but the 0.15 ceiling exceeds realistic positioning edges.
- Tests: 205 passed + 5 xfailed.
- Remaining owner options: build the bot infrastructure (EA + Sleeve C in MQL5), or pause.

**Multi-asset round (2026-11-26):**
- Symbol list: mql5/TRILLZZ_SymbolList; the demo has no oil.
- Exported XAUUSD and XAGUSD 2010-24; US500, US30 and DE40 2012-08..2024 (hist_multi5_SHA256SUMS).
- S-MT1 weekly 52w trend across 12 markets, sealed 569d322b, src/multi_trend*.py. Gate FAIL 0.159.
- Replay did NOT WIN: net -$283; gross +$212; assumed carry -$423 (6%/yr both ways); 3/14 years positive; froze 2019.
- Overfit demo: top 19/20 lost OOS.
- Backtest Lab artifact: https://claude.ai/artifact/8nUVweRw4VFc6K9PoBxs4c
- Audit: outputs/PROJECT_AUDIT_20261126.md.
- Recommendation given:
  - get real demo financing rates;
  - one last sealed test sized for a FundedNext $25-50k account with FN limits;
  - then a finish line: if it fails, stop the strategy search.
- Tests: 207 passed + 5 xfailed.

**FINAL test S-MT2 (2026-11-26, owner "Yes, last test"):**
- Setup: $25k FN-sized research policy, sealed f19e62e0, src/multi_trend_fn25.py, real demo swaps.
  - FN allows EAs only below $50k.
- Result: net +$1,908 over 14 years (0.55%/yr). Gross +$6,131; carry -$3,350. Years positive 8/14; maxDD -$3,324.
- Verdict: W3 and W4 fail, so NOT a win.
- Phase 1 by start month: 59 pass, 22 fail, 75 unresolved.
- Finish line agreed beforehand: strategy search on free data STOPS. Do not restart it with tweaks.
- Backtest Lab v3 published. Audit updated.

**S-MT3 (2026-11-27, owner override, sealed d451b467, src/multi_trend_mt3.py, engine mode="flip"):**
- Result: REJECTED. 7% stop hit 2020-03-12; net -$1,751; gross -$998; carry $525; 4/14 years positive.
- Cutting costs removed the gross profit, so S-MT2's gross is likely noise. No S-MT4 from these results.
- Tests: 209 passed + 5 xfailed.
- Backtest Lab v4.

**M62 equity-index turn-of-month gate (2026-11-27, sealed 4eee8d1e, src/m62_tom_gate.py):**
- Result: FAIL. S_req 0.380 vs 0.15. Indices correlate 0.82, giving about 1.14 independent bets; about 79 years needed.
- DE40 minimum lot does not fit the $187.50 risk cap.
- Data gotcha: demo index M15 history before mid-2016 is daily-only (bars stamped 00:00).
- No returns computed.

**M30-LONG gate (2026-11-27): PASS.**
- Seals: 3709a3ce + RA1 4e7554f3. Data: CFTC legacy COT 1986-2024 + FRED H.10 (DEXGEUS 404, so EUR from 1999 only).
- Numbers: S_req 0.117 vs 0.15; N_eff 2303; trades 1992-07..2024-12. First gate pass in True Opus.
- Replay rules are sealed (W1-W4 incl. random twin); the replay waits for the owner's OK.
- Gold intraday cost check: a 15m hold costs 44-60% of the move, 1h 23-31%, 4h 11-15%, a session closed same-day 5-6% with no swap. That makes the session-hold gold flow (London fixes) the next candidate.
- **M30-LONG replay (2026-11-27): NOT WIN.**
  - Net -$2,157; gross -$544; beat 25.5% of twins; 14/32 years positive; 2010-24 -$298.
  - M30 closed for good. Don't propose the reversed (follow-crowd) version: it is post-hoc and loses after costs.
  - Backtest Lab v5.
- **M63 gold PM-fix reversal gate (2026-11-27, sealed 39422525): FAIL.**
  - S_req 0.168 vs 0.15; cost is 9% of the $7.66 window RMS; 2,434 days; about 16 yrs needed.
  - Gold intraday is closed on this data. Every 10-15 year test fails power; only long-history CVM passed.
- **FX factory F1 (2026-11-27, sealed 8f6427d3, src/fx_factory.py, H.10 1985-2024): NO CANDIDATE.**
  - 177 settings. In training, every trend/MA/TSMOM setting was profitable; mean reversion 2/72.
  - The top-5 survivors (100-day Donchian) made +$2.7-3.2k in 1985-2009, then -$1.1 to -1.8k in 2010-24 (2-4/15 years positive).
  - FX trend decayed after 2009. Don't re-run with new settings.
  - Backtest Lab v6 (1.2MB). Owner wants each next prompt preceded by "what this prompt is for".
