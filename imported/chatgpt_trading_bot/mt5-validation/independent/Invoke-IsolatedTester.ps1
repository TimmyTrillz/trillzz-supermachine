[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PlanPath,
    [string]$ProfileDirectory,
    [switch]$Run
)

$ErrorActionPreference = 'Stop'
$planFile = Get-Item -LiteralPath $PlanPath
$plan = Get-Content -LiteralPath $planFile.FullName -Raw | ConvertFrom-Json
$invariant = [Globalization.CultureInfo]::InvariantCulture
if ($plan.symbol -notmatch '^[A-Za-z0-9_.#-]{1,32}$' -or $plan.period -notmatch '^(M(1|2|3|4|5|6|10|12|15|20|30)|H(1|2|3|4|6|8|12)|D1|W1|MN1)$' -or
    $plan.currency -cnotmatch '^[A-Z]{3}$' -or [string]$plan.deposit -notmatch '^[1-9][0-9]{0,7}$' -or
    [string]$plan.leverage -notmatch '^[1-9][0-9]{0,3}$' -or
    [string]$plan.delayMs -notmatch '^[0-9]{1,6}$' -or $plan.delayMs -gt 600000 -or
    [string]$plan.localAgentPort -notmatch '^[0-9]{4,5}$' -or $plan.localAgentPort -notin (31000..31999) -or
    [string]$plan.timeoutSeconds -notmatch '^[1-9][0-9]{0,3}$' -or $plan.timeoutSeconds -gt 1800) {
    throw 'Invalid tester plan fields.'
}
$from = [datetime]::ParseExact($plan.fromDate, 'yyyy.MM.dd', $invariant)
$to = [datetime]::ParseExact($plan.toDate, 'yyyy.MM.dd', $invariant)
if ($from -ge $to) { throw 'Tester dates are reversed or empty.' }

$binary = Get-Item -LiteralPath (Join-Path $planFile.DirectoryName $plan.binary)
if ($binary.Extension -ine '.ex5' -or (Get-FileHash -LiteralPath $binary.FullName).Hash -ine $plan.binarySha256) {
    throw 'EX5 does not match the pinned plan digest.'
}
$set = $null
if ($plan.inputSet) {
    $set = Get-Item -LiteralPath (Join-Path $planFile.DirectoryName $plan.inputSet)
    if ($set.Extension -ine '.set' -or (Get-FileHash -LiteralPath $set.FullName).Hash -ine $plan.inputSetSha256) {
        throw 'SET file does not match the pinned plan digest.'
    }
}

$profile = $null
if ($Run) {
    if (!$ProfileDirectory) { throw 'Supply a dedicated, already authenticated portable demo profile.' }
    $profile = Get-Item -LiteralPath $ProfileDirectory
    $markerFile = Join-Path $profile.FullName 'tj-isolated-demo.json'
    $marker = Get-Content -LiteralPath $markerFile -Raw | ConvertFrom-Json
    if (!$profile.PSIsContainer -or $profile.LinkType -in @('Junction', 'SymbolicLink') -or
        $marker.purpose -ne 'tj-independent-mt5-demo' -or $marker.server -notmatch '^(?i:[A-Z0-9_.-]*demo[A-Z0-9_.-]*)$' -or
        $profile.FullName -match '(?i)^[A-Z]:\\Program Files(?: \(x86\))?\\' -or
        $profile.FullName -match '(?i)(?:\\\.mt5\\|\\MetaQuotes\\Terminal\\|\\APEX\\)') {
        throw 'Expected a separately staged portable directory and a demo-only profile marker.'
    }
    foreach ($path in @('terminal64.exe', 'metatester64.exe', 'config/accounts.dat', 'MQL5', 'logs')) {
        $item = Get-Item -LiteralPath (Join-Path $profile.FullName $path)
        if ($item.LinkType -in @('Junction', 'SymbolicLink')) { throw 'Linked terminal profile files are unsupported.' }
    }
    $terminal = Join-Path $profile.FullName 'terminal64.exe'
    foreach ($name in @('terminal64.exe', 'metatester64.exe')) {
        $pin = @($marker.binaries | Where-Object file -EQ $name)
        if ($pin.Count -ne 1 -or (Get-FileHash -LiteralPath (Join-Path $profile.FullName $name)).Hash -ine $pin[0].sha256) {
            throw 'The isolated terminal or agent differs from the staged profile marker.'
        }
    }
    if (Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object Path -EQ $terminal) {
        throw 'Close the isolated demo terminal before launching the batch test.'
    }
    if (Get-NetTCPConnection -LocalPort $plan.localAgentPort -State Listen -ErrorAction SilentlyContinue) {
        throw 'The dedicated local tester port is already in use.'
    }
    $latestAuthorization = Get-ChildItem -LiteralPath (Join-Path $profile.FullName 'logs') -File -Filter '*.log' |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 5 | ForEach-Object {
            Get-Content -LiteralPath $_.FullName -Tail 1500 | Where-Object {
                $_ -match "(?i)\b(?:authorized on|login to|logging in to|authorize on)\s+"
            } | Select-Object -Last 1
        } | Select-Object -First 1
    $serverPattern = "(?i)\bauthorized on\s+" + [regex]::Escape($marker.server) + "(?=\s|[(),]|$)"
    if (!$latestAuthorization -or $latestAuthorization -notmatch $serverPattern) {
        throw 'The latest isolated terminal journal does not verify successful authorization on its marked demo server.'
    }
}

$id = 'tj-real-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$evidence = (New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot "evidence/$id")).FullName
$setLine = if ($set) { "ExpertParameters=$id.set" } else { '' }
$ini = Join-Path $evidence 'tester.ini'
@"
[Experts]
AllowLiveTrading=0
AllowDllImport=0
Enabled=0
Account=0
Profile=0

[Tester]
Expert=TjIndependent\$id\candidate.ex5
$setLine
Symbol=$($plan.symbol)
Period=$($plan.period)
Model=4
ExecutionMode=$($plan.delayMs)
FromDate=$($plan.fromDate)
ToDate=$($plan.toDate)
Optimization=0
ForwardMode=0
Deposit=$($plan.deposit)
Currency=$($plan.currency)
Leverage=1:$($plan.leverage)
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Port=$($plan.localAgentPort)
Report=TjReports\$id.htm
ReplaceReport=0
ShutdownTerminal=1
"@ | Set-Content -LiteralPath $ini -Encoding ascii

$record = [ordered]@{
    evidence_type = if ($Run) { 'native_real_tick_attempt' } else { 'launcher_prepare_only' }
    test_started = $false
    utc = (Get-Date).ToUniversalTime().ToString('o')
    plan_sha256 = (Get-FileHash -LiteralPath $planFile.FullName).Hash
    binary_sha256 = $plan.binarySha256
    inputs_sha256 = if ($set) { $plan.inputSetSha256 }
    config_sha256 = (Get-FileHash -LiteralPath $ini).Hash
    report_sha256 = $null
    journal_sha256 = $null
    journal_quality = $null
    native_evidence_pending = $true
}
$manifest = Join-Path $evidence 'manifest.json'
$record | ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding utf8
if (!$Run) {
    Write-Output "Prepared real-tick tester configuration. No terminal launched. [$evidence]"
    return
}

try {
    $experts = New-Item -ItemType Directory -Path (Join-Path $profile.FullName "MQL5/Experts/TjIndependent/$id")
    Copy-Item -LiteralPath $binary.FullName -Destination (Join-Path $experts.FullName 'candidate.ex5')
    if ($set) {
        $inputs = New-Item -ItemType Directory -Path (Join-Path $profile.FullName 'MQL5/Profiles/Tester') -Force
        Copy-Item -LiteralPath $set.FullName -Destination (Join-Path $inputs.FullName "$id.set")
    }
    $reports = New-Item -ItemType Directory -Path (Join-Path $profile.FullName 'TjReports') -Force
    $testerDir = Join-Path $profile.FullName 'Tester'
    $logOffsets = @{}
    foreach ($log in @(Get-ChildItem -LiteralPath $testerDir -Recurse -File -Filter '*.log' -ErrorAction SilentlyContinue)) {
        $logOffsets[$log.FullName] = $log.Length
    }
    $child = Start-Process -FilePath $terminal -WorkingDirectory $profile.FullName -ArgumentList @('/portable',('/config:"' + $ini + '"')) -WindowStyle Hidden -PassThru
    $record.test_started = $true
    if (!$child.WaitForExit($plan.timeoutSeconds * 1000)) {
        $record.timed_out = $true
        if (!$child.HasExited) {
            $child.Kill()
            $child.WaitForExit()
        }
    }
    $record.terminal_exit_code = $child.ExitCode
    $newJournal = Join-Path $evidence 'tester-journal.txt'
    $appended = foreach ($log in @(Get-ChildItem -LiteralPath $testerDir -Recurse -File -Filter '*.log' -ErrorAction SilentlyContinue)) {
        $offset = [long]$logOffsets[$log.FullName]
        if ($log.Length -lt $offset) { throw 'An isolated tester log was replaced during the run.' }
        if ($log.Length -eq $offset) { continue }
        $stream = [IO.File]::Open($log.FullName, 'Open', 'Read', 'ReadWrite')
        try {
            $first = $stream.ReadByte()
            $second = $stream.ReadByte()
            $encoding = if ($first -eq 255 -and $second -eq 254) { [Text.Encoding]::Unicode } else { [Text.Encoding]::UTF8 }
            $stream.Position = $offset
            $reader = [IO.StreamReader]::new($stream, $encoding, ($offset -eq 0), 4096, $true)
            try { $reader.ReadToEnd() -replace "'\d{5,}'", "'[account]'" } finally { $reader.Dispose() }
        } finally { $stream.Dispose() }
    }
    if ($appended) {
        $appended | Set-Content -LiteralPath $newJournal -Encoding utf8
        $record.journal_sha256 = (Get-FileHash -LiteralPath $newJournal).Hash
        $qualityPath = Join-Path $evidence 'quality.json'
        $startWallMs = [DateTimeOffset]::new($from, [TimeSpan]::Zero).ToUnixTimeMilliseconds()
        & node (Join-Path $PSScriptRoot 'run.mjs') journal 4 $newJournal $qualityPath $startWallMs
        if ($LASTEXITCODE -ne 0) { throw 'Native tick journal verification failed to execute.' }
        $record.journal_quality = (Get-Content -LiteralPath $qualityPath -Raw | ConvertFrom-Json).kind
    }
    $report = Join-Path $reports.FullName "$id.htm"
    if (!(Test-Path -LiteralPath $report) -or $record.timed_out) { throw 'The isolated terminal did not produce a completed report.' }
    Copy-Item -LiteralPath $report -Destination (Join-Path $evidence 'tester.htm')
    $record.report_sha256 = (Get-FileHash -LiteralPath (Join-Path $evidence 'tester.htm')).Hash
    Write-Output "Report captured with journal classification '$($record.journal_quality)'. Inspect tick coverage before accepting the run. [$evidence]"
} finally {
    $record | ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding utf8
}
