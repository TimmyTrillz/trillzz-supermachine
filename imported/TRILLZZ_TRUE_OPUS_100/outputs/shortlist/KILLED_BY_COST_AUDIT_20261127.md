# "Killed by cost" audit at FundedNext-level FX costs (2026-11-27; nothing rerun)

Model claude-opus-5-5.
- **Source:** `TRILLZZ_SHARED_REGISTRY/SHARED_REGISTRY.csv`, 68 executed rows (53 with trades + net; the rest report
  pips or gate numbers).
- **Gross per trade** = net / trades + the cost model it was run with:
  - C07 base about 2.5 pips round trip (E-table spread about 1.2 + 0.6 slippage + 0.7 commission);
  - Sonnet C00 about 1.2 pips (spread only).
  - These are approximations; the rows do not store gross.
- **FundedNext FX cost** = raw spread about 0.35 + commission $7/lot/side (= **1.4 pips** round trip) + 0.4 slippage
  = **about 2.15 pips**.

## The key finding
FundedNext's fixed $7/lot/side commission is about two-thirds of its FX cost. So FX gets only small relief:
- **about 0.35 pip** cheaper than C07;
- about 1 pip cheaper than C14;
- **more expensive** than Sonnet's spread-only C00.

Gold was different: its commission is a % of notional, so its cost fell about 15x. **In FX, almost nothing that was
killed by cost comes back.**

| Test | Mechanism (lane) | Trades | Gross pips/trade | FN net pips/trade | Status | Verdict |
|---|---|---|---|---|---|---|
| SON-M59-SPEC European fix-window reversal | M59 fix (**mine**) | 1,551 pair-days | +5.05 per pair-day (99.5% CI +0.42 to +9.85) | about +0.75 per pair-day | Exact OPUS variants **CLOSED** out-of-time (T15B1: positive 2015-18, **negative 2019-22**; T15B2 random) | Flips on paper, but it was found on 2023-24 dev data and **decayed** in 2015-2022. No unseen pre-2025 data is left, so a cost-only re-test would be post-hoc. **Not recommended.** |
| SON-S010 Monday weekend-gap fade | M27 gap (**mine**) | 176 | +2.97 | +0.82 | CONTESTED; power gate failed | Flips, but far too few trades (counting needs about 26 years). **Not recommended.** |
| TOP-S008 weekly cross-sectional momentum | M03 (OPUS 1 lane) | 122 | +7.53 | +5.38 | **CLOSED** (S008R, D2-20, S014 rejected) | Closed; small sample; not my lane |
| ARN-D2-02/-03/-10/-04 macro and risk shocks | M21/M23 (flow/event) | 1-57 | +6 to +31 | positive | M23 OPEN-inconclusive; M24 closed | Already net positive at old costs. Rejected for **tiny samples**, not cost |
| ARN-D1-B/-C/-F, D2-05/-15/-16/-18 | various | 5-46 | +2.6 to +5.5 | +0.4 to +3.4 | mostly closed or contested | Tiny samples; not cost kills |
| TOP-S003 post-fix USD reversal | M04 (mine) | 2,072 | +1.23 | **-0.92** | CLOSED | Stays dead |
| TOP-S005 Asian-range breakout | M07 | 913 | +1.13 | -1.02 | CLOSED | Stays dead |
| ARN-D2-06 post-fix inventory unwind | M04 | 503 | +0.86 | -1.29 | CLOSED | Stays dead |
| SON-S018 H4 pullback; S007; S009; S002 | M50/M43/M45/M08 | 396-2,290 | +0.7 to +1.3 | -0.9 to -1.4 | closed | Stay dead (FN is dearer than their C00 base) |
| TOP-S006, SON-S008, TOP-S010, SON-S006 | M08/M44/M11/M14 | 423-2,723 | +0.1 to +0.4 | -1.8 to -2.1 | closed | Stay dead |
| 26 of 53 rows | - | - | **<= 0 (lost before costs)** | - | - | Not cost kills |

## Verdict
- **No test in my lane qualifies for a clean cost-only re-test.**
  - The two that flip on paper (M59 fix window, M27 weekend gap) are either decayed in already-seen data or far too
    small.
  - Every large-sample FX near-miss stays negative at FundedNext cost.
- **Where cheaper FundedNext costs DO matter: metals** (percentage commission).
  - Gold has now been checked: M63 and M66, both no edge.
- **Remaining evidence-backed routes:**
  - order flow (M37, CLS quote);
  - news-surprise data (M36, about $69 check);
  - OPUS 1's portfolio layer;
  - the one-time 2025+ exam for anything that already passed (owner decision).
