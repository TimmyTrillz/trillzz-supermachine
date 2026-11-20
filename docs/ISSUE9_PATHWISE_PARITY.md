# Pathwise audit and native parity preparation

**NO-GO for funded execution.** This correction follows the independent review at `af45d9337a8654b0abe64cb2ce22e5d785bfbb5c`. The three Issue #8 rejects and all ledger bytes remain frozen. No new strategy or holdout was opened. [Independent acceptance review](https://github.com/TimmyTrillz/trillzz-supermachine/blob/af45d9337a8654b0abe64cb2ce22e5d785bfbb5c/audit/ISSUE9_INDEPENDENT_ACCEPTANCE_REVIEW_20261120.md)

## Full chronological reconciliation

The independent verifier now builds all proposal clocks from the pinned ETF and EV inputs, with a separate implementation of the frozen signal rules. A single loss account follows each path from its $5,000 start. Each accepted trade, rejection, and unresolved event is compared field for field with the original. Admission uses gross losses accumulated on the current prospective risk day and the carried halt. An adverse mark can latch the halt and leaves the pending reservation intact; settlement records the actual simulated P/L once. All **96 paths and 10,073 settled trades** matched. The same-day fixture admits eight individually compliant $6 losses then blocks the ninth reservation. Another fixture marks $4 of float against $48 already realized, latches at $52, and stays halted after a smaller closing loss and a day change.

All **31** unresolved paths were investigated. They terminate at missing H1 bars at 08:00 UTC on 25 December 2018 (3 paths), 15 May 2019 (16), or 25 December 2019 (12). The report records the last valid hour, reserved amount, minimum equity sampled during the observed prefix, and the largest sampled loss in that prefix. The largest such modeled loss across those prefixes was about $3.62. The open positions remain `RISK_UNKNOWN_UNRESOLVED`. The next executable quote, intrahour path, terminal P/L, and any later cap breach remain unknown. No liquidation was synthesized. Zero floating breaches were detected in the available sampled marks. H1 extrema lack execution and conversion ordering, so this does not rule out historical floating breaches in actual ticks. [Pathwise evidence](../evidence/issue9-pathwise-audit.json)

## Exposure and uncertainty

The matrix recomputes the 24 frozen **rule** paths with $1,000 approved and $1,500/$2,000 explicitly counterfactual notional. Each chooses the largest assumed lot increment permitted by notional and unchanged per-trade, daily, floor and modeled margin constraints. Each scenario starts independently with $5,000 and retains halt behavior. The same pre-existing strategy schedules and rules are used.

| Cap | Multi-increment closes across paths | Highest closed equity | Paths achieving $5,400 |
|---|---:|---:|---:|
| $1,000 approved | 0 | $5,015.99 | 0 / 24 |
| $1,500 counterfactual, unapproved | 48 | $5,015.99 | 0 / 24 |
| $2,000 counterfactual, unapproved | 1,400 | $5,031.97 | 0 / 24 |

The total counts aggregate sensitivity runs that share signals. They cannot be treated as independent trades. The matrix changes no approved limit and does not support increasing exposure.

Across all 96 frozen approved paths, 77 are **NOT ESTIMABLE** because exposure is unresolved or fewer than 30 settled weeks or 50 closes are present. The remaining 19 report deterministic 95% percentile intervals from 2,000 ISO-week cluster resamples. These are conditional on settled selected trades. They neither account for the full strategy search nor establish independent validation. Only one of six ordinary adverse rule paths cleared the descriptive sample gate. Its credit-funding mean interval spans about −$1.09 to +$0.09 per trade, with no demonstrated positive expectancy.

## MT5 status

**NATIVE_UNCOMPILED.** Neither MetaEditor nor Wine was available. The new [V2 parity variant](../mt5/TrillzzPaperReplayV2Parity.mq5) preserves the prior V2 file. It remains tester-only and order-free. It captures every observed callback quote, checks independently refreshed bid and ask timestamps, and latches on backward clocks or invalid/stale quotes during exposure. It does not settle at that quote. The deterministic fixture and full-tape oracle cover repeated and descending timestamps, stale/zero/crossed quotes, gap, early stop, risk-day limits, floating halt, unresolved teardown, unsupported symbol and refusal to reset an existing ledger. Fixtures are synthetic. Source inspection and Python oracle results do not establish native behavior. [Native single-pass procedure](../mt5/README.md)

The next blocker is a genuine MetaEditor compile plus a single local real-tick tester pass with a separately retained tick tape and verified clock. Broker-executable approval additionally needs actual venue cost, contract and reset evidence, restart/exposure reconciliation, and an independently validated after-cost edge. This milestone establishes none of those approvals. No orders, risk-limit changes, purchases or deployment occurred.

```bash
set -o pipefail
python -B -m research.issue9_ledger_audit "$EV_H1" "$CALENDAR" evidence/issue8-ledgers.json.gz "$ETF" \
  | cmp - evidence/issue9-pathwise-audit.json
python -B -m research.mt5_full_tick_oracle mt5/fixtures/gap_ticks.csv mt5/fixtures/trillzz_signals.csv \
  | cmp - mt5/fixtures/expected_journal.json
TRILLZZ_EV_D1="$EV_D1" TRILLZZ_AUDUSD_ORIGINAL="$OCT_ZIP" python -B -m unittest discover -s tests -v
sha256sum -c evidence/issue9-pathwise-sha256.txt
```
