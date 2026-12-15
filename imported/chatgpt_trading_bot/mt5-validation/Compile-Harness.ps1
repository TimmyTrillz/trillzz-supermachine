[CmdletBinding()]
param(
    [string]$MetaEditor = 'C:\Program Files\MetaTrader 5\metaeditor64.exe'
)

$ErrorActionPreference = 'Stop'
$editor = Get-Item -LiteralPath $MetaEditor
$source = Join-Path $PSScriptRoot 'src'
$runName = 'compile-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$run = Join-Path $PSScriptRoot "evidence/$runName"
New-Item -ItemType Directory -Path $run | Out-Null

$main = Join-Path $run 'TjRiskGateHarness.mq5'
$header = Join-Path $run 'RiskGate.mqh'
$execution = Join-Path $run 'ExecutionRisk.mqh'
$log = Join-Path $run 'compile.log'
$binary = [IO.Path]::ChangeExtension($main, '.ex5')
Copy-Item -LiteralPath (Join-Path $source 'TjRiskGateHarness.mq5') -Destination $main
Copy-Item -LiteralPath (Join-Path $source 'RiskGate.mqh') -Destination $header
Copy-Item -LiteralPath (Join-Path $source 'ExecutionRisk.mqh') -Destination $execution

$arguments = @('/compile:"' + $main + '"', '/log:"' + $log + '"')
$child = Start-Process -FilePath $editor.FullName -ArgumentList $arguments -PassThru -WindowStyle Hidden
if (!$child.WaitForExit(30000)) {
    throw "Compiler did not exit within 30 seconds. Evidence directory: $run"
}
if (!(Test-Path -LiteralPath $log)) {
    throw "No compiler log was produced. Evidence directory: $run"
}

$diagnostics = Get-Content -LiteralPath $log -Raw
$summary = [regex]::Match($diagnostics, '(?im)^Result:\s*(\d+) errors?,\s*(\d+) warnings?[^\r\n]*')
$success = $summary.Success -and $summary.Groups[1].Value -eq '0' -and
    $summary.Groups[2].Value -eq '0' -and (Test-Path -LiteralPath $binary)
$paths = @($main, $header, $execution, $log)
if (Test-Path -LiteralPath $binary) { $paths += $binary }

$record = [ordered]@{
    evidence_type = 'compilation'
    utc = (Get-Date).ToUniversalTime().ToString('o')
    compiler_path = $editor.FullName
    compiler_version = $editor.VersionInfo.FileVersion
    compiler_exit_code = $child.ExitCode
    success = $success
    diagnostics = $summary.Value
    sha256 = @(Get-FileHash -LiteralPath $paths | ForEach-Object {
        [ordered]@{ file = Split-Path -Leaf $_.Path; hash = $_.Hash }
    })
}
$record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $run 'manifest.json') -Encoding utf8
Write-Output "$($summary.Value) [$run]"
if (!$success) { throw "Build verification failed. Evidence directory: $run" }
