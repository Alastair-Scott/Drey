# Industrial remnants

13 December 2026. Phase 8 starts from the saved Spillway drawbridge. The [map](../../Content/Blackpine/Maps/L_Blackpine.umap) keeps the mud tracks, pods, existing objectives, moving leaves and both turn pools. The [fork](../../Archive/Local/Blackpine/Phase8/Fork.png) uses blue light on the two sets of ruts. Broken fencing begins about 50 m from the pods. The first live fixtures are beyond the reveals. There are dark sections on both trails, then more frequent remnants by the mill, Station 09 and the pad.

## Placement

Seven freestanding boards, their posts, text, fork and cache accent lights, 76 low guide posts and all their luminous caps are absent. The pod strips, mill windows, relay indicators, bridge beacons, building lettering, EXIT / PAD and pad ring remain. The [mesh pass](../../Tools/Blackpine/bridge_geometry.py) rebuilds the solid parts and the shared signal mesh. It also replaces the hidden fork collision and removes the later furniture overlay. The former ridge post at (162.19, -134.55, 20) shared a supply crate. The crate stays. The cross-probe at 1.28 m above the original ground clears its lid and passes through the former post.

The [placement generator](../../Tools/Blackpine/runs.py) samples the visual terrain triangles. Its 46 groups include 52 torn spans, 30 sagging spans, 36 caged fixtures and 1,312 grass, fern and shrub instances. Twelve fixtures lie on the ground, seven of them live. Fourteen fixtures are dead in total. The [mesh and licence record](../Assets/Remnants.md) covers the fence kit and bulkhead variants. The slack feeds and severed loops share one mesh with the local wet steel material. The new dressing has collision disabled. The world still uses the original walkable surfaces and regenerated navigation.

Five movable point lights carry the actor tag **Blackpine.FaultyLamp**. Each has one **Blackpine.FaultyEmitter** static mesh 22.8 cm away. Material 0 is the existing cage. Material 1 is M_CagedGlass with scalar Power defaulting to 1. The [shared runtime](../../Source/Drey/DreyRecoveryVisuals.cpp) controls the paired dip. The editor captures show steady light. Check the runtime log at Verbose for five successful pairs, then watch from a second player and confirm the glass and pool dim together.

## Verification and handoff

The [fresh UE 5.9 reload](../../Archive/Local/Blackpine/Phase8/verified.json) passed 48 complete navigation paths, 60 reveal sightlines, 21 heavy clearance checks, the 83 old post locations and all five point-to-glass pairings. All 2,828 [route samples](../../Archive/Local/Blackpine/routes.json) passed. The rebuilt navmesh measures 50.82 m between the relays and 50.10 m back. Both interaction checks remain 109.5 cm. The deck is still 45 m between the fixed test points. The [station view](../../Archive/Local/Blackpine/Phase8/Station.png) faces the open doorway from the last bend. The [pad approach](../../Archive/Local/Blackpine/Phase8/Pad.png) keeps the dock and ring markings visible.

The original editor pass enabled Nanite usage on the vendor fixture material in memory. A game run then reported the default material on the metal cages. Phase 8 now sets `disallow_nanite` on just the 22 live and 14 dead fixtures so they use their conventional meshes with the authored material. The [fresh reload after trimming](../../Archive/Local/Blackpine/Phase8/Verify-20261213-171921-750.log) checked 36 fallback components and logged no cage material warning. Both close views retain wire detail. The [subsequent rendered solo game](../../Archive/Local/Integration/Remnants/Final/solo.log) loaded both fixture variants with no missing usage warning. No vendor package was edited. The project also reports its standard Nanite warning about virtual shadow maps being disabled. New practical lights are movable and cast no shadows. Check cage and glass rendering in the next packaged build. No packaged game, multiplayer or frame-time measurements were run by mission.

The Pawn capsule sweep at (165, ?136, 20) m hit the supply crate lip at Y = ?135.67 m, consistent with the 9 cm correction. The two Creek tests at (168.98, 42.76, ?5.62) and (219.15, 29.88, ?3.14) returned no initial blocking hits at the tested heights. The original Outcrops generator places a 1.21 m radius rock at (218.94, 29.53, ?3.27), overlapping the second site. The cause of the 29 cm correction at the first Creek site is unconfirmed. All Phase 8 props passed the collision-disabled check.

## Gameplay capture suggestions

Run these on the host in a Blackpine session. These are estimated capsule centres in centimetres, using the camera boom and local grade. Allow the pawn to settle. The [placement file](../../Archive/Local/Blackpine/Phase8/runs.json) has exact editor eyes and targets in metres. Numbers in group names identify the nominal distance along that part of the route.

| View | Host command |
| --- | --- |
| [Ridge, fallen and intermittent](../../Archive/Local/Blackpine/Phase8/Ridge151.png) | `Drey.PlaceCrew 0 9213 -9511 1591 2 -66` |
| [Ridge, live cage](../../Archive/Local/Blackpine/Phase8/Ridge213.png) | `Drey.PlaceCrew 0 14407 -12873 2084 -3 -26` |
| [Mill approach](../../Archive/Local/Blackpine/Phase8/Ridge321.png) | `Drey.PlaceCrew 0 22951 -8772 1293 -17 30` |
| Ridge, second intermittent | `Drey.PlaceCrew 0 24641 -6764 723 -4 43` |
| [Creek, fallen](../../Archive/Local/Blackpine/Phase8/Creek134.png) | `Drey.PlaceCrew 0 12177 4941 -477 -4 -8` |
| [Creek, intermittent](../../Archive/Local/Blackpine/Phase8/Creek189.png) | `Drey.PlaceCrew 0 17083 4506 -417 -4 -28` |
| [Climb, intermittent](../../Archive/Local/Blackpine/Phase8/Climb144.png) | `Drey.PlaceCrew 0 44572 -11172 2613 4 -27` |
| [Freight, fallen and intermittent](../../Archive/Local/Blackpine/Phase8/Freight55.png) | `Drey.PlaceCrew 0 57461 -11487 3289 -16 40` |
| [Freight descent](../../Archive/Local/Blackpine/Phase8/Freight101.png) | `Drey.PlaceCrew 0 58417 -6364 2383 -13 99` |

## Updating a Phase 8 map

With the existing Phase 8 placement files, run `& .\Tools\Blackpine\Phase1.ps1 Trim -Phase 8` followed by `& .\Tools\Blackpine\Phase1.ps1 Verify -Phase 8`. Trim backs up the map and changes only the 36 lamp components. Verify checks both material slots on live lamps and captures [a working cage](../../Archive/Local/Blackpine/Phase8/CageLive.png) and [an unlit cage](../../Archive/Local/Blackpine/Phase8/CageDead.png). Check the next rendered game log for any `MI_Ind_Ware_Light_Bulkhead_Metal_Caged_01 missing usage flag Nanite` warning.

## Reproduction

Use the Phase 7 map, its generated inputs and the installed art kit. Coordinate the editor slot. Geometry and placement run offline in Blender 5.2. Apply backs up the level and the Remnants package folder. It also saves Nanite usage on the local signal and wet steel materials. Keep copies of those two materials if reapplying to a different revision. Verify runs in a fresh editor without saving.

~~~powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\bridge_geometry.py" -- --remnants
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\runs.py"
& .\Tools\Blackpine\Phase1.ps1 Apply -Phase 8
& .\Tools\Blackpine\Phase1.ps1 Verify -Phase 8
~~~
