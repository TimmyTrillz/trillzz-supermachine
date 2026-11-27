---
name: trillzz-v13-registry-reconciliation
description: "v13 (2026-11-20): Arena D1/D2 workspace reconciled with Opus S001-S019; D2-20 is a child of S008; 40 executed / 29 narrow mechanisms / 0 validated; gate built; N7 value NOT_SUPPORTED"
metadata:
  node_type: memory
  type: project
  originSessionId: 06d34cbe-aa15-4e35-b2ce-0f33c926fb58
  modified: 2026-11-20T22:22:42.526Z
---

**Two lineages, one project.** The Opus folder (S001-S019, engines v1-v12) is one; the Arena workspace is the other. The Arena workspace is `Downloads/workspace-01a1fae7-...` (A1, D1-B/C/F, the D2 factory with D2-01..20, and the economic audit). Both use the same S001-S016 catalogue.

**v13 output:** `workspace-01a1fae7-.../trillzz_reconciliation_v13/`. Read 00_READ_FIRST.md first. It contains `registry/build_registry.py`, `feasibility/`, `gate/selection_gate.py` and `research/N7*`.

**Corrections:**
- D2-20 is CHILD_OF S008.
- D2-06 duplicates S003.
- D2-11 duplicates S012.
- D2-18 is a sibling of D1-B.
- D2-03 and D2-07 are first executions of S016 and S015.
- D2-02 keeps its PIT defect (58 of 506 days).

**Counts (known registry only; coverage incomplete):**
- 40 executed implementations, 29 narrow mechanisms, 17 families.
- 0 validated.
- Missing sources: S041, X01, the 200-strategy catalogue and the 108-row CSV.

**Feasibility:**
- Scaling measured trades under NOT-APPROVED sizing makes losses worse: −$511 under P0 vs −$2,265 under firm-only limits, with 6 shutdowns.
- The 82.3% MC figure assumed 50R/yr; the best measured result is about 2R/yr.

**Gate:** 9 ideas screened (N1-N9). 7 are DO_NOT_RUN.
- N7 (currency value on H.10 1999-2022) was run as a bounding diagnostic: NOT_SUPPORTED.
- Gross −0.77%/yr, CI [−4.43, +2.88]; base −2.68%/yr.

**Environment:** system Python lacks pandas. Use `C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe -I` (pandas 3.0.5). It reproduces factory outputs numerically exactly.

**Concurrency:** another session was active in the Opus folder at 22:12Z (equity sample fetched, possibly for S004; TRIAL_LEDGER went from 477 to 479 rows). Rebuild the registry after it finishes, and don't duplicate S004.

**Why:** the user demands mechanism-level dedup, separate counts and no strategy-count inflation.

**How to apply:**
- Run `gate/selection_gate.py`-style checks before any new experiment.
- Check `registry/mechanism_registry.csv` for the mechanism_id before calling anything new.

Related: [[trillzz-opus-duel-progress]]

**v14 update (2026-11-20, `trillzz_reconciliation_v14/`):**
- v13's −$511 was a SUM of 23 separate accounts, not a tradable result. Replaced by one shared P0 account:
  - all 23 strategies hit the $150 shutdown (2024-04-08 base, 2023-08-17 stress);
  - the 6 non-rejected screens make +$23 base / +$16 stress (selection-biased).
- N7 reclassified as UNDERPOWERED_UNRESOLVED: power at 2%/yr is 2.7%, and about 1,240 months would be needed.
- The registry is pinned to an immutable Opus batch-6 snapshot (TRIAL_LEDGER sha b677aad0) inside v13/snapshots.
- R01 starts 2022-10 and runs into 2025+. It is quarantined and adds no pre-2025 history.
- Top data gaps:
  1. real FundedNext costs;
  2. sealed HistData 2018-22;
  3. USDJPY.
- Proposed next experiment: X1 Tokyo-fix/gotobi USDJPY, two-stage, needs download approval. Not frozen.
- Keep shared memory edits append-only, because the Opus session edits the same index.

**X1 Stage 0 (2026-11-21, `trillzz_x1_stage0/`, owner-approved free HistData USDJPY 2010-17 sample):**
- Verdict: FAIL on cost; X1 is closed.
  - Ito & Yamada WP22820 Fig 6: long 5 min / short 5 min around 00:55 GMT = 1.8 bp gross (EBS, 1999-2013).
  - 2016 retail cycle cost is about 4.7 pips vs 2.0 gross (2.3x; the gate needed <= 0.5x). Spread alone is 0.52x.
- The MDE check passed (1.23 pips).
- Corrected counts for 2010-17: 1,963 fixing days, 512 gotobi, 96 month-ends.
- The HistData USDJPY 2012/2016 files use NY-local stamps (US DST), not the stated fixed UTC-5. Verify the clock per file.
- 2012 HistData spreads are a fixed 2.0 pips (synthetic).
- No 2018+ data was downloaded.

**v15 cost reconciliation (2026-11-21, `trillzz_cost_reconciliation_v15/`):**
- Official Stellar Lite commission: "$7 on Forex and Oil", "charged per side". The lot basis is not stated on the page; read as $0.14 RT at 0.01.
- Opus engines (0.07/0.10 RT) and Arena FEE=.07 RT understate cost by $0.07 per RT. D2-20 understates by 0.07 per leg.
- X1 already used per-side commission and stays rejected (cost 2.29x, or 1.51x even at the old fee).
- No decisions change.
- S012, D2-15, D2-16 and D2-18 flip negative; all were already rejected.
- The 6-screen P0 account is now +$18.78 / +$11.44.
- Pip-cost proxy is now 3.1 / 4.8 pips (was 2.4 / 4.1).

**v16 (2026-11-24, `trillzz_v16/`):**
- Unified execution interface: `execution/execspec.py` + `accountsim.py` (floating-equity P0 account). 8 tests pass.
- Commission scenarios C07 / C14 are both kept; the lot basis is unconfirmed.
- Discovery preflight: 10 candidates, none pass. No experiment was run.
- K2 (delayed dollar reaction to FOMC yield news) is underpowered: MDE 39-56 pips vs plausible 5-19.
- K10 (S011 compliant variant) is blocked on a protocol decision about reserved data.

**v17 (2026-11-24, `trillzz_v17/`):**
- The user has NOT bought the FundedNext account. Goal: offline discovery and validation, then MT5 demo forward testing, before any purchase.
- Reality Check / SPA over 33 tried strategies (2023-24, C14): best is S011 (t 2.07); RC p 0.59, SPA p 0.32. No evidenced edge.
- S011 under P0 earns $12-16/yr even at the biased development mean, about 25-33 yrs to $400. Do not validate it.
- The broker checklist and intake are parked.
- Next decision-changing input: approval to download HistData AUDUSD/NZDUSD 2010-17 (development extension).

**V18 (2026-11-24, `trillzz_v18/`, approved HistData AUDUSD/NZDUSD 2010-2017 ticks):**
- 192/192 files, 840 MB, manifest hashed. The guarded downloader refuses 2018+ and other pairs.
- HistData stamps are New York local (US DST) in all 16 pair-years, NOT the stated fixed EST. 0 ambiguous ticks.
- 2011-13 spreads are synthetic/fixed; 2015-17 are floating.
- X3 (exact S009-AP replication; parity 1,036/1,036 signals) = REJECT:
  - gross -1.19 pips/trade (t -2.04); C14 -$1,675; 0/8 years positive;
  - the P0 $150 shutdown would hit on 2013-01-02.
- Conclusion: documented intraday AUD/NZD effects are exhausted; do not buy the challenge.

**V18 closed (2026-11-24):**
- Package: `trillzz_v18/TRILLZZ_V18_X3_CLOSED.zip` (sha c568f3eb), 79 files, no raw or bar data.
- The registry v18 adds X3 as a REPLICATION_OF S009: 41 executions, 29 mechanisms, 0 validated.
- P0 replay: the $50 pause never triggers (worst -$16.44). $150 shutdown at C14 on 2014-05-27 (AUD only) and 2011-06-01 (both legs).
- About 500 AUD entries were refused by the $1,000 cap (AUD near parity in 2010-13).
- Next: no free-data candidate clears power. Only a CFTC multi-currency positioning preflight is worth approval (MDE about 17-22 pips/week).
