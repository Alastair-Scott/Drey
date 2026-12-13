param([Parameter(Mandatory)][ValidateSet('Import','Weights','Check')][string]$Mode)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../..").Path
$work="$root/Saved/Brood/Queen"
$name=if ($Mode -eq 'Import') {'QueenBake'} else {'QueenCheck'}
$dir="$work/$name"
$project="$dir/$name.uproject"
if (Get-Process -Name 'UnrealEditor*' -ErrorAction SilentlyContinue) { throw 'Wait for the editor slot.' }
if (!(Test-Path -LiteralPath $project)) {
    if ($Mode -eq 'Check') { throw 'Run Weights first' }
    New-Item -ItemType Directory "$dir/Config" | Out-Null
    '{"FileVersion":3,"EngineAssociation":"5.9","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' | Set-Content -LiteralPath $project -Encoding Ascii
    if ($Mode -eq 'Weights') {
        $folder='Content/Brood/Matriarch'
        $dest="$dir/$folder"
        New-Item -ItemType Directory "$dir/Content/Brood" | Out-Null
        Copy-Item -LiteralPath "$root/$folder" -Destination $dest -Recurse
    }
}
if ($Mode -ne 'Import') {
    $sub='Content/Brood/Matriarch/SK_Matriarch/SkeletalMeshes'
    foreach ($clip in 'Sentinel','Biped','Swipe','Brood','Charge') {
        Copy-Item -LiteralPath "$work/QueenBake/$sub/SK_Matriarch$clip.uasset" -Destination "$dir/$sub"
    }
}
$log="$work/$Mode-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
$env:DREY_QUEEN_MODE=$Mode
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& $exe $project -run=pythonscript "-script=$PSScriptRoot/import_queen.py" -unattended -nosplash -nosound -nullrhi -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -corelimit=6 "-abslog=$log.log" > "$log.stdout"
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$log.log" -SimpleMatch "QUEEN DONE $Mode" -Quiet)) {
    Get-Content "$log.log" | Select-String 'LogPython: Error|LogPython: QUEEN|Fatal error|Error: ' | Select-Object -First 30 | ForEach-Object Line
    throw "See $log.log"
}
Select-String -LiteralPath "$log.log" -Pattern 'LogPython: QUEEN|Success -' | ForEach-Object Line
