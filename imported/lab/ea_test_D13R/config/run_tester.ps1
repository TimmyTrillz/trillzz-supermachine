param([string]$Name,[int]$MaxMin=110)
$ErrorActionPreference='Stop'
$D="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
$ini="C:\Users\joshp\trillzz-shared\ea_test_D13R\config\TRZ_TESTER_$Name.ini"
if(Get-Process terminal64 -EA SilentlyContinue){ 'ABORT: terminal64 already running, not touched'; exit 2 }
$sec='';$enabled=$null
foreach($l in Get-Content "$D\config\common.ini"){ if($l -match '^\[(.+)\]'){$sec=$Matches[1]} elseif($sec -eq 'Experts' -and $l -match '^Enabled=(\d)'){$enabled=$Matches[1]} }
if($enabled -ne '0'){ "ABORT: Algo Trading flag is '$enabled'"; exit 3 }
if(Get-ChildItem "$D\MQL5\Profiles\Charts\TRZ_TESTER" -Filter *.chr | Select-String 'CVM' -List){ 'ABORT: profile holds bot'; exit 4 }
function ReadNew([string]$f,[long]$off){ if(!(Test-Path $f)){return ''}; $s=[IO.File]::Open($f,'Open','Read','ReadWrite'); try{ if($off -ge $s.Length){return ''}; [void]$s.Seek($off,'Begin'); $r=New-Object IO.StreamReader($s,[Text.Encoding]::Unicode); return $r.ReadToEnd() } finally{$s.Dispose()} }
$day=Get-Date -Format yyyyMMdd; $J="$D\logs\$day.log"; $off=0; if(Test-Path $J){$off=(Get-Item $J).Length}
$t0=Get-Date
$me=Start-Process 'C:\Program Files\MetaTrader 5\terminal64.exe' -ArgumentList "/config:`"$ini`" /profile:TRZ_TESTER" -PassThru
function Get-Mine { Get-CimInstance Win32_Process | ? { ($_.Name -match 'terminal64|metatester64') -and ($_.ProcessId -eq $me.Id -or $_.ParentProcessId -eq $me.Id) } }   # D13R fix: only ever kill what this launcher started
function Stop-Mine { Get-Mine | % { Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue } }
"started $t0"; $gone=0; $verdict=''
while($true){
  Start-Sleep -Milliseconds 700
  $txt=ReadNew $J $off
  $bad=$txt -split "`r?`n" | Where-Object { $_ -match 'CVM' -or ($_ -match '\tExperts\t.*loaded' ) -or $_ -match 'automated trading is enabled' }
  if($bad){ Stop-Mine; $verdict='ABORT-KILLED: '+($bad -join ' | '); break }
  if(Get-Process terminal64 -EA SilentlyContinue){$gone=0}else{$gone++}
  $noflag=Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" | ? { $_.CommandLine -and $_.CommandLine -notmatch '/profile:TRZ_TESTER' }
  if($noflag){ $det=($noflag | % { "pid=$($_.ProcessId) parent=$($_.ParentProcessId) mine=$($_.ProcessId -eq $me.Id -or $_.ParentProcessId -eq $me.Id) cmd=$($_.CommandLine)" }) -join ' || '; Stop-Mine; $verdict="ABORT-KILLED(own only): terminal without the empty-profile flag seen: $det"; break }
  if($gone -ge 20){ $verdict='exited normally'; break }   # ~14s grace covers a LiveUpdate relaunch
  if(((Get-Date)-$t0).TotalMinutes -gt $MaxMin){ Stop-Mine; $verdict='TIMEOUT-KILLED'; break }
}
"$verdict after $([int]((Get-Date)-$t0).TotalSeconds)s"
'--- terminal journal (account and network lines removed)'
(ReadNew $J $off) -split "`r?`n" | Where-Object { $_ -and $_ -notmatch '\tNetwork\t|login|authoriz|account|\d+\.\d+\.\d+\.\d+' }

