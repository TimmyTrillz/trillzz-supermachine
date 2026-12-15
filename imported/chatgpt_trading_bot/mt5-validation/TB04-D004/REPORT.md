# SENTINEL · TB04 · Directive 004

12 December 2026

**HOLD native parity.** No native compile, terminal launch, sign-in, order, strategy trial or holdout access occurred. APEX and the shared terminal were left alone.

## Evidence recovered and run

| Evidence | Result |
| --- | --- |
| Original Directive 003 package | Existing filename `TB04-MT5-003-evidence.zip`. Original archive SHA-256 and all 48 listed member hashes reverified. Originals preserved. |
| Directive 003 reconstruction | Re-emitted 14,506 per-event equity marks. The original stored digest matched. Rows mark 14,502 observed ARCHIVED XAUUSD quotes separately from four scripted fills. The historical red TAP, digest transcription failure, pinned BI5 and decoded digests, two run summaries and exit drills are carried forward. |
| Search D archive | Attached outer hash matched. All ten files matched `SHA256SUMS` and the supplied Git blob IDs for the annotated commit. Post-run originals were unchanged. No local commit tree was available to verify the commit-to-path binding independently. |
| Independent TB04, Node 24.19.0 | Frozen 13/13 plus two abrupt restart drills. Selected fixture outputs and new millisecond boundary table emitted. |
| Original Search D, Python 3.11.9 | Original suite 29/29. This directive's separate 21 direct interface checks yielded 9 observed passes and 12 observed failures. This scope differs from the earlier reported checker. |
| Replacement Python candidate | Untested here. The separately reported replacement and its checks were neither supplied in this source-only bundle nor substituted for the original. |
| Search D MQL5 | Static analysis only. See the classification table. |
| Historical native evidence | Directive 003 separately recorded 21 archived synthetic checks at build 6410 and 220 schema-imported deals. Neither counts as observed native parity in this directive. The earlier D003 offline reconstruction used Python 3.11.9 and Node 24.19.0. |
| Native fixture for Directive 004 | **PREPARED**. One EURUSD frozen synthetic event tape, matching config and outputs, paper MQL5 source, and comparator. Node-authored positive and one-point-negative controls gave exit 0 and 1. No native output exists. |

## Comparison and classification

Status labels describe the cited layer. Python exposes a generic `Account.can_close` gate, not protective dispatch. MQL dispatch was traced in source and remains unexecuted.

| Scenario | Independent TB04 | Search D Python | Search D MQL5 |
| --- | --- | --- | --- |
| EURUSD long / USDJPY short gap at 5 s | Observed pass. Adverse exits at the first executable bid or ask. The +2 s discretionary request is blocked. | Observed fail at the close-eligibility gate for both stop crossings. Protective dispatch is untested in Python. | Static finding. `PaperBroker.mqh:42–52` sends both stops and targets through `CanClose`; `RiskEngine.mqh:140` requires 60 s. |
| Disconnected, stale, zero and future quotes | Observed pass for offline and stale admission on both paths, and for invalidation of the zero quote followed by a valid reconnect fill. | Observed pass for disconnected, stale, missing and zero-quote admission. Observed fail for negative quote age and future bar. Fill processing during outage remains untested. | Static finding. `PaperShell:83–94,119–138` bypasses gates in tester mode; current age check permits negative age. Stop processing starts before the online gate. Zero is skipped by the stop loop, while direct flatten routes to `Close` without equivalent quote validation. |
| Reservation persistence write/rename and read | Observed pass. Failures fence both signal and keepalive; abrupt process exits need positive reconciliation. | Observed fail. Flush failure lost the unsaved intent on restart and the same signal was accepted. Rename exception did not fence clean-state reload. Read corruption fallback was observed separately. | Static finding. `PaperShell:39–49,69–77,174–181` keeps going after acted-file open failure; the paper open is before the state save and rename failure only logs. |
| Corrupt restart, schema and duplicate suppression | Observed pass with checksummed state and detailed reconciliation. | Observed pass for committed duplicate and primary corruption fallback, plus unreadable primary and backup. Observed fail for wrong schema and too-narrow reconciliation contract, which carries only IDs and lots. | Static finding. `PaperShell:183–198` lacks visible schema/checksum validation and returns silently on missing or invalid handles. |
| Keepalive and forced liquidation | Observed pass for both paths in the independent gate and crash drills. | Untested as executable entry routing. The reference exposes actions rather than a complete event loop. | Static finding. `PaperShell:123–137,165–171` can process keepalive after flatten in the same cycle and does not send keepalive through the strategy reservation path. |
| Quick Strike $40 fast, four × $15 slow | Observed pass. 40% of positive recorded profit, threshold reached. Fast loss excluded. | Observed fail. 20% by close count; warning threshold is 25%. A quick loss increments the numerator. | Static finding. `RiskEngine.mqh:140–158` counts closes with whole-second timing and warns at 25%. |
| Invalid valuation | Observed pass for NaN and invalid pip/conversion in admission. | Observed fail. NaN conversion was allowed and zero pip raised an exception rather than returning an explicit refusal. | Untested for invalid valuation injection. |

The first aligned divergence was **entry fee booking**, before the protective event. The same entry prices were injected into the Python account at both openings. Independent accounting booked five cents at entry while the original `on_open` booked none. Source inspection of the MQL paper broker indicates its commission is booked at close. The comparison below is for the Python interface and the independent replay, with money in cents and prices in integer points.

| Case | Entry price | Entry fee, TB04 / D | Entry equity, TB04 / D | +5 s bid / ask | TB04 exit price, fee, equity | Search D Python at the gap |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD long | 110006 | −5 / 0 | 499989 / 499994 | 109910 / 109930 | 109908, −5, 499892 | Close gate false; no exit price or fee from interface. Open equity 499904. |
| USDJPY short | 149998 | −5 / 0 | 499991 / 499996 | 150080 / 150090 | 150092, −5, 499927 | Close gate false; no exit price or fee from interface. Open equity 499938. |

Exact timestamp rows and the machine-readable comparison are in the run outputs. The +20 s recovery quote is not a protective exit for either case. The Search D MQL default slippage and fee convention are not silently substituted into the matched fixture.

## Quick Strike boundary

All three fixture variants share an opening at **2025-03-29 12:00:00.000 UTC**, epoch millisecond **1743249600000**. The denominator stays at $100 in positive recorded profit.

| Elapsed | Raw close ms | Strict profit share | Inclusive profit share | Search D Python close-count share | Decision |
| --- | --- | --- | --- | --- | --- |
| 29.999 s | 1743249629999 | 40% | 40% | 20% | Threshold |
| 30.000 s | 1743249630000 | 0% | 40% | 0% | Review exact equality and rounding |
| 30.001 s | 1743249630001 | 0% | 0% | 0% | Below warning |

Official guidance uses positive profit by cycle, a 20% warning, and a 30% threshold. Its wording and examples do not settle how exact equality or millisecond rounding is applied. No support message was sent. Trading-day and reward rules remain cohort-dependent. Native tester timestamps still require a supplied broker-wall map. [Quick Strike](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext) · [Trading days](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges) · [Tester clock](https://www.mql5.com/en/docs/runtime/testing)

The smallest native dependency is signed-off access to an isolated research environment that can compile and return the single no-order fixture's config, event echo and fill rows. Original Search D native dispatch also needs a read-only test adapter for injected timestamps and BBO. An authorised local commit object would close the optional commit-tree provenance gap. None of these dependencies holds up the offline findings.
