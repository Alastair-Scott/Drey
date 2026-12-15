param(
    [string]$Engine = 'C:\Program Files\Epic Games\UE_5.9\Engine',
    [switch]$ZipOnly
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$project = "$root\Drey.uproject"
$stage = "$root\Saved\StagedBuilds\Windows"
if (!$ZipOnly) {
    foreach ($target in 'DreyEditor','Drey') {
        & "$Engine\Build\BatchFiles\Build.bat" $target Win64 Development "-Project=$project" -WaitMutex
        if ($LASTEXITCODE) { throw "$target build failed" }
    }
    & "$Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development `
        -skipbuildeditor -nocompileeditor -cook '-map=/Game/Orbital/Maps/L_Orbital+/Game/Blackpine/Maps/L_Blackpine' `
        '-AdditionalCookerOptions=-NoSteam' -stage -pak -iostore -compressed -prereqs -nodebuginfo -package -unattended -utf8output
    if ($LASTEXITCODE) { throw 'Packaging failed' }
}

$manifest = Get-Content "$stage\Manifest_UFSFiles_Win64.txt"
if ($manifest -match 'Drey/Config/User.*\.ini') { throw 'Per-machine settings in staged game' }
foreach ($asset in 'L_Orbital.umap','L_Blackpine.umap','NS_Blood.uasset','OrbitalA_Loop.uasset','QueenDeath.uasset','Breathing_Loop.uasset') {
    if (!($manifest -like "*/$asset*")) { throw "Missing cooked asset $asset" }
}

# Only pack staged runtime files and the cooked containers. Exclude test logs, symbols and user data.
$files = @(Get-Content "$stage\Manifest_NonUFSFiles_Win64.txt" | ForEach-Object { ($_ -split "\t")[0] })
$files += Get-ChildItem -LiteralPath "$stage\Drey\Content\Paks" -File |
    Where-Object { $_.Extension -in '.pak','.ucas','.utoc' } | ForEach-Object { "Drey/Content/Paks/$($_.Name)" }
if (!($files -like '*/steam_api64.dll') -or !($files -like '*/Drey-Windows.ucas') -or
    $files -match '(\.\./|\.pdb$|steam_appid\.txt|/Saved/|/User.*\.ini)') { throw 'Unexpected staging manifest' }
Copy-Item -LiteralPath "$PSScriptRoot\Playtest.txt" -Destination "$stage\Playtest.txt"
Set-Content -LiteralPath "$stage\Drey Offline.cmd" -Encoding Ascii -Value '@echo off','start "" "%~dp0Drey.exe" -NoSteam'
Copy-Item -LiteralPath "$root\Docs\Audio\Credits.txt" -Destination "$stage\Audio-Credits.txt"
$files += 'Playtest.txt','Drey Offline.cmd','Audio-Credits.txt'

Add-Type -AssemblyName System.IO.Compression.FileSystem
$dir = New-Item -ItemType Directory -Force -Path "$root\Saved\Playtests"
$output = Join-Path $dir.FullName ("Drey-Windows-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.zip')
$zip = [IO.Compression.ZipFile]::Open($output, 'Create')
try {
    foreach ($file in $files) {
        $compression = if ($file -like '*.ucas') { 'NoCompression' } else { 'Fastest' }
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, "$stage\$file", "Drey/$file", $compression) | Out-Null
    }
} finally {
    $zip.Dispose()
}
Get-FileHash -Algorithm SHA256 -LiteralPath $output | Format-List
