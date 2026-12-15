# TRILLZZ evidence map

Paths below describe the Windows layout inspected on 26 November 2026. Prefer the matching files in the current checkout if a workspace moves. Read only the evidence needed for the current decision.

| Evidence | Where to look |
| --- | --- |
| Cross-project mechanism index, duplicate checks and archived evidence receipts | `~/Downloads/TRILLZZ_SHARED_REGISTRY/`. Start with `MECHANISMS.csv`, `DO_NOT_RETEST.csv`, and `SHARED_REGISTRY.csv`. `INPUT_HASHES.csv` maps snapshots to original Sonnet, True Opus and Arena paths. Preserve the documented exclusion of the first Opus duel workspace. |
| Active research code, queue, decisions | `~/Documents/Codex/2026-11-25/new-chat/outputs/trillzz-autonomy-kit/`. Start with `registry/portfolio-state.json`, `registry/decision-ledger.json`, `registry/rejection-register.json`, and `evidence/research-candidates/`. `registry/strategy-register.json` has narrower coverage than the candidate evidence. |
| Live status display | The autonomy kit's sibling `trillzz-control-room/status.json`. Use it to locate the latest evidence. Count queue completions and proposals separately from backtests and independent validations. |
| Recent Codex tick tests | `~/Documents/Codex/2026-11-26/go-x20/outputs/`. Includes session drift, the U.S. short confirmation, London fix, daily breakout, mean reversion and carry. Match rules and costs to the result JSON and frozen spec. |
| Local MT5 engineering and older screens | `~/Documents/Codex/2026-11-20/trillzz-supermachine-local-windows-execution-first/outputs/`. Issues 15–17 cover native replay and event parity. Issues 22–28 contain economic screens. |
| Frozen QS09 and four-pair QS10 audit | `~/Downloads/TRILLZZ_QS10_DATA_PIPELINE_WINDOWS_20261124/TRILLZZ_QS10_DATA_GATE_20261124/`. Use the latest relevant gate and comparison artifacts alongside the independent audit verdict. Preserve the frozen baseline and any sealed holdouts. |

Candidate IDs can collide across Sonnet, True Opus and Arena. Use the registry's project-prefixed IDs and master mechanism IDs. Its snapshot covers those three labs, so use newer Codex artifacts to add context. Pool counts only after identifying overlaps and comparable gates and cost models.

The automation kit and legacy projects use different exposure rules, account assumptions and fee bases. The 2021 evaluation period was repeatedly reused in the autonomy kit. Arena designated 2018–2022 as reserved and 2025 onward as protected under its protocol, while other workspaces already ran research on some of those dates. Track both access restrictions and actual cross-project exposure. Verify the relevant account product, round-trip commission, symbol contract, account currency and reset clock before any compliance conclusion.
