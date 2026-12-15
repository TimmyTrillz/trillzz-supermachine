# Reproduction

Local Python 3.11.9, Node 24.19.0 and PowerShell 7.7.0 were used. Commands are relative to the D005 directory and use placeholders for the private archive and the prior baseline.

```text
python -B attached/replay.py PINNED_SEARCH_D_ZIP
python -B audit.py attached READ_ONLY_D004_PYTHON_BASELINE fresh-model-output
python -B trace_prior.py fresh-model-output prior-fixture.json
node independent-005.mjs independent-new.json
node reconcile-suites.mjs replay-local.log D004_SEARCH_D_RESULTS suites-new.json
node native-inputs.mjs independent-new.json FRESH_NATIVE_FIXTURE_FOLDER
node trace-observer.mjs D003_DECODED_TICKS D003_PLAN D003_COMPARISON marks-new.csv
```

Run the attached replay from a fresh working directory. Node sources keep their relative TB04 and independent parents. The verified original Search D sources and archive are external inputs. All commands are offline and have no MT5 runtime side effects. The MQL source remains static preparation.
