[CmdletBinding()]
param(
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.9',
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$projectFile = Join-Path $projectRoot 'Drey.uproject'
$buildScript = Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'
$editorCommand = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$importScript = Join-Path $PSScriptRoot 'import_creatures.py'
$importLog = Join-Path $projectRoot 'Saved\Logs\CreatureImport.log'

if (-not (Test-Path -LiteralPath $buildScript) -or -not (Test-Path -LiteralPath $editorCommand)) {
    throw 'Finish installing Unreal Engine 5.9 in Epic Games Launcher first, or supply -EngineRoot.'
}

if (-not $SkipBuild) {
    & $buildScript DreyEditor Win64 Development "-Project=$projectFile" -WaitMutex -NoHotReloadFromIDE
    if ($LASTEXITCODE -ne 0) { throw "Editor build failed with exit code $LASTEXITCODE" }
}

New-Item -ItemType Directory -Force -Path (Split-Path $importLog -Parent) | Out-Null
& $editorCommand $projectFile -run=pythonscript "-script=$importScript" -unattended -nosplash -nullrhi -nosound -nop4 "-abslog=$importLog"
if ($LASTEXITCODE -ne 0) { throw "Creature import failed with exit code $LASTEXITCODE. See $importLog" }
$reportPath = Join-Path $projectRoot 'Saved\CreatureImportReport.json'
$report = Get-Content -Raw -LiteralPath $reportPath | ConvertFrom-Json
if (-not $report.passed) { throw 'The creature import did not produce a passing report.' }
Write-Host "Imported $($report.creatures.Count) creatures. Open /Game/CreatureLab/CreatureLab in Drey."
