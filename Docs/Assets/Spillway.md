# Spillway Mill water

The six visual actors in `/Game/Blackpine/Falls` share an origin at (31500, -4200, 0) cm. The five chutes run south towards +Y, over the sill at roughly 8.15 m into the existing pool at -4.15 m. The rear of the headrace is sealed. Keep the existing six piers, collision and tailwater. Remove the old opaque gate faces and the five flat waterfall sections from the visible geometry.

The mission generator loads [falls.py](../../Tools/Assets/Spillway/falls.py) via `runpy.run_path`. Call `dress(actors, spawn, asset)` once after clearing the previous dressing, then `verify(all_actors, report)` after reopening. The hook places six non-colliding meshes with shadows disabled. It never saves a level. The `views` list supplies bridge, western approach low pool and under-bridge cameras.

## Art and cost

All geometry, flow fields and shaders were authored for Drey. No vendor content, new runtime plugins or gameplay tick. The six meshes have one material each and total 124,372 triangles before culling. One 1024² texture packs the three periodic fields. The masked core writes depth. The outer strands, foam, drifting mist and 1,325 ballistic droplets use translucency. Check overdraw near water level on target hardware.

The geometry uses five sill speeds from 1.23 to 2.19 m/s and a 9.81 m/s² downward acceleration. Texture V follows travel time. The material uses that coordinate to stretch the descending water. The wet sill plates and ironwork behind the streams catch direct light. The simulated sky contribution also keeps the spray visible in shadow.

## Verified on 13 December 2026

An isolated Unreal 5.9 render confirmed five separate arcs, reflections on the outer outlets and spray reaching the pool. Two stationary bridge captures 1.7 seconds apart showed a mean absolute change of 22 green levels out of 255 across the central flow, compared with 0.27 on the backing. This motion check preceded the final increase in spray and surface breakup.

The final materials and meshes passed a fresh editor reload, shader recompilation, material and texture binding checks, source triangle and dimension checks, and zero generated collision checks. The installed files total 5,590,361 bytes. All 13 match their staged SHA-256 hashes. Local evidence is in `Saved/PackImport/Spillway` under `Check.json`, `installed.json` and timestamped logs.

The mission owner saved the combined level and reopened it in a fresh editor. In the five map captures under `Saved/Blackpine/Phase9`, `FallsWest.png` shows the lip profiles, `FallsUnderBridge.png` shows all five impacts and `Tailrace.png` shows the view past the bridge railing. The cold centre highlight is particularly bright in `FallsPool.png`, with visible water detail. There were no obvious seams or exposed gaps in these views. Editor captures do not measure runtime performance.

## Reproduction

From the repository root in a coordinated isolated editor slot, use a clean scratch stage under `Saved/PackImport/Spillway`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --python-exit-code 1 -P Tools/Assets/Spillway/build.py
./Tools/Assets/Spillway/stage.ps1 -Mode Import
./Tools/Assets/Spillway/stage.ps1 -Mode View
./Tools/Assets/Spillway/stage.ps1 -Mode Check
```

Use `Shade` between Import and View for material-only edits. The isolated view creates temporary piers and lights and borrows the existing pool material for inspection. It never opens Blackpine. Import reuses an existing flow texture, so regenerate in a clean stage if the texture generator changes. After Check succeeds and Unreal exits, promote only the 13 packages under `FallsStudy/Content/Blackpine/Falls` to the matching project path and compare SHA-256 hashes. Do not promote the preview's Wilds folder.
