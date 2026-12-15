# Blackpine recovery facilities

15 December 2026. Inspect this pass **in Play**. The map editor continues to show the original combined meshes. [BlackpineFacilities.cpp](../../Source/Drey/Blackpine/BlackpineFacilities.cpp) switches the render surfaces on each client and the listen host. The existing level owns collision, navigation, mission markers, sign lettering, moving bridge leaves and weather. The dedicated server skips the art pass.

| Area | What changed |
| --- | --- |
| Pod Hollow and Ridge | Four shared capsules on colour-coded touchdown plates, three latched field cases on skids. The crash seat is visible in Orbital. The landed capsule is closed. |
| Spillway Mill | New relay cabinets, two saw lines under the gantry, generators on pallets, four bridge winches and a logging tractor at the far bank. Service walks, ventilated panels, turbine bolts, tower braces and new lights on the headworks. |
| Station 09 | Reinforced facade, door tracks, canopy, service floor, rooftop railings and coolant feeds. Two decontamination booths by the entrance, eight tanks in two banks, insulated cabinets and a docking cradle. |
| Freight Pad | Inlaid sockets, illuminated approach ring, floodlight housings, braced red mast and a shuttle with a hinged rear gangway. |

[Recovery visuals](../../Source/Drey/DreyRecoveryVisuals.cpp) follow the replicated carrier, dock, extraction timer and outcome. The core turns into the mast socket once docked. The shuttle parks west of the original marker, unfolds the ramp during the last 1.12 seconds and retracts it on departure. Use E at the toe. The ramp, interior opening and dressing are cosmetic. The shuttle has no walkable interior. Some meshes have a different silhouette from the existing collision, particularly around the former log stacks, freezer banks and pod hatches.

## Verification

The [Blender check](../../Tools/Blackpine/check_frontier.py) reimported all eight FBXs, validated their geometry, colour and UV layers and checked the empty station route, entrance, service exit, bridge, pad, relay lettering and objective sightlines. The [UE import](../../Tools/Blackpine/import_frontier.py) saved eight meshes and the UV-based moving airlock material in [Content/Frontier/Blackpine](../../Content/Frontier/Blackpine). These checks cover the render layers separately from placed props, character movement, network play and packaging.

Inspect a host and connected client with all Frontier packages available. Look for `Blackpine Frontier facilities 4/4` and no `missing usable prop` warning. In development builds, use these host positions for inspection.

| Check | Host command |
| --- | --- |
| Pod spacing, coloured skids | `Drey.PlaceCrew 0 120 0 105 6 180` |
| Relay A, lever and overhead letter | `Drey.PlaceCrew 0 24660 -5100 710 2 0` |
| Gantry, both saws and tower | `Drey.PlaceCrew 0 26000 -4480 710 8 -90` |
| Turbine and catwalks | `Drey.PlaceCrew 0 28400 -4250 710 15 -53` |
| Station entrance | `Drey.PlaceCrew 0 50800 -16200 3710 5 0` |
| Archive cradle | `Drey.PlaceCrew 0 53700 -16400 3717 2 0` |
| Beacon and boarding | `Drey.PlaceCrew 0 62950 6500 819 0 0` |

Use the [normal mission sequence](../Integration/Phase2.md) to test timing and state changes. Confirm E at both cabinets, the 60-second crossing, the visible core on pickup and recovery, the docked cylinder and the ramp landing at the H. Boarding must still require the 90-second defence.

## Rebuilding the shells

Run from the project root with Blender 5.2 and UE 5.9. The source scripts reuse the original generator, abutments and the installed [industrial texture kit](../Assets/Packs.md). They require no additional generation credits. The import replaces only the generated Blackpine packages under `/Game/Frontier/Blackpine`. Include the entire `/Game/Frontier` directory in packaged builds.

~~~powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\frontier.py"
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\check_frontier.py"
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $editor "$PWD\Drey.uproject" -run=pythonscript "-script=$PWD\Tools\Blackpine\import_frontier.py" -unattended -NoSteam -NoSound -NoP4
~~~

Check the output for `BLACKPINE_SHELLS_OK` and `BLACKPINE_FRONTIER_OK`. Run the shared prop import separately for the TRELLIS meshes.
