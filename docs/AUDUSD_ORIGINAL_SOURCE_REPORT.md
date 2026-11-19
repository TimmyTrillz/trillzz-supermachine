# AUDUSD original source audit

## Observed from the private upload

The uploaded `AUDUSD_TICKS_OCT2026.zip` matches the supplied SHA-256 `eead34cab31d61e2583c1f00533b9366764f7725b1aa185d1ba99644472fa25e`. It contains one tab-delimited MetaTrader member, `AUDUSD_TICKS_OCT2026.csv`. The member SHA-256 is `1849eca2ccdc29e5e0389ac7b4ad5b84ca5f6173418032e47d0a328a8f3eda17`. Source wall times span October 1 at 18:00:00.064 through October 30 at 23:00:00.989. The dates and times refer to the source clock, whose UTC relationship is unverified.

| Check | Result |
|---|---:|
| Source events | 3,373,787 |
| Bid only, flag 2 | 1,580,403 |
| Ask only, flag 4 | 1,448,888 |
| Both sides, flag 6 | 344,496 |
| Adjacent events sharing a wall timestamp | 33,897 |
| Initial incomplete state | 1 |
| Zero-spread reconstructed states | 529,568 |
| Crossed reconstructed states | 0 |
| Spread at or above 0.00100 price units | 16,991 |

[Daily audit JSON](../evidence/audusd-oct2026-source-audit.json) gives counts and min/max spreads by source date. Most dates had zero-spread states. October 27 and 28 had none and had 69,431 and 69,905 events respectively. October 5 had the widest observed spread, 0.00295 price units, and 33,174 zero-spread states. The threshold of 0.00100 is a diagnostic chosen for this report. The counts describe each reconstructed state after a source event, including states with an older quote side. They do not establish executable liquidity or the cause of any anomaly.

## Adapter and verification

`metatrader_audusd.py` checks the original compressed bytes before parsing. It validates the exact member name, header, timestamp precision, positive prices, field shapes and update flags. Each event keeps its one-based source sequence and independent last-update time for Bid and Ask. Equal timestamps preserve source order. Blank sides preserve the last observed side without refreshing it. The first row has no Ask and stays incomplete.

Events stay on the source clock for the audit. Executable quote construction requires an independently documented IANA clock and evidence digest from the caller. Ambiguous or nonexistent wall times, incomplete quotes, nonpositive spreads, and stale sides block conversion. The resulting quote retains both update times, which are also checked at simulated execution. The existing two-second execution ceiling and funded-account limits stay in place. The existing normalized CSV importer remains available.

Run with Python 3.12.14. Set `ORIGINAL` to the private ZIP path.

```bash
python -B metatrader_audusd.py "$ORIGINAL" \
  --sha256 eead34cab31d61e2583c1f00533b9366764f7725b1aa185d1ba99644472fa25e \
  --wide-threshold 0.00100
TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/audusd-oct2026-sha256.txt
```

The [full suite](../evidence/audusd-oct2026-tests.txt) passed 79 tests in 16.135 seconds with the private original supplied. Parser and execution-boundary tests use synthetic fixtures. The ZIP and raw rows remain outside Git.

## Blockers and next work

GitHub returned HTTP 403 for the Issue #5 API and 404 for the web endpoint. The adapter follows the format verified in the ZIP and the requirements supplied in chat. Review against the full issue text remains open.

The next code change is to wire the verified clock mapping and session evidence into an ordered replay harness carrying both sides' age through execution. This requires the exporter’s time zone or dated clock-offset evidence and independent verification of the archived input. If the clock cannot be represented uniquely with an IANA mapping, add a sourced timestamp mapping before replay. Broker contract, trading calendar, commission, financing and margin evidence are still required for execution and sizing validation. No profitability test was run.
