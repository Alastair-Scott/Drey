param([ValidateSet('Import','Materials','Check')][string]$Mode='Check',[string]$Stage='Nibbler')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$dir="$root/Saved/Brood/$Stage"
New-Item -ItemType Directory -Force "$dir/Content","$dir/Config" | Out-Null
if (!(Test-Path "$dir/$Stage.uproject")) {
    '{"FileVersion":3,"EngineAssociation":"5.9","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' | Set-Content "$dir/$Stage.uproject"
    '[ConsoleVariables]','Interchange.FeatureFlags.Import.Texture=False' | Set-Content "$dir/Config/DefaultEngine.ini"
}
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$env:DREY_BROOD_JOB=$Mode
$rhi=if ($Mode -eq 'Import') { '-nullrhi' } else { '-AllowCommandletRendering' }
& $exe "$dir/$Stage.uproject" -run=pythonscript "-script=$PSScriptRoot/brood.py" -unattended -nosplash -nosound $rhi -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -corelimit=6 "-abslog=$dir/$Mode.log" > "$dir/$Mode.stdout"
if ($LASTEXITCODE) { throw "See $dir/$Mode.log" }
Select-String -Path "$dir/$Mode.log" -Pattern 'LogPython: BROOD|Success -' | ForEach-Object Line
