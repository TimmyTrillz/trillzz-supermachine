# TB04 · MT5 Directive 003

12 December 2026 · Independent engineering evidence

## Results by evidence level

| Level | Result |
| --- | --- |
| Python 3.11.9, offline | Two fresh decodes of the pinned archived BI5 input reproduced 14,502 XAUUSD BBO ticks and the original decoded bytes. This is recovery of Directive 002 evidence. |
| Node 24.19.0, offline | Two fresh Directive 002 runs each passed 24 tests and reproduced the pinned ledger byte-for-byte. The independent observer verified all four fill rows and generated identical hashes for 14,506 quote and scripted-event equity marks. |
| Node 24.19.0, new synthetic checks | Frozen baseline ran 13 tests with 3 passes and 10 failures. Separate TB04 corrections passed all 13 with the same test/fixture hashes. Two supplemental child-process exits exercised restart before and after a simulated fill. |
| MT5 native during Directive 003 | No execution or compilation. |
| Historical native evidence recovered | The archived build-6410 compiler artifacts and 21/21 Math calculations journal marker were verified against manifests and the original EX5 digest. The two archived report hashes matched their previous pins and their English Deals tables yielded 110 rows each. This is format/import evidence. |
| TB04 paper-on-native comparison | **PREPARED**. Matching EURUSD and USDJPY tapes/configurations and MQL5 paper source are supplied. The Node controls detect a one-point exit mismatch in each case. The native source remains uncompiled and unrun. |
| Search D v0.14 | **BLOCKED**. No versioned read-only source and include bundle was found in the checked current and archived project copies. No Search D execution claim was tested. |

## Recovery reconciliation

| Item | Result in both reruns |
| --- | --- |
| Quote range | 2017-12-07 13:00:00.060–13:59:59.970 UTC |
| Observed bid/ask records | 14,502 |
| Generated or unknown records | 0 |
| Equal timestamps / unchanged adjacent bid-ask pairs | 0 / 1 |
| Spread in integer quote points, min / mean / max | 100 / 218.68893945662668 / 358 |
| Scripted fills | 4, separate from observed quotes |
| Commissions / swaps / other fees | −60 / 0 / 0 cents |
| Final balance / floating / equity | 499881 / 0 / 499881 cents |
| Maximum peak-to-trough drawdown | 156 cents |

The original ledger preserved summary marks only. The observer recomputed each quote/decision mark twice and matched the original reported peak, drawdown and final floating equity. Each fill row, timestamp, fee and resulting balance is in the two comparison tables. The preliminary audit's first reported mismatch was a transcription error in TB04's expected ledger digest. That failed attempt is preserved. With the known pin transcribed correctly, the original archive and recovery reruns had no mismatch. Digests without historical pins are clearly marked as observed. Both original reports were recovered and checked locally. They are excluded from this package.

## Protective execution and entry gates

| Fixture | Gap time | Entry / exit points | Gross P&L | Commission | Final balance |
| --- | --- | --- | --- | --- | --- |
| EURUSD long | +5 seconds | 110006 / 109908 | −98 cents | −10 cents | 499892 cents |
| USDJPY short | +5 seconds | 149998 / 150092 | −63 cents | −10 cents | 499927 cents |

The scheduled close at +2 seconds is blocked by the 60-second discretionary hold. The liquidation side gaps through the stop at +5 seconds, fills adversely on that quote, and the +20 second recovery cannot undo it. The original replay passed the two stop arithmetic checks without applying a discretionary hold. Its first observed behavioral failure was the invalid zero quote aborting the entire replay, which prevented testing execution on the next executable quote. The TB04 overlay invalidates that quote and requires a fresh executable price before filling.

Read, write and publication-rename failures fence both synthetic entry routes. The process-exit drill retained an uncertain submission until it could reconcile positive final or open evidence. Reconciliation checks ID, state, side, size, symbol, stop and pending expiry. Wrong schema, checksum corruption, NaN, invalid pip or conversion, a future bar, a stale or future tick, a disconnected session, and forced liquidation all prevent new risk on the exercised signal and keepalive routes. The TB04 overlay is research code for those fixtures. It is separate from Directive 002's portfolio/risk budget module and has no MT5 order route.

## Official rule checks

The frozen Quick Strike example gives 40% because $40 of $100 in positive recorded profit came from a 10-second position. A quick loss is excluded. The warning starts at 20%, with the threshold at 30%. The official text uses both “within” and “under” around 30 seconds and does not establish exact-boundary timestamp handling, so TB04 reports a range and unresolved status for a positive exactly-30-second trade. Challenge progression and funded-cycle consequences differ. An authorised dashboard or written FundedNext confirmation is needed for the exact-duration boundary. [Quick Strike terms](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext)

The original official-terms JSON was hashed and preserved. Synthetic checks retain the October 12, 2026 cohort boundary and verify the previously defined limits without treating them as account-specific entitlement. The supplied +02:00/+03:00 offsets use explicit synthetic cutover times and yield 23- and 25-hour broker days. The tests inject stale and disconnected states even when a tester flag is true. Strategy Tester `TimeGMT()` is simulated server time. TB04 refuses to infer UTC from it without a wall-time map. [Stellar Lite terms](https://help.fundednext.com/en/articles/17253939-stellar-lite-account) · [Trading-day cohorts](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges) · [Daily reset](https://help.fundednext.com/en/articles/8394309-when-does-the-daily-loss-limit-reset-with-fundednext-cfd) · [MT5 tester clock](https://www.mql5.com/en/docs/runtime/testing)

## Boundaries and smallest dependencies

The prepared native comparison would compare two paper execution implementations on the same ordered fixture and does not establish broker fills, native quote delivery, funded performance, or APEX strategy parity. It needs an authorised isolated validation environment to compile and run the no-order MQL5 fixture and return its config, tape echo and fill outputs. Search D needs only a read-only v0.14 source/include snapshot with a version and hash. Firm confirmation is still needed for positive trades of exactly 30 seconds.

No terminal was launched, signed in or accessed in this directive. No tester data, holdout or strategy run was touched. No account settings, Algo Trading state, orders or deployment were changed.
