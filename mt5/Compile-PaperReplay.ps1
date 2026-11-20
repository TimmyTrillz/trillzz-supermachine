# Local Windows only. Compiles source, never launches the terminal or tester.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$MetaEditor,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Native Windows MetaEditor is required.' }
$editor = (Resolve-Path -LiteralPath $MetaEditor).Path
if ([IO.Path]::GetFileName($editor) -notmatch '^metaeditor(64)?\.exe$') {
    throw 'Supply the native MetaEditor executable.'
}
$directoryPath = [IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path -LiteralPath $directoryPath) { throw 'Use a new output directory.' }
$directory = (New-Item -ItemType Directory -Path $directoryPath).FullName
$source = Join-Path $directory 'TrillzzPaperReplayV2Parity.mq5'
$log = Join-Path $directory 'compile.log'
$binary = Join-Path $directory 'TrillzzPaperReplayV2Parity.ex5'
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'TrillzzPaperReplayV2Parity.mq5') -Destination $source
$job = Start-Process -FilePath $editor -ArgumentList @(
    ('/compile:"{0}"' -f $source), ('/log:"{0}"' -f $log)
) -Wait -PassThru
if (!(Test-Path -LiteralPath $log) -or !(Test-Path -LiteralPath $binary)) {
    throw "No fresh compiler output. MetaEditor exit code: $($job.ExitCode)."
}
if ((Get-Content -LiteralPath $log -Raw) -notmatch '(?im)\b0 errors?\s*,\s*0 warnings?\b') {
    throw "No zero-errors, zero-warnings compiler summary. Preserve $log for review."
}
@($source, $binary, $log) | Get-FileHash -Algorithm SHA256 |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $directory 'sha256.json')
Write-Output "Compiler artifacts: $directory"
