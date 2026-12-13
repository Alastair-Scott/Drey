param([ValidateSet('Import','Check','View','Shade')][string]$Mode='Check')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$stage="$root/Saved/PackImport/Spillway"
$dir="$stage/FallsStudy"
$project="$dir/FallsStudy.uproject"
if (Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%'" | Where-Object { $_.CommandLine -match 'FallsStudy.uproject' }) { throw 'Wait for the coordinated editor slot' }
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
if ($Mode -eq 'View') {
    $wilds="$dir/Content/Blackpine/Wilds"
    New-Item -ItemType Directory -Path $wilds -Force | Out-Null
    foreach ($key in 'M_BlackpineCurrent','T_Water_N') {
        Copy-Item -LiteralPath "$root/Content/Blackpine/Wilds/$key.uasset" -Destination $wilds
    }
}
$log="$stage/$Mode-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
$env:SPILL_STAGE=$Mode
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& $exe $project "-ExecutePythonScript=$PSScriptRoot/stage.py" -unattended -nosplash -nosound -AllowCommandletRendering -RenderOffscreen -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -ModelContextProtocolPort=18613 -NoCrashDialog -NoSteam -corelimit=8 "-abslog=$log.log" > "$log.stdout"
Select-String -LiteralPath "$log.log" -Pattern 'LogPython: SPILL|Success -|LogPython: Error|Failed to compile Material /Game/' | Select-Object -First 32 | ForEach-Object Line
if ($LASTEXITCODE -or (Select-String -LiteralPath "$log.log" -Pattern 'Failed to compile Material /Game/Blackpine/Falls|LogShaderCompilers: Error' -Quiet) -or !(Select-String -LiteralPath "$log.log" -SimpleMatch "SPILL DONE $Mode" -Quiet)) {
    throw "See $log.log"
}
