param(
    [Parameter(Mandatory)] [string]$TerminalData,
    [string]$Terminal = 'C:/Program Files/MetaTrader 5/terminal64.exe',
    [string[]]$Runs = @('pullback-baseline','reversal-baseline','pullback-stress','reversal-stress')
)
$ErrorActionPreference = 'Stop'
$v2 = $PSScriptRoot
$common = Join-Path (Split-Path -Parent $TerminalData) 'Common/Files'
if (!(Test-Path (Join-Path $TerminalData 'bases/MetaQuotes-Demo'))) {
    throw 'Select the MT5 data directory with the MetaQuotes-Demo historical cache.'
}
Copy-Item (Join-Path $v2 'StellarEURUSDResearch.ex5') (Join-Path $TerminalData 'MQL5/Experts/StellarEURUSDResearch.ex5') -Force
Copy-Item (Join-Path $v2 '../artifacts/stellar-news.csv') (Join-Path $TerminalData 'MQL5/Files/stellar-news.csv') -Force
foreach ($run in $Runs) {
    if ($run -notin @('pullback-baseline','reversal-baseline','pullback-stress','reversal-stress')) {
        throw "Unknown research run $run"
    }
    $preset = Get-Content (Join-Path $v2 "presets/$run.ini") -Raw
    $tag = 'stellar-v2-' + $run + '-' + [DateTime]::UtcNow.ToString('yyyyMMddHHmmssfff')
    $preset = $preset -replace '(?m)^Report=[^\r\n]+',"Report=$tag"
    $preset = $preset -replace '(?m)^AuditFile=[^\r\n]+',"AuditFile=$tag.csv"
    $ini = Join-Path ([IO.Path]::GetTempPath()) "$tag.ini"
    $preset | Set-Content -LiteralPath $ini -Encoding ascii
    $started = [datetime]::Now
    $process = Start-Process -FilePath $Terminal -ArgumentList ('/config:' + $ini) -WindowStyle Hidden -Wait -PassThru
    $audit = Join-Path $common "$tag.csv"
    if ($process.ExitCode -ne 0 -or !(Test-Path $audit) -or (Get-Item $audit).Length -eq 0) {
        throw "MT5 did not finish $run with an audit. Exit code $($process.ExitCode). Check the Tester log."
    }
    $out = Join-Path $v2 'artifacts'
    Copy-Item -LiteralPath $audit -Destination (Join-Path $out "$run.csv") -Force
    Copy-Item -LiteralPath $ini -Destination (Join-Path $out "$run.ini") -Force
    $log = Get-ChildItem (Join-Path $TerminalData 'Tester/logs') -Filter '*.log' -File |
        Where-Object LastWriteTime -GE $started | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($log) {
        Select-String -LiteralPath $log.FullName -Pattern 'real ticks absent|ticks, .* bars generated|final balance|automatic testing finished|SpreadMultiplier=|Candidate=|AuditFile=' |
            Select-Object -Last 8 | ForEach-Object Line | Set-Content (Join-Path $out "$run.log")
    }
    Write-Output "Completed $run ($((Get-Item $audit).Length) bytes)"
}
