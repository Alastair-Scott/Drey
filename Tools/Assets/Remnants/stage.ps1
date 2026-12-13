param([ValidateSet('Import','Check')][string]$Mode='Check')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$stage="$root/Saved/PackImport/Remnants"
$dir="$stage/RemnantFinal"
$project="$dir/RemnantFinal.uproject"
if (Get-Process -Name 'UnrealEditor*' -ErrorAction SilentlyContinue) { throw 'Wait for the coordinated editor slot' }
if (!(Test-Path -LiteralPath $project)) {
    New-Item -ItemType Directory -Path "$dir/Content","$dir/Config" -Force | Out-Null
    '{"FileVersion":3,"EngineAssociation":"5.9","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' | Set-Content -Encoding ASCII $project
    @"
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6

[/Script/Engine.RendererSettings]
r.SkinCache.CompileShaders=True
r.SkinCache.DefaultBehavior=1

[ConsoleVariables]
Interchange.FeatureFlags.Import.FBX=False
Interchange.FeatureFlags.Import.Texture=False
"@ | Set-Content -Encoding ASCII "$dir/Config/DefaultEngine.ini"
}
$log="$stage/$Mode-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
$env:REMNANT_STAGE=$Mode
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& $exe $project "-ExecutePythonScript=$PSScriptRoot/remnants.py" -unattended -nosplash -nosound -AllowCommandletRendering -RenderOffscreen -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -corelimit=8 "-abslog=$log.log" > "$log.stdout"
Select-String -LiteralPath "$log.log" -Pattern 'LogPython: REMNANT|Success -|LogPython: Error|Failed to compile Material /Game/' | Select-Object -First 32 | ForEach-Object Line
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$log.log" -SimpleMatch "REMNANT DONE $Mode" -Quiet)) {
    throw "See $log.log"
}
