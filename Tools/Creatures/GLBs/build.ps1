[CmdletBinding()]
param(
    [ValidateSet('nibbler_base','nibbler_mutated','springheel','bulwark','gallnut','matriarch')]
    [string[]]$Creature = @('nibbler_base','nibbler_mutated','springheel','bulwark','gallnut','matriarch'),
    [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe',
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$oldPath = $env:PYTHONPATH
$oldCache = $env:PYTHONDONTWRITEBYTECODE
Push-Location (Join-Path $PSScriptRoot '../../..')
try {
    $env:PYTHONPATH = Join-Path (Get-Location) 'Saved/Brood/lib'
    $env:PYTHONDONTWRITEBYTECODE = '1'
    foreach ($name in $Creature) {
        $stage = "Saved/Brood/$name"
        New-Item -ItemType Directory -Force -Path $stage | Out-Null
        if (-not $CheckOnly) {
            node "$PSScriptRoot/proxy.mjs" $name
            if ($LASTEXITCODE) { throw "Proxy failed for $name" }
            python "$PSScriptRoot/bind.py" $name
            if ($LASTEXITCODE) { throw "Weighting failed for $name" }
            & $Blender -b -t 6 --factory-startup --python-exit-code 1 -P "$PSScriptRoot/build.py" -- $name |
                Tee-Object -FilePath "$stage/build.log"
            if ($LASTEXITCODE) { throw "Blender build failed for $name" }
            node "$PSScriptRoot/package.mjs" $name
            if ($LASTEXITCODE) { throw "GLB validation failed for $name" }
        }
        & $Blender -b -t 6 --factory-startup --python-exit-code 1 -P "$PSScriptRoot/check.py" -- $name |
            Tee-Object -FilePath "$stage/check.log"
        if ($LASTEXITCODE) { throw "Round trip failed for $name" }
    }
} finally {
    $env:PYTHONPATH = $oldPath
    $env:PYTHONDONTWRITEBYTECODE = $oldCache
    Pop-Location
}
