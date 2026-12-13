[CmdletBinding()]
param([string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.9')
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out = Join-Path $root 'Saved\Orbital'
New-Item -ItemType Directory -Force -Path $out | Out-Null
if (Get-Process -Name UnrealEditor*,UnrealBuildTool -ErrorAction SilentlyContinue) {
    throw 'Wait for the editor and build queue to clear.'
}
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $editor "$root\Drey.uproject" -run=pythonscript "-script=$PSScriptRoot\build_orbital.py" -unattended -nosplash -nosound -nullrhi -nop4 "-abslog=$out\Import.log"
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$out\Import.log" -Quiet -Pattern 'ORBITAL_OK')) {
    throw "Orbital import failed. See $out\Import.log"
}
