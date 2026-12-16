# Expand recordings made on a single cooked build using that cook's stable shader keys.
param(
    [Parameter(Mandatory)][string]$Recordings,
    [string]$Engine = 'C:\Program Files\Epic Games\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$keys = "$root\Saved\Cooked\Windows\Drey\Metadata\PipelineCaches"
$inputs = @(Get-ChildItem -LiteralPath $Recordings -Recurse -File -Filter '*Drey_PCD3D_SM6_*.rec.upipelinecache')
if (!$inputs) { throw 'No Drey SM6 recordings found' }
$shaders = @('Global','Drey') | ForEach-Object {
    (Get-Item -LiteralPath "$keys\ShaderStableInfo-$_-PCD3D_SM6.shk").FullName
}
$work = New-Item -ItemType Directory -Force -Path "$root\Saved\PerfPass\Cache-$(Get-Date -Format yyyyMMdd-HHmmss)"
$cache = 'Drey_PCD3D_SM6.spc'
& "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\Drey.uproject" -run=ShaderPipelineCacheTools expand `
    $inputs.FullName $shaders "$work\$cache" -unattended -NoSteam -nullrhi -nop4 "-abslog=$work\expand.log"
if ($LASTEXITCODE -or !(Test-Path -LiteralPath "$work\$cache")) { throw "Cache expansion failed. See $work\expand.log" }
$destination = New-Item -ItemType Directory -Force -Path "$root\Build\Windows\PipelineCaches"
Copy-Item -LiteralPath "$work\$cache" -Destination $destination.FullName -Force
