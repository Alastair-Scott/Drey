param(
    [ValidateSet('Import','Check')] [string]$Mode = 'Check',
    [switch]$Refresh,
    [switch]$CombatStage,
    [switch]$MatriarchStage,
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.9'
)
$ErrorActionPreference = 'Stop'
if ($CombatStage -and $MatriarchStage) { throw 'Select one isolated project.' }
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out = Join-Path $root 'Saved\Audio'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$editors = Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%.exe'" |
    Where-Object { $CombatStage -or $MatriarchStage -or !$_.CommandLine -or $_.CommandLine -match 'Drey\.uproject' -or $_.CommandLine -notmatch '\.uproject' }
if ($editors -or (Get-Process UnrealBuildTool,Drey -ErrorAction SilentlyContinue)) {
    throw 'Wait for editor, game and build jobs to exit.'
}
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = Join-Path $root 'Drey.uproject'
if ($CombatStage -or $MatriarchStage) {
    $name = if ($MatriarchStage) { 'MatriarchStage' } else { 'CombatStage' }
    $out = Join-Path $out $name
    $project = Join-Path $out "$name.uproject"
    if (!(Test-Path -LiteralPath $project)) {
        New-Item -ItemType Directory -Force "$out\Content", "$out\Config" | Out-Null
        '{"FileVersion":3,"EngineAssociation":"5.9","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' |
            Set-Content -LiteralPath $project -Encoding ascii
    }
}
$log = Join-Path $out "Audio-$Mode-$(Get-Date -Format yyyyMMdd-HHmmss)-$PID.log"
$oldCheck = $env:DREY_AUDIO_CHECK
$oldRefresh = $env:DREY_AUDIO_REFRESH
try {
    $env:DREY_AUDIO_REFRESH = if ($Refresh) { '1' } else { '0' }
    $env:DREY_AUDIO_CHECK = if ($Mode -eq 'Check') { '1' } else { '0' }
    & $editor $project -run=pythonscript "-script=$PSScriptRoot\import_waves.py" -unattended -nosplash -nosound -NoLiveCoding -NoSteam -nullrhi -nop4 -NoCrashDialog -DisablePlugins=ModelContextProtocol -corelimit=4 "-abslog=$log" > "$log.stdout"
    if ($LASTEXITCODE -or !(Select-String -Path $log -SimpleMatch 'DREY_AUDIO_OK' -Quiet)) {
        throw "Audio $Mode failed. See $log"
    }
    Select-String -Path $log -SimpleMatch 'DREY_AUDIO_OK'
} finally {
    $env:DREY_AUDIO_CHECK = $oldCheck
    $env:DREY_AUDIO_REFRESH = $oldRefresh
}
