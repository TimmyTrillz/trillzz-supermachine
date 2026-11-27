---
name: trillzz-opus1-cvm-lead
description: OPUS 1 session (OPUS_100 folder) is the owner's "autonomous trading bot chat"; its CVM strategy is the only sealed PASS in any TRILLZZ project; it keeps MT5 busy
metadata:
  type: project
---

As of 2026-11-27, the owner's "autonomous trading bot chat" is the session **OPUS 1** (local_66e587e9-aa17-460c-905e-f8e4c82e8568).
- Folder: `Downloads/TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/.../OPUS_100`.
- The owner asked me to read it on 2026-11-27; read it, never write to it.

**CVM** (carry + value + momentum, 7 currencies, monthly):
- **PASSED its sealed long-history test**, the only pass in any project:
  - 1976-2009: +$3,483; 2010-24: +$917 at 0.01 lot;
  - beat random, p_RC 0.0051;
  - but the edge is about $60-100/yr, and the post-2010 CI includes 0.
- **Demo EA:** `mql5_forward/TRILLZZ_FWD_CVM.mq5`, magic 61001, built and tested, NOT attached.
- **Forward plan:** sealed 31f796ed. Risk policy ACCOUNT_C v5.
- **Waiting on:** the MT5 Strategy Tester run, then the owner's yes.

**Video triage:** `outputs/VIDEO_TRIAGE.md/.csv` covers 48 videos.
- It already includes all 37 the owner sent me. The playlist (Fx Pill MQL5 course) is TOOLING.
- 3 videos are flagged DANGER (crypto-arbitrage wallet-drainer pattern): 2Hw4p_QOjS0, N5Vy78NRxEA, P3s3YCipCLg.
- Its one TEST idea (multi-day trend + ATR stops) is what I tested as S-MT1/2/3; all failed.

**MT5:** terminal64 has been running since 2026-11-26 22:40, started outside both sessions. Neither session closes it; the owner must exit MT5 before any run.

**MetaQuotes-Demo has no BTCUSD/ETHUSD** (only Nasdaq crypto ETFs; GBTC/BITO are poor proxies). A crypto gate needs owner-approved external data.

**Why it matters:** the best path to a deployable bot runs through CVM in OPUS 1. Don't duplicate its work here.

Related: [[trillzz-skills-setup]], [[trillzz-next-prompt-rule]]

**2026-11-27 CVM tester check (run from True Opus at the owner's request):** INCONCLUSIVE.
- The MT5 tester wipes the agent's MQL5\Files at test start, and the EA lacks `#property tester_file`, so it ran 2024 with no inputs.
- Outcome: flat all year, 0 trades, replay 0/0 mismatches (meaningless). Live trading is unaffected.
- Fix (an amendment in OPUS 1): add tester_file, recompile, rerun vectors, put the inputs in the terminal's Files, rerun.
- Details: OPUS_100/outputs/forward/CVM/tester_2024/RESULT.md.
