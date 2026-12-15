# Reproduction commands

Run from the package root. PowerShell 7.7.0 was used for orchestration.

```powershell
Get-FileHash TB04/acceptance.test.mjs, TB04/fixture.mjs
$env:TB04_TARGET='baseline'
node --test --test-reporter=tap TB04/acceptance.test.mjs
$env:TB04_TARGET='corrected'
node --test --test-reporter=tap TB04/acceptance.test.mjs
node TB04/crash-drill.mjs
node TB04/native-paper.mjs prepare native-new
```

The baseline process exits 1 and the corrected process exits 0. TAP paths from the actual red execution were sanitized. If capturing new TAP, sanitize local stack paths before handing off the file.

Historical recovery uses the already-existing validation root and two authorised archive reports. The report files themselves are excluded and their previously pinned SHA-256 values are in the recovery manifest.

```powershell
node TB04/recover.mjs VALIDATION_ROOT fresh-recovery ARCHIVE_REPORT_A ARCHIVE_REPORT_B
python independent/decode_bi5.py ARCHIVED_BI5 fresh-decoded.json --date 2017-12-07 --symbol XAUUSD --scale 1000 --hour 13 --source https://www.dukascopy.com/datafeed/XAUUSD/2017/11/07_ticks.bi5 --sha256 35bbba195962d9283f87c7e75221957f1e0fc69f78847562a6563872c0157208
```

For any future separately authorised native work, compile the provided `TB04Paper.mq5` in the isolated environment and use Math calculations mode with the two prepared CSV fixtures in its tester file sandbox. No trading account or live chart deployment is part of the preparation. The EA consumes the supplied synthetic BBO events directly. It should emit each symbol's `-config.csv`, `-echo.csv` and `-fills.csv` in the tester file sandbox. Then compare the returned outputs:

```powershell
node TB04/native-paper.mjs verify TB04/native-prepared RETURNED_PAPER_OUTPUTS
```

Verification hashes the consumed configuration/event sequence and compares fills in order. An altered exit price or event tape fails. Positive controls in the package came from Node, and no MT5 output is asserted for them.
