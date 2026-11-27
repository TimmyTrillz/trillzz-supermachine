param(
    [Parameter(Mandatory)][string]$WarmedLab,
    [ValidateSet('restart','minimum')][string]$Scenario='restart',
    [ValidateRange(1024,65535)][int]$LocalAgentPort=31041,
    [switch]$RestoreSnapshot
)

$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../.mt5')).Path
$lab=(Resolve-Path -LiteralPath $WarmedLab).Path
if ((Split-Path -Parent $lab) -ne $root -or (Split-Path -Leaf $lab) -notlike 'orb-recovery-*') { throw 'Use a warmed disposable recovery instance.' }
if (Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $lab 'terminal64.exe') }) { throw 'The isolated instance is already running.' }
if (Get-NetTCPConnection -LocalPort $LocalAgentPort -State Listen -ErrorAction SilentlyContinue) { throw 'The dedicated agent port is already in use.' }

$snapshotPaths=@('history/EURUSD/2024.hcc','history/EURUSD/2025.hcc','ticks/EURUSD/202501.tkc','ticks/EURUSD/202502.tkc','ticks/EURUSD/202503.tkc')
$brokerPath='Bases/MetaQuotes-Demo'
if ($RestoreSnapshot) {
    foreach ($path in $snapshotPaths) {
        Copy-Item -LiteralPath (Join-Path $root "$brokerPath/$path") -Destination (Join-Path $lab "$brokerPath/$path") -Force
    }
}

$demo=Join-Path $env:APPDATA 'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075'
$latest=Get-ChildItem -LiteralPath (Join-Path $demo 'logs') -Filter '*.log' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5
$identity=$latest | ForEach-Object { Select-String -LiteralPath $_.FullName -Pattern "'(\d+)': authorized on MetaQuotes-Demo through" | Select-Object -Last 1 } | Select-Object -First 1
if (!$identity) { throw 'No verified existing MetaQuotes-Demo profile.' }
$login=$identity.Matches[0].Groups[1].Value
$tag='orb-agent-'+$Scenario+'-'+[guid]::NewGuid().ToString('N').Substring(0,6)
$preset=(Get-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.set") -Raw) -replace '(?m)^AuditFile=[^\r\n]+',"AuditFile=$tag.csv"
$config=(Get-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario.ini") -Raw).Replace('ProxyEnable=1','ProxyEnable=0').Replace('Server=MetaQuotes-Demo',"Server=MetaQuotes-Demo`r`nLogin=$login").Replace('[Tester]',"[Tester]`r`nPort=$LocalAgentPort") -replace '(?m)^Report=[^\r\n]+',"Report=$tag"
Set-Content -LiteralPath (Join-Path $lab "MQL5/Profiles/Tester/$Scenario.set") -Value $preset -Encoding ascii
$runtime=Join-Path $lab 'retry.ini'
$cache=Join-Path $lab 'config/accounts.dat'
$logs=@((Join-Path $lab 'logs'),(Join-Path $lab 'Tester/logs'))
$offsets=@{}
foreach ($file in (Get-ChildItem -LiteralPath $logs -Filter '*.log' -File -ErrorAction SilentlyContinue)) { $offsets[$file.FullName]=@(Get-Content -LiteralPath $file.FullName).Count }
$timedOut=$false
try {
    Copy-Item -LiteralPath (Join-Path $demo 'config/accounts.dat') -Destination $cache
    Set-Content -LiteralPath $runtime -Value $config -Encoding ascii
    $process=Start-Process -FilePath (Join-Path $lab 'terminal64.exe') -WorkingDirectory $lab -ArgumentList '/portable','/config:retry.ini' -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(180000)) { $timedOut=$true; Stop-Process -Id $process.Id }
} finally {
    Remove-Item -LiteralPath $runtime,$cache -ErrorAction SilentlyContinue
}
$evidence=foreach ($file in (Get-ChildItem -LiteralPath $logs -Filter '*.log' -File -ErrorAction SilentlyContinue | Where-Object BaseName -Match '^\d{8}$')) {
    "[$($file.Directory.Parent.Name)/logs/$($file.Name)]"
    Get-Content -LiteralPath $file.FullName | Select-Object -Skip ([int]$offsets[$file.FullName]) | Where-Object { $_ -notmatch 'previous successful authorization' } | ForEach-Object { $_ -replace "'\d+'","'[demo-login]'" }
}
$summary=$evidence | Where-Object { $_ -match 'VERIFY summary' } | Select-Object -Last 1
$integrity=foreach ($path in $snapshotPaths) {
    $copy=Join-Path $lab "$brokerPath/$path"
    $expected=(Get-FileHash -LiteralPath (Join-Path $root "$brokerPath/$path")).Hash
    $actual=if (Test-Path -LiteralPath $copy) { (Get-FileHash -LiteralPath $copy).Hash } else { 'missing' }
    "Snapshot $path unchanged=$($expected -eq $actual)"
}
Set-Content -LiteralPath (Join-Path $PSScriptRoot "$Scenario-dedicated-agent.log") -Value (@($evidence)+@($integrity)+"Runner requested_port=$LocalAgentPort restored_snapshot=$RestoreSnapshot timed_out=$timedOut summary_seen=$([bool]$summary)") -Encoding utf8
if (!$summary) { throw 'No EA assertion summary. Inspect the dedicated agent journal.' }
$summary
if ($summary -notmatch 'pass=1 ') { throw 'Native EA assertions failed.' }
