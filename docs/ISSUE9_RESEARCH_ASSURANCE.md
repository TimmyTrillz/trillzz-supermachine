# Issue #9 research assurance delivery

**Offline assurance complete for the supplied priorities. Native validation remains blocked.** Issue #9 returned Forbidden via GitHub API and 404 via its web route. I worked from the user's stated requirements. Exact conformance to unavailable issue text and its independent review remains unverified. No strategy was added or retuned. [Issue #9](https://github.com/TimmyTrillz/trillzz-supermachine/issues/9)

## Frozen data and sizing verification

The new verifier reads the original SHA-pinned EV H1 archive and the known provisional calendar and frozen Issue #8 ledger. It re-derives entry and exit sides, notional, quote-to-USD conversion, reserve, modeled slippage and commissions, P/L, equity, and halt flags from source bars and frozen event timestamps. It checks causal and nonoverlapping entries, allowed hold lengths, stop placement, minimum position size, risk-day boundaries, and reconciliation of booked closes, rejects and unresolved positions. It does not call the Issue #8 replay to produce the expected calculations.

**10,073 closes across 96 paths reconciled.** These are model checks against the published original archive and assumptions. A 1,000-unit USD-base position consumes the full USD notional cap. AUDUSD uses the opening USD ask or the more adverse modeled fill, whichever is higher. JPY/CHF P/L uses ask for conversion of a quote-currency gain and bid for a loss. Stop reserve stresses the conversion bid. The audit validates these arithmetic and admission constraints. Actual venue lot schedules, spread/fees and conversion availability remain unverified. [Ledger assurance JSON](../evidence/issue9-ledger-audit.json)

The Issue #8 data, engine, and three rejected results are preserved byte for byte. This milestone measured no new strategy P/L. The unchanged ordinary adverse outcomes remain −$60.02 and −$46.36 for credit funding, −$0.54 and −$67.41 for inflation compensation, and −$7.74 and −$42.12 for weekend inventory, by development split. [Frozen results](ISSUE8_PROFITABILITY_LAB.md)

## Floating-risk protection

The reusable Python mark helper checks open liquidation P/L against realized equity and that risk day's gross realized losses. It latches the existing durable account halt on a marked equity below $4,850 or combined gross loss above $50. The mark does not decrement closed equity, count the reserve as a second loss, or resolve the position. Only settlement books P/L. A synthetic reopen regression verifies both pending risk and the halt survive a restart and an eventual smaller closing loss does not clear the halt.

The historical audit sampled liquidation marks at the adverse opposite-side H1 extreme through the modeled exit hour. **Zero sampled floating cap or floor breaches** were found among the settled paths. The lowest sampled equity was **$4,852.83**. The **31 paths ending unresolved** have no audited mark for that final open position. This is a diagnostic of the frozen ledger, not a re-execution that changes Issue #8 results. H1 extrema lack tick and conversion ordering and can include movement after an assumed stop. The reported closed-peak-to-sampled-low drawdown also does not measure a peak during an open position.

## Native MT5 preparation

The [V2 tester-only EA](../mt5/TrillzzPaperReplayV2.mq5) preserves V1 and its hashes. It requires the Strategy Tester, explicit enablement, and explicit acknowledgment of the provisional tester clock. It journals Bid/Ask, latches floating floor/daily breaches before realized settlement, keeps monitoring held virtual exposure, and blocks new entries after a halt. Backward tick times also latch a halt. Neither source contains an order interface. The V2 EA remains a single local AUDUSD tester foundation with a provisional reset and no live broker connection.

The independent Python ledger oracle verifies entry and exit prices, reserve and notional constraints, daily loss, floating and closed halt events, and unresolved termination from the enriched CSV. A synthetic test checked an overrun, a corrupt equity value, and a truncated open ledger. The oracle does not establish that the tester supplied all ticks or that the input signal clock is correct. [V2 validation instructions](../mt5/README.md)

MetaEditor and Wine were unavailable. There is no compiled artifact, native log, or Strategy Tester pass for V2. **Next technical priority:** compile V2 in native MetaEditor, run one authorized local real-tick Strategy Tester pass, and reconcile its CSV and tick records with the oracle. No live attachment, account activity, reserved-date access, deployment or merge occurred.

## Reproduce

```bash
set -o pipefail
python -B -m research.issue9_ledger_audit "$EV_H1" "$CALENDAR" evidence/issue8-ledgers.json.gz \
  | cmp - evidence/issue9-ledger-audit.json
TRILLZZ_EV_D1="$EV_D1" TRILLZZ_AUDUSD_ORIGINAL="$OCT_ZIP" python -B -m unittest discover -s tests -v
python -B -m research.mt5_paper_ledger "$TESTER_LEDGER" --hold-hours 12
sha256sum -c evidence/issue9-sha256.txt
```
