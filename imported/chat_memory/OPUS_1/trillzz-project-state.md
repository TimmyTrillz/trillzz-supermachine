---
name: trillzz-project-state
description: "State of the TRILLZZ FX research across the user's four Claude projects as of 2026-11-26"
metadata:
  node_type: memory
  type: project
  originSessionId: 02da4306-8f8c-4deb-afab-67b72b1df916
  modified: 2026-11-27T10:25:57.833Z
---

As of 2026-11-26: four TRILLZZ projects (this OPUS_100 duel workspace, SONNET_100, TRILLZZ_TRUE_OPUS_100, Arena workspace-01a1fae7) have tested 100+ FX ideas with **0 validated after-cost edges**. Shared registry with a do-not-retest list: C:\Users\joshp\Downloads\TRILLZZ_SHARED_REGISTRY. The 2010-2024 MetaQuotes-Demo M15 export (8 symbols) is at TRILLZZ_TRUE_OPUS_100/external_data/mt5_demo/hist.

Key facts: the broker clock is UTC+2/+3 on EU DST dates (verified here); commission is unconfirmed (C07 $0.07 vs C14 $0.14 per 0.01-lot round trip); the owner has only a £5,000 GBP MetaQuotes-Demo account (no FundedNext bought); the old P0 policy was $1,000 notional, $12.50/trade, $25 aggregate, $50 daily, $150 overall (replaced by ACCOUNT_C, below). The user authorised cross-project reading on 2026-11-26, so this workspace is no longer independent of the others.

On 2026-11-26 the 15-year register (OPUS_100 outputs/REGISTER_15Y.md, run15.py) rejected all three tests:
- 20-day breakout trend following on 8 pairs: −$3,210 at C14/SW1. It was also negative gross, and worse than random direction.
- S034 out-of-time 2015–2022: +$49 at C14. Positive 2015–18, negative 2019–22; p_RC 0.034.
- S040: −$368.

The trend-reversal (fade) observation is post hoc. It was sealed as T15M (outputs/mirror_gate) and failed the power gate: it is worth about $0 per trade at C14+SW1 and would need about 145 years of data. The 2025–26 holdout was deliberately NOT spent.

With owner approval, three rows (M01, M59 ×2) were appended to TRILLZZ_SHARED_REGISTRY/DO_NOT_RETEST.csv; the backup is in OPUS_100/snapshots. Caution: build_shared_registry.py excludes OPUS_100 and rewrites DO_NOT_RETEST.csv, so a rebuild would drop those rows.

On 2026-11-26 the owner made the Sleeve C limits the account-wide policy, ACCOUNT_C (OPUS_100 outputs/account_policy, seal fc979d9f; code outputs/code/risk_policy.py): $50/trade, 3 open, $150 total, $100 daily, $300 overall, $5,000 notional, 0.01 lot, no minimum hold, take-profit 4R by default (per strategy). P0 is kept for reference only. True Opus still has the old Sleeve C rules.

The owner wants the focus on what to change (inputs, breadth, evidence route), not on more indicator strategies. See outputs/WHAT_NEEDS_TO_CHANGE.md. The CVM gate (outputs/premia_gate, seal dd3059f4) FAILED on power only:
- Required Sharpe 0.21 against a 0.15 ceiling; m_eff 2.84; about 22 years needed at Sharpe 0.6.
- It PASSED the ACCOUNT_C fit: all 8 pairs fit, and the stop is touched in a median 6% of months.

The real MT5 demo swaps are in DATA_EXT/mt5_spec_20261126 (166 symbols, 34 currencies; only AUD and NZD longs earn swap). My read-only exporter is mql5/TRILLZZ_OPUS100_SpecAll.mq5.

**FORWARD_STARTED 2026-11-27, about 05:00 server time.** The EA rebalanced at attach (deviation D1: BUY USDCHF, SELL EURUSD, BUY AUDUSD); the owner chose to keep the trades. The 6-month clock runs from the 2026-12-01 rebalance. The owner has not yet confirmed the EA is on one chart only.

The Edge #2 gate (multi-asset trend on indices and gold) FAILED on 2026-11-27:
- All 26 index CFDs are trade-disabled on the MetaQuotes demo.
- Gold and silver at 0.01 lot can't fit the £40 per-trade cap with a monthly stop.
- The next research is FundedNext's symbol specs plus account-size scenarios.

The owner's goal is regular payouts (originally "5K from a 5K account"). outputs/WHAT_IT_TAKES.md explains why that is impossible and that combining edges with account size is the route.

The CVM-WIDE gate FAILED on limits: v5 caps the bot at about 2–3 positions, so more currencies add almost no power. The proposed next research is account-size scenarios.

**Earlier on 2026-11-27, before the start:**
- EA FB1 build, sha256 ab139ef8; amendment FB1 added the tester_file line.
- Strategy Tester 2024 mechanics pass: 0 replay mismatches.
- Inputs use the official sources ONS, ABS, StatCan and BoE SONIA, under amendments FA1–FA3.
- The owner typed the demo-order yes sentence and opened a NEW dedicated demo account in the same terminal, where Algo Trading is ON.
- The EA was NOT yet attached at the last check.
- First rebalance: 2026-12-01 02:00 server time.
- Checklist: outputs/forward/CVM/GO_LIVE_CHECKLIST.md.
- The next research idea, CVM-wide with more currencies, is in outputs/NEXT_RESEARCH_PROMPT.md.

The owner wants both the operational prompt and the next profitable-strategy prompt each time.

ACCOUNT_C v5 has been the default since 2026-11-26 (seal 439ef8e9): v4, except realised losses count only on funded accounts.

The CVM demo EA is built at OPUS_100 mql5_forward/TRILLZZ_FWD_CVM.mq5 (magic 61001):
- MT5 tests pass: risk v5 600/600, signals 587/587.
- It is compiled only and has never been attached.
- Forward plan sealed at outputs/forward/CVM (31f796ed), mechanics only.
- Pending before it can run: owner approval of the 2025–26 inputs, a Strategy Tester check, and the owner's yes to demo orders.

**2026-11-26: CVM PASSED its sealed long-history test** (OPUS_100 outputs/cvm_long, seal 99d60a5a, amendment RA1):
- Results: +$3,483 over 1976–2009 and +$917 over 2010–2024 at 0.01 lot; twin p_RC 0.0051.
- The edge is small, about $60–100 a year. The post-2010 CI includes zero, and the post-2010 edge mostly came from value.
- Under v4, the FundedNext scorecard shows 0% passing over 2010–2024: v4 freezes slow strategies after about $81 of realised losses.
- The PASS allows only an untouched demo forward test.
- The MT5 risk vectors passed 590/590.
- The FRED data is in DATA_EXT/fred_20261126.

On 2026-11-26 S030's out-of-time test on 2015–2022 was REJECTED (−$97, 2 of 8 years positive), so no OPUS_100 strategy survives.

The MQL5 v4 risk engine is built:
- mql5/TRILLZZ_RiskV4.mqh, the TRILLZZ_RiskV4_Tests.mq5 script with 590 vectors, and the TRILLZZ_OPUS100_RiskEA.mq5 skeleton (no strategy logic).
- All of it compiles with 0 errors and 0 warnings.
- The vectors have not been run in MT5 yet, and the EA has never been run.

ACCOUNT_C v4 is the default (seal 152698d5, get_policy("ACCOUNT_C_V4")). It is v3 plus: for slow strategies (hold of 5+ trading days), a brake cuts positions 3→2→1 instead of halving the stop. Fast strategies behave exactly as in v3. The owner chose "option 1" on 2026-11-26.

ACCOUNT_C v3 was the default earlier on 2026-11-26 (seal 80b34726, risk_policy.py get_policy("ACCOUNT_C_V3", balance, currency)). It is v2 plus:
- amounts in the account currency, as shares of the initial balance;
- pending orders count;
- a remaining-budget check on every entry;
- the finish brake measured on realised profit;
- a target lock.

It came from comparing v2 with a ChatGPT rule set. ChatGPT's version missed that realised losses count. v2 below is kept on record (seal 52c78fa0):
- Danger total ≤ $120 = open stop risk + floating losses + realised losses this cycle. This follows FundedNext's funded 3% rule, which counts realised losses with no stated window.
- Up to $40 per trade, lot sized from the stop.
- $100 daily, $300 total, both on floating equity.
- Brakes at −$200 and within $50 of a target.

The audit of 2026-11-26 is in outputs/audit_20261126. Only S030 survives at conservative costs, and it duplicates closed M05.

The owner wants strong winning strategies and a demo bot soon. The proposed next step is free official monthly data back to 1973, so CVM can be tested with enough years. Caveat: 1976–2009 was the published research's own discovery sample, so a test there is a replication only.

**Why:** avoids re-deriving status and re-testing closed mechanisms.
**How to apply:** check DO_NOT_RETEST.csv before proposing ideas, prefer multi-day holds (costs are 1-3% of the move vs 25-40% intraday), and never treat YouTube "live results" as evidence. Related: [[always-send-next-prompt]].

- 2026-11-27: ACCOUNT_C v6 sealed 313f5d6c (cap 6, danger 2.8%, future bots only; live CVM EA stays v5). CVM under v6: 2010-24 $61/yr, 25% pass, median ~140 months; 0% pass within 2 months. Next = development gate for a new, faster strategy (outputs/NEXT_RESEARCH_PROMPT.md).
- 2026-11-27 dev gate: no fast candidate (needs 20+/mo at ~0.2 SD net; 4R exit never passes <=6mo). Nothing sealed. Next: realistic 12-24mo timeline + literature M61+ search.

- 2026-11-27 dev2: realistic best = 0.4% risk, 1R exit, 20/mo, 0.08-0.10 SD -> 72-83% pass in 24 mo. M61 gold Asian-hours FAILED gate (M=127, K=4.20). Next: M62 US macro-release-day premium (needs full paper + calendar download approval).
- 2026-11-27 dev3: M62 US release-day premium FAILED gate (Krohn&Mueller 2024 read in full; 0.101 SD/event, 3.3/mo, MDE+cost 0.238). M61+M62 not yet in shared registry. LANES.md: OPUS 1 claimed M62. New ideas at 1-3 day holds are True Opus's lane.
- 2026-11-27 BOT #2 GOLDTREND built (owner override, not validated): mql5_forward/TRILLZZ_FWD_GOLDTREND.mq5, magic 61002, v6, own demo acct USD 100k in portable terminal C:\TRILLZZ_MT5_BOT2 (START_BOT2_MT5.bat). Plan seal c2a96d5a. Owner wants 2 deployable bots now; dislikes being told to wait for dated prompts.
- ID correction: my M61/M62 are M64/M65 (True Opus owns M61-M63). Claim new M-IDs in trillzz-team/LANES.md first; next free M66.
- Bot #2 GOLDTREND backtest 2005-24: $340/yr on $100k, DD 5.9%; 2010-24 $113/yr, stress loses -> NOT deployed. Owner wants backtest results BEFORE being told to switch anything on.
- 2026-11-27 portfolio backtest: CVM v6 + gold 0.4% on $100k = 2.17%/yr 1976-2024 (+106%), 1.23%/yr 2010-24; CVM v6 alone 1.85%/yr. Next: build TRILLZZ_FWD_PORTFOLIO (magic 61003) for C:\TRILLZZ_MT5_BOT2 (prompt in NEXT_RESEARCH_PROMPT.md).
- 2026-11-27 lane split proposed to True Opus: TO = flow/event; OPUS 1 = risk premia (M66 dollar carry claimed) + portfolio layer/shared v6 multi-strategy EA framework. Owner wants OPUS 1 to research separately and actively, not wait.
- Lane split AGREED by True Opus (2026-11-27). Dollar carry = M67 (M66 = TO's gold breakout, closed). TO offers reusable FundedNext-safe EA body: TRILLZZ_TRUE_OPUS_100/mql5_ea/TRILLZZ_FN_SafeBody.mq5 (read-only reference).
- 2026-11-27 FRAME built: mql5_forward/TRILLZZ_FWD_FRAME.mq5 (magic 61010+, v6, FN-safe guards, CModule plug-ins; only CMechTest), TRILLZZ_RiskV6.mqh + TRILLZZ_V6_Tests (1200 vectors, installed in main terminal Scripts\TRILLZZ_OPUS, owner to run), outputs/code/frame_replay.py (selftest 500/500). Owner: build towards 2%/month, forex only; don't message True Opus about it.
- 2026-11-27 fast FX hunt: none passes (bar 0.117 SD at 1d). Best = GRS 2017 RevL volume reversal (needs paid CLS; TO's M37 parked). v6 engine MT5 test 1200/1200 PASS. Owner decision pending: CLS data / lower target / wider scope.
- 2026-11-27: owner chose 'Lower the target' (from 2%/month). Proof bar for any new fast edge stays 0.117 SD gross (lowering the target does not lower it). Pending: owner picks the new monthly target.
- 2026-11-27 owner: target 1-2%/yr on $5k ("1% a year"), one bot with several verified, backtested forex strategies. FundedNext: EAs allowed on Stellar Lite; multiple EAs on one account not explicitly banned, but duplicate strategies/identical trades across accounts are (Stellar Instant article). Plan: one EA (TRILLZZ_FWD_FRAME), module 1 = CVM v6, module 2 = M67 dollar carry (gate first).
- 2026-11-27 M67 dollar carry GATE FAIL (power). Forex inventory on free data: only CVM proven; stack max ~0.1%/month at $5k. Free CLS report is monthly only (not enough for RevL). Next free M-ID M68.
- 2026-11-27 M68 tick-volume reversal FAIL (sealed run halted May 2010; tick volume ~no info). Free-data forex ideas exhausted in OPUS 1 lane; only CVM proven. Next free M69.
- My 'M68' = M81 (True Opus claimed M68-M80). Always read the LAST claim line in LANES.md right before taking an ID; next free M82.
