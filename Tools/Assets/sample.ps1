param([Parameter(Mandatory)][ValidateSet('DerelictCorridorMegascans','FactoryEnvironmentCollect')][string]$Project)
$ErrorActionPreference='Stop'
$source = "$HOME/Documents/Unreal Projects/$Project/Content"
$dest = "$PSScriptRoot/../../Saved/PackImport/$Project/Content"
if (!(Test-Path $source)) {throw "Sample not downloaded at $source"}
New-Item -ItemType Directory -Force $dest | Out-Null
# Keep the sample projects' plugins, maps and settings out of the isolated validation project.
robocopy $source $dest '*.uasset' /S /XD '__ExternalActors__' '__ExternalObjects__' /R:1 /W:1 /NP /NFL /NDL
if ($LASTEXITCODE -ge 8) {throw 'Failed to copy the sample assets'}
& "$PSScriptRoot/stage.ps1" -Project $Project -Script fab
