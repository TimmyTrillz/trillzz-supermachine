# runs a list "name" or "name:seedrun"; seeds terminal Files\TRZ_PAPER from a previous run's output, removes it afterwards
param([string[]]$Runs)
$A='C:\Users\joshp\trillzz-shared\ea_test_A13'; $F="$env:APPDATA\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Files\TRZ_PAPER"
if(Test-Path $F){ 'ABORT: live Files\TRZ_PAPER already exists, not touched'; exit 5 }
foreach($r in $Runs){
 $n,$seed=$r -split ':'; "##### $n (seed: $seed)"
 if($seed){ New-Item -ItemType Directory $F | Out-Null; Copy-Item "$A\out\$seed\state.csv","$A\out\$seed\acted.csv" $F }
 $o=powershell -NoProfile -ExecutionPolicy Bypass -File "$A\config\run_tester.ps1" -Name $n -MaxMin 240
 $o | Set-Content "$A\out\logs\launcher_$n.txt" -Encoding utf8; $o
 if($seed){ Remove-Item "$F\state.csv","$F\acted.csv"; Remove-Item $F }
 if(-not ($o -match '^exited normally')){ 'STOPPING'; exit 1 }
 powershell -NoProfile -ExecutionPolicy Bypass -File "$A\config\collect.ps1" -Name $n; Start-Sleep 5 }
