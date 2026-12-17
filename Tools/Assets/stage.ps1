param([ValidateSet('import_ue','verify','fab','selection','crew')][string]$Script = 'import_ue', [ValidatePattern('^[A-Za-z0-9_]+$')][string]$Project = 'Clean')
$ErrorActionPreference = 'Stop'
$stage = (New-Item -ItemType Directory -Force -Path "$PSScriptRoot/../../Saved/PackImport").FullName
$exe = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$log = "$stage/$Script.log"
$folder = if ($Project -eq 'DreyFabStage') {
    Join-Path "$HOME/Documents/Unreal Projects" $Project
} else {
    Join-Path $stage $Project
}
if (!(Test-Path "$folder/$Project.uproject")) {
    New-Item -ItemType Directory -Force "$folder/Content","$folder/Config" | Out-Null
    '{"FileVersion":3,"EngineAssociation":"5.9","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' | Set-Content "$folder/$Project.uproject"
    '[ConsoleVariables]','Interchange.FeatureFlags.Import.FBX=False','Interchange.FeatureFlags.Import.Texture=False' | Set-Content "$folder/Config/DefaultEngine.ini"
}
$render = if ($Script -in 'selection','crew' -or $Project -eq 'Crew') {'-nullrhi'} else {'-AllowCommandletRendering'}
& $exe "$folder/$Project.uproject" -run=pythonscript "-script=$PSScriptRoot/$Script.py" -unattended -nosplash $render -nosound -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -MaxWorkers=4 -corelimit=4 "-abslog=$log" > "$stage/$Script.stdout"
if ($LASTEXITCODE) {
    Select-String -Path $log -Pattern 'LogPython: Error|Fatal error|LogInit: Display: Error' | Select-Object -First 20
    throw "UE failed, see $log"
}


