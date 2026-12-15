# Reproduction commands

The original Directive 003 ZIP is a separate deliverable with the original filename and contents. The included excerpts retain its failed and successful runs. For the D004 package commands, supply the immutable verified original archive and ten extracted read-only members separately. Paths below are placeholders or relative.

```powershell
python -B TB04-D004/verify_search_d.py ORIGINAL_ARCHIVE READONLY_BASELINE
$env:TB04_TARGET='corrected'
node --test --test-reporter=tap TB04/acceptance.test.mjs
node TB04/crash-drill.mjs
New-Item -ItemType Directory fresh-output
node TB04-D004/independent.mjs fresh-output
python -B TB04-D004/search_d_audit.py READONLY_BASELINE fresh-output/frozen-scenarios.json fresh-output/search-d-results.json
node TB04-D004/trace-observer.mjs ORIGINAL_DECODED_TICKS ORIGINAL_PLAN D003_RERUN_COMPARISON fresh-output/marks.csv
```

The Python driver executes the original tests and stated interfaces. Individual intended failures are in the result JSON, so exit zero means the audit completed, not that those checks passed. Native MQL5 was inspected as text. To check the local commit tree, supply an authorised offline checkout as the optional third argument to the verifier.

For separate future authorisation only, stage the single EURUSD CSV in the tester file sandbox and compile the provided no-order MQL fixture. Use Strategy Tester Math calculations mode. The fixture works with injected synthetic quote events and does not establish broker fills or tick delivery. Once setup is authorised and outputs are returned, compare the native config and ordered echo hashes plus fill records:

```powershell
node TB04-D004/compare-native.mjs TB04-D004/native-prepared RETURNED_PAPER_OUTPUTS
```

The positive and deliberately changed outputs included here were fabricated as comparator controls using Node. No native outputs were available during Directive 004.
