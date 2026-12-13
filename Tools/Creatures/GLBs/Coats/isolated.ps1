param([ValidateSet('Write','Check')][string]$Mode='Check')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../..").Path
$dir="$root/Saved/Brood/BroodCoats01"
$project=(Resolve-Path -LiteralPath "$dir/BroodCoats01.uproject").Path
if (Get-Process -Name 'UnrealEditor*' -ErrorAction SilentlyContinue) { throw 'Coordinate an isolated editor window first.' }
$log="$dir/$Mode-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
$env:BROOD_COATS=$Mode
$settings = @'
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6

[/Script/Engine.RendererSettings]
r.SkinCache.CompileShaders=True
r.SkinCache.DefaultBehavior=1
'@
New-Item -ItemType Directory -Path "$dir/Config" -Force | Out-Null
Set-Content -LiteralPath "$dir/Config/DefaultEngine.ini" -Value $settings -Encoding ASCII
$exe='C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& $exe $project -run=pythonscript "-script=$PSScriptRoot/materials.py" -unattended -nosplash -nosound -AllowCommandletRendering -RenderOffscreen -nop4 -NoLiveCoding -DisablePlugins=ModelContextProtocol -NoCrashDialog -NoSteam -corelimit=6 "-abslog=$log.log" > "$log.stdout"
Select-String -LiteralPath "$log.log" -Pattern 'LogPython: COATS|Success -|LogPython: Error|Failed to compile Material /Game/Brood' | ForEach-Object Line
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$log.log" -SimpleMatch "COATS DONE $Mode" -Quiet)) {
    throw "See $log.log"
}
