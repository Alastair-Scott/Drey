[CmdletBinding()]
param(
    [ValidateSet('Build','Geometry','Import','Check','Capture')]
    [string]$Action = 'Build',
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.9',
    [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out = Join-Path $root 'Saved\Blackpine'
New-Item -ItemType Directory -Force -Path $out | Out-Null
if ($Action -in 'Geometry','Build') {
    & $Blender -b -t 6 --factory-startup --python-exit-code 1 -P "$PSScriptRoot\valley.py"
    if ($LASTEXITCODE) { throw 'Valley geometry failed' }
    if ($Action -eq 'Geometry') { return }
}
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$flags = @("$root\Drey.uproject",'-unattended','-NoSplash','-NoSound','-NoP4',"-abslog=$out\$Action.log")
if ($Action -eq 'Capture') {
    $flags += @('/Game/Blackpine/Maps/L_Blackpine',"-ExecutePythonScript=$PSScriptRoot\capture.py",'-NoLiveCoding','-Windowed','-ResX=1152','-ResY=648')
} elseif ($Action -eq 'Check') {
    $flags += @('/Game/Blackpine/Maps/L_Blackpine',"-ExecutePythonScript=$PSScriptRoot\check.py",'-NoLiveCoding','-Windowed','-ResX=800','-ResY=450')
} else {
    $script = 'level.py'
    $flags += @('-NoLiveCoding',"-ExecutePythonScript=$PSScriptRoot\$script",'-nullrhi')
}
& $editor @flags
if ($LASTEXITCODE -or !(Select-String -Quiet -LiteralPath "$out\$Action.log" -Pattern 'BLACKPINE_OK')) { throw "Check $out\$Action.log" }



