[CmdletBinding()]
param(
    [ValidateSet('Apply','Verify','Trim','Preview')]
    [string]$Action = 'Verify',
    [ValidateSet(1,2,3,4,5,6,7,8,9)]
    [int]$Phase = 1,
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.9'
)
$ErrorActionPreference = 'Stop'
if ($Action -eq 'Preview' -and $Phase -ne 9) { throw 'Preview requires Phase 9' }
if ($Action -eq 'Trim' -and $Phase -notin 4,7,8) { throw 'Trim requires Phase 4, 7 or 8' }
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$map = Join-Path $root 'Content\Blackpine\Maps\L_Blackpine.umap'
$out = Join-Path $root "Saved\Blackpine\Phase$Phase"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$log = Join-Path $out "$Action-$stamp.log"
$backup = Join-Path $out "L_Blackpine-$stamp.umap"
if ($Action -ne 'Verify') {
    if ($Phase -ge 5) {
        $folder = if ($Phase -eq 9) { 'Weather' } elseif ($Phase -eq 8) { 'Remnants' } elseif ($Phase -eq 7) { 'Spillway' } elseif ($Phase -eq 6) { 'Thicket' } else { 'Wilds' }
        $wilds = Join-Path $root "Content\Blackpine\$folder"
        $copy = Join-Path $out "$folder-$stamp"
        if (Test-Path -LiteralPath $wilds) {
            Copy-Item -LiteralPath $wilds -Destination $copy -Recurse
        }
    }
    Copy-Item -LiteralPath $map -Destination $backup
    if ((Get-FileHash -LiteralPath $backup).Hash -ne (Get-FileHash -LiteralPath $map).Hash) { throw 'Map backup failed' }
}
$env:DREY_BLACKPINE_ACTION = $Action
$env:DREY_BLACKPINE_PHASE = $Phase
try {
    & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\Drey.uproject" -unattended -NoSplash -NoSound -NoCrashDialog -ForceLogFlush -NoP4 -NoLiveCoding -NoAutoSave -NoSaveConfig -Windowed -ResX=1152 -ResY=648 "-abslog=$log" "-ExecutePythonScript=$PSScriptRoot\phase1.py"
    if ($LASTEXITCODE -or !(Select-String -Quiet -LiteralPath $log -Pattern "BLACKPINE_PHASE${Phase}_OK")) {
        if ($Action -ne 'Verify' -and (!(Test-Path -LiteralPath $map) -or (Get-FileHash -LiteralPath $backup).Hash -ne (Get-FileHash -LiteralPath $map).Hash)) {
            Copy-Item -LiteralPath $backup -Destination $map -Force
        }
        if ($Action -ne 'Verify' -and $Phase -ge 5 -and (Test-Path -LiteralPath $copy)) {
            Get-ChildItem -LiteralPath $copy -File | Copy-Item -Destination $wilds -Force
        }
        throw "Check $log" 
    }
    Write-Host "Blackpine $Action passed. See $log"
} finally {
    Remove-Item Env:DREY_BLACKPINE_PHASE -ErrorAction SilentlyContinue
    Remove-Item Env:DREY_BLACKPINE_ACTION -ErrorAction SilentlyContinue
}

