# Frontier art pass

Orbital and Blackpine load the [cooked art inputs](../../Content/Frontier/) at runtime. A normal checkout with Git LFS needs no generation, Blender or paid account. Keep the entire directory in the packaging settings. Check the result in Play, since the lobby sets and the mission's extra surface layers are built by code.

## Sources and cost

The [reference PNGs and prompts](../../Assets/Frontier/References/) came from the built-in OpenAI image generator using the game's existing crew design. Each [original GLB](../../Assets/Frontier/Originals/) is a single image-to-3D result from [fal TRELLIS 2](https://fal.ai/models/fal-ai/trellis-2) at resolution 1536. The [manifest](../../Assets/Frontier/generations.json) records the endpoint, input names and request IDs. Ash is the selected earlier result. The other 24 were generated once each with no retries on 15 December 2026. At the earlier observed $0.35 per run this batch would cost $8.40. The figure is an estimate pending billing confirmation. No paid audio, animation or mesh processing was used.

Keep these assets in this private project. The output is subject to the account's [fal terms](https://fal.ai/terms) and applicable [TRELLIS.2 licence](https://github.com/microsoft/TRELLIS.2/blob/main/LICENSE). No additional output licence or attribution grant was obtained. Check the applicable terms again before publishing. Keep GLBs, prompts and references outside the Windows package.

| Area | Assets |
| --- | --- |
| Crew | Ash, Finch, Rook, Pip |
| [Orbital](../Orbital/README.md) and descent | DropPod, Seat, Table, Console, Cradle, Locker, LifeSupport, Trolley |
| [Mission](../Blackpine/Frontier.md) | Shuttle, Relay, Cache, Core, CoreCradle, Mast, Logger, Sawmill, Winch, Generator, Decon, Tank, Freezer |

## Meshes and materials

The reducer removes disconnected specks, preserves original vertex samples and includes normal and UV error in simplification. The import reads the original 2048 px base colour and metallic/roughness maps directly, converts WebP to PNG, reads colour in sRGB and samples the green and blue mask channels in linear space. These GLBs contain no normal maps. Projecting the surface to new UV islands had lost the cloth, paint and markings in an earlier trial. The four suits, capsule, seat and table keep their maps resident for the lobby camera cuts.

Each suit has its own fit on the existing Manny skeleton. The glove follows the hand as a unit. The heaviest torso plates, straps and trouser folds can still flex at joints. The Blender jog check measures the largest fraction of mesh edges longer than 2 mm which stretched by over 25% at any one of 14 sample times. This is a deformation check, not a guarantee of clearance in all poses.

| Suit | Fitted triangles | Height, cm | Worst sample |
| --- | ---: | ---: | ---: |
| Ash | 62,910 | 183.0 | 7.21% |
| Finch | 111,346 | 182.8 | 4.91% |
| Rook | 74,842 | 183.1 | 7.00% |
| Pip | 117,930 | 182.6 | 6.33% |

The fitting room and mission use the same [existing Fab props](../Integration/CombatArt.md). [finish_props.py](../../Tools/Frontier/finish_props.py) makes 14 matte material variants under /Game/Frontier/Kit, using the pack's original maps, normal detail and UVs. Glass and displays keep their source materials. Changing the role preserves the suit and swaps the handheld prop. Only the Medic has an extra attachment. A folded canvas first-aid pouch sits on the outer right thigh, with worn bindings and a faded patch. The cloth pattern follows the pouch UVs. Its four fit offsets account for the different leg widths.

The original drop pod is the exterior in flight and at Pod Hollow. Blender also cuts a separate hatch and shell with a shared pivot for [boarding](Boarding.md). The panels use the Orbital hull material. Some fine details on the generated surfaces remain irregular. The legacy FBX importer reported near-zero tangents on some small static triangles and rebuilt the bind poses on the crew. The importer checks bounds, section count, skeleton identity and triangle counts before saving.

## Play checks

UE 5.9 built DreyEditor and Drey for Win64 Development and packaged both maps. A packaged listen host and three local clients ran with Steam disabled. Each pilot previewed Medic. We checked the right-thigh fit on all four suits, then switched to four different roles. All four instances loaded the complete crew with the correct roles and reported all four facility groups after boarding and travel. Steam invites, separate PCs and network latency were outside this check.

Packaged runs using the CSV profiler logged engine shutdown, then returned 777003, as seen in the [previous test](../Orbital/Steam.md). Separate timed launches of both packaged maps without CSV returned 0. The cause of the profiler exit remains unresolved.

In a solo editor game, Ash took Medic from the chart through boarding, both relays, the bridge defence, archive pickup, docking and extraction. This run used invulnerability, position commands and accelerated defence timers. It checks the mission sequence and art. Normal pacing and combat balance still need a playthrough.

To inspect the fit, press L in Orbital, select 4 and watch one ten-second idle cycle. Check the patch above the right knee, then switch to another role and confirm that the pouch disappears. Switch back to Medic and launch. At Pod Hollow the pack should follow the trousers and leave the suit back visible.

## Rebuild

Run from the repository root with Python 3.12, NumPy, SciPy, Pillow and libigl for the shared GLB helper. Blender 5.2 supplies meshoptimizer.dll. Intermediate files and checks are under Saved/Frontier. Unreal uses the project's legacy FBX importer. Run one editor job at a time with the editor closed.

~~~powershell
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
function Invoke-FrontierEditorScript([string]$script) {
    & $editor "$PWD\Drey.uproject" -run=pythonscript "-script=$PWD\Tools\Frontier\$script" -unattended -nop4 -AllowCommandletRendering -RenderOffscreen -NoSteam -NoSound
    if ($LASTEXITCODE) { throw $script }
}
$names = (Get-Content -Raw Assets/Frontier/generations.json | ConvertFrom-Json).requests.PSObject.Properties.Name
python Tools/Frontier/prepare.py @names
Invoke-FrontierEditorScript export_jog.py
& $blender -b --factory-startup --python-exit-code 1 -P Tools/Frontier/export_static.py -- @names
foreach ($pilot in 'Ash','Finch','Rook','Pip') {
    & $blender -b --factory-startup --python-exit-code 1 -P Tools/Frontier/bind.py -- $pilot
}
Invoke-FrontierEditorScript import_assets.py
Invoke-FrontierEditorScript finish_props.py
& $blender -b --factory-startup --python-exit-code 1 -P Tools/Frontier/pouch.py
Invoke-FrontierEditorScript import_pouch.py
~~~

The full import expects the [Orbital materials](../Orbital/README.md) to exist and reports IMPORT_OK 27. Set DREY_FRONTIER to space-separated names for a subset. Include PodShell and PodHatch when changing DropPod. Rebuild the [boarding animation](Boarding.md), [facilities](../Blackpine/Frontier.md) and [Brood](BroodMotion.md) separately when their sources change.
