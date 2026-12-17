# Windows playtests

Install Unreal Engine 5.9, the Visual Studio C++ toolchain, Git LFS and Python 3.10 or later. Use a Windows PC with a working DX12 driver. From the project root, close Unreal Editor and any running copies of Drey.

## Prepare

1. Update the playtest number in [Playtest.txt](../../Tools/Steam/Playtest.txt) and the matching Steam session identifier in [DreySteam.cpp](../../Source/Drey/DreySteam.cpp). This prevents mixed builds from joining the same lobby.
2. Write the player-facing changes in [ReleaseNotes.md](../../Tools/Steam/ReleaseNotes.md). Check source licences and [audio credits](../Audio/Credits.txt).
3. Run the [mission tests](../../Tests/README.md) after gameplay changes.

## Package

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Steam/Package.ps1
~~~

The [packager](../../Tools/Steam/Package.ps1) builds the editor and game, cooks both maps, and creates a candidate under `Saved/Packaging`. The [verification script](../../Tests/Packaging/verify.py) extracts the ZIP into a temporary directory. It checks CRCs, runtime files, the current intro, credits, Steam build number and both maps. A synthetic GPU score selects High in Orbital. Blackpine must keep those settings without another benchmark.

Only a passing candidate replaces `Builds/Latest`. It contains **Drey-Windows.zip**, **SHA256.txt** and **ReleaseNotes.md**. The extracted test game and successful staging tree are temporary. Keep personal files elsewhere. The previous verified output remains available if a build or test fails. After a failed check, inspect the map logs in `Saved/Packaging`. Use `-ZipOnly` only to retry an existing failed stage with unchanged binaries and cooked content.

## Audit

Run the [registry check](../../Tools/Assets/dependencies.py) after changing content. In PowerShell with the default engine location, run

~~~powershell
& 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' "$PWD/Drey.uproject" -run=pythonscript "-script=$PWD/Tools/Assets/dependencies.py" -nullrhi -nosound -unattended -NoSteam -nop4
~~~

The report in `Saved/Packaging/Dependencies.json` lists hard and soft project dependencies and compares them with the last successful cook manifest when available. Check dynamic loads, tools, previous manifests and editor dependencies before removing a package. Move Unreal assets through the editor and check redirectors.

## Distribute

Publish the verified ZIP on a versioned GitHub prerelease at the tested commit. Include the digest and player notes. Keep past releases on GitHub. Players should extract to a fresh folder and follow the [Steam guide](../Orbital/Steam.md). Share only the runtime ZIP with testers.
