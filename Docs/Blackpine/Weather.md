# Blackpine forest, mist and spillway

## Level changes

The [weather pass](../../Tools/Blackpine/weather.py) replaces 458 visible blockout firs. The original meshes stay hidden at their existing transforms as collision proxies. Their replacements use five hierarchical instance groups of Project Nature summer spruce, three full crowns and two taller, narrower silhouettes. Each mesh has five LODs. The new groups stop wind deformation at 46 m and cull at 156 m. Blackpine material instances reduce bark, moss, branch and needle roughness by 26%. The original wind, needle cutouts and distant impostors remain. See the [asset inventory](../Assets/Packs.md).

The new mist contributes to the existing lit volumetric fog. The material uses world position and time to advect uneven bands through 34 bounded regions, with a local falloff to zero at the edges. Lower patches drift over the wet banks. Higher patches cross the existing shafts. The lighting, torch code, exposure and original height fog stay unchanged. Keep volumetric fog enabled when comparing captures. At scalability settings that disable it the moving banks will be absent.

At Spillway Mill the original mill mesh remains a hidden collision proxy. The new visible structure leaves five openings between six original piers. The water mesh keeps the creek and plunge pool without the former sheets. The [falls kit](../../Tools/Assets/Spillway/falls.py) supplies the headrace and cascades, aerated water and spray. Only mission writes the map.

## Verification and handoff

The [saved map](../../Content/Blackpine/Maps/L_Blackpine.umap) passed a [fresh UE 5.9 reload](../../Archive/Local/Blackpine/Phase9/Verify-20261213-191547-509.log) with zero map check warnings or errors. The [verification report](../../Archive/Local/Blackpine/Phase9/verified.json) records zero visible SM_BlackFir components and all six spillway layers. The 48 complete paths, 60 reveal traces, 21 heavy checks, five objective distances, bridge and five intermittent lamp pairs match Phase 8. All 2,828 [capsule samples](../../Archive/Local/Blackpine/routes.json) passed. The water generation retained all 367 wakes and 469 bank stone placements.

Look up at the crowns on [Ridge](../../Archive/Local/Blackpine/Phase9/Pines.png) and [Creek](../../Archive/Local/Blackpine/Phase9/AboveCreek.png). Compare the fog against the rocks and foliage in [Creek A](../../Archive/Local/Blackpine/Phase9/DriftA.png) and [Creek B](../../Archive/Local/Blackpine/Phase9/DriftB.png), then across the road above the amber lamp in [Climb A](../../Archive/Local/Blackpine/Phase9/LowA.png) and [Climb B](../../Archive/Local/Blackpine/Phase9/LowB.png). Each pair uses one fixed camera about two seconds apart. The earlier [control capture](../../Archive/Local/Blackpine/Phase9/DriftOff.png) disables just the new banks. Check the [west abutment](../../Archive/Local/Blackpine/Phase9/FallsWest.png), [five outlets](../../Archive/Local/Blackpine/Phase9/FallsUnderBridge.png) and [crossing](../../Archive/Local/Blackpine/Phase9/Tailrace.png).

These are editor checks. Test in game with F both on and off, watch both 28 m turns, then lower and cross the bridge. Check frame time during a swarm on the climb and at Freight. No packaged build or multiplayer performance measurement was run by mission.

## Reproduce

Use the Phase 8 level, existing generated scene and verification files under Saved/Blackpine and the installed falls packages. Coordinate the UE slot before opening the project. The first two commands regenerate the water and mill geometry under Saved/Blackpine/Phase9.

~~~powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\bridge_geometry.py" -- --falls
& $blender -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\watershed.py" -- --falls
& .\Tools\Blackpine\Phase1.ps1 Apply -Phase 9
& .\Tools\Blackpine\Phase1.ps1 Verify -Phase 9
~~~

Apply backs up the level and any existing Weather packages. Verify reopens the saved level, captures the route and checks collision, navigation, encounters and materials. The optional Preview action is for development on Phase 8. It writes Weather materials and screenshots with the existing spillway and leaves the map unsaved.
