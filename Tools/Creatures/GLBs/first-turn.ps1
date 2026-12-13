param(
    [string]$Blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
    [string]$FFmpeg,
    [switch]$EncodeOnly
)
$ErrorActionPreference='Stop'
Set-Location (Resolve-Path "$PSScriptRoot/../../..")
$dest='Assets/Creatures/Rigged/FirstTurn'
$stage='Saved/Brood/FirstTurn'
if (!$EncodeOnly) {
    foreach ($scriptName in 'animate','study','check_motion','phase1_preview') {
        if ($scriptName -eq 'check_motion') {
            node "$PSScriptRoot/validate-motion.mjs"
            if ($LASTEXITCODE) { throw 'glTF validation failed' }
        }
        & $Blender -b -t 8 --factory-startup --python-exit-code 1 -P "$PSScriptRoot/$scriptName.py" --
        if ($LASTEXITCODE) { throw "$scriptName failed" }
    }
}
if (!$FFmpeg) {
    $FFmpeg=(Get-ChildItem 'Saved/Audio/lib/imageio_ffmpeg/binaries/ffmpeg-*.exe' | Select-Object -First 1).FullName
}
if (!$FFmpeg) { throw 'Supply -FFmpeg or use the audio owner setup.' }
foreach ($index in 0..205) {
    $frame='{0:d3}.png' -f $index
    if (!(Test-Path -LiteralPath "$stage/phase1/$frame")) { throw "Missing $frame" }
}
& $FFmpeg -hide_banner -loglevel error -y -framerate 25 -i "$stage/phase1/%03d.png" -ss 13.2 -t 8.24 -i 'Saved/Audio/Blackpine_Ridge.wav' -af 'afade=t=in:d=0.08,afade=t=out:st=8.12:d=0.12' -c:v libx264 -threads 4 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$dest/FirstTurn_Phase1.mp4"
if ($LASTEXITCODE) { throw 'Encoding failed' }
Copy-Item -LiteralPath "$stage/phase1/203.png" -Destination "$dest/Chase.png"
