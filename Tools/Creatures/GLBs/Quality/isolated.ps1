param(
    [ValidateSet('Import','Check','Color','Final')][string]$Mode='Check',
    [ValidateSet('Pair','Heavies','All')][string]$Batch='Pair',
    [ValidatePattern('^BroodQuality[0-9]+$')][string]$Stage='BroodQuality01'
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../..").Path
$dir="$root/Saved/Brood/$Stage"
$project=(Resolve-Path -LiteralPath "$dir/$Stage.uproject").Path
$busy = Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%'" | Where-Object { $_.CommandLine -match 'BroodQuality[0-9]+' }
if ($busy) { throw 'A Brood quality commandlet is already running.' }
$log="$dir/$Mode$Batch-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
$env:BROOD_QUALITY_MODE=$Mode
$env:BROOD_QUALITY_BATCH=$Batch
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& $exe $project -run=pythonscript "-script=$PSScriptRoot/import_lods.py" -unattended -nosplash -nosound -nullrhi -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -corelimit=6 "-abslog=$log.log" > "$log.stdout"
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$log.log" -SimpleMatch "QUALITY DONE $Mode $Batch" -Quiet)) {
    Get-Content "$log.log" | Select-String 'LogPython: Error|LogPython: QUALITY|Fatal error|Error: ' | Select-Object -First 24 | ForEach-Object Line
    throw "See $log.log"
}
Select-String -LiteralPath "$log.log" -Pattern 'LogPython: QUALITY|Success -' | ForEach-Object Line
