# Blackpine industrial remnants

Installed and reloaded in an isolated UE 5.9 project on 13 December 2026. [Blender review](../../Archive/Local/PackImport/Remnants/review.png) shows the sagging span, torn span and lamp post. The [seven packages](../../Content/ThirdParty/PolyHaven/Remnants/) total 3,512,344 bytes. All seven matched their [installation hashes](../../Archive/Local/PackImport/Remnants/installed.json). Mission owns placement, cable routing, lamp overrides and gameplay collision.

## Placement

All values below are local centimetres in Unreal at 1× scale, pitch and roll 0°. The folder is `/Game/ThirdParty/PolyHaven/Remnants/`. The ground pivot is at the first post. Sink the exposed bases into the verge. Both spans include a second post at X 300, with the upper end bent out of line. Leave gaps between runs to avoid double posts and keep the torn section's +Y curl clear of the path.

| Mesh | Minimum XYZ | Maximum XYZ | Triangles |
|---|---|---|---:|
| SM_Fence_Sag | −5.65, −23.40, −22 | 314.54, 14.70, 210.88 | 15,496 |
| SM_Fence_Torn | −5.65, −6.20, −22 | 331.20, 75.14, 210 | 11,728 |
| SM_Fence_Post | −11, −5.65, −22 | 11, 7.85, 210 | 720 |

Each piece uses one opaque instancing-enabled M_Fence slot and a single LOD. The wires are physical geometry. Use sparse runs and distance culling. There are no simple or convex collision shapes. Disable collision and navigation on decorative components.

### Caged fixtures

Use `/Game/DerelictCorridor/Assets/Fab/Megascans/3D/Ind_Ware_Light_Bulkhead_Metal_Caged_01/SM_Ind_Ware_Light_Bulkhead_Metal_Caged_01_B` for live or intermittent lamps and the same path ending in `_A` for dead lamps. Each has 3,866 triangles. Both measure X −7.18 to 7.28, Y −0.27 to 13.01 and Z ±10.70. Their back-centre pivot and flat mounting surface face away from local +Y.

- Put the lamp pivot at post-local (0, 7, 175), relative rotation zero, scale 1.0 to 1.2. The plate is 22 × 34 cm. Aim +Y toward the path by subtracting 90° from the desired outward heading. Apply the complete post transform to fallen lamps and wiring. Pitch ±90° lays the post along X. A slight roll about the fallen shaft turns the cage upward.
- Keep slot 0 on the vendor metal. Slot 1 on B is named M_Glass_Inst but also uses MI_Ind_Ware_Light_Bulkhead_Metal_Caged_01 by default. Neither slot has an emissive scalar. Assign the mission glass material with Power to slot 1 only and position the light about 17 cm times lamp scale out along +Y from the lamp pivot. A has a single slot.
- The existing `/Game/DerelictCorridor/Assets/Custom/LightFixture/SM_Light_Fixture_01` has an emissive slot 1 with Intensity and Color, default intensity 2000. Bounds are ±11.83, ±21.06, 0 to 35.26. The larger fitting suits a utility wall.
- `/Game/Meshes/SM_Lamp01` hangs 17.92 cm below its pivot. SM_Lamp02 is 12.25 × 8.18 × 26.71 with its pivot at the bottom. Both have MI_LampSet02 and MI_Glass03 slots. The first uses the exact scalar spelling `Emissive Intesity`.
- `/Game/DerelictCorridor/Assets/Custom/Cables/SM_Cables_01_Cables_Hanging_02` extends 512 cm along −X from the high end, dropping 110 cm, with seven material slots. Suffix 03 extends 264 cm and drops 112 cm. Mission is routing custom slack cable to suit the terrain.
- The laboratory fence measures 9.8 × 127.2 × 111.3. The clean sci-fi panel measures 279.8 × 29.6 × 117.0. Both are much lower than the new weathered boundary fence. [Read-only audit](../../Archive/Local/PackImport/Remnants/audit.json) covers 21 local props. The installed vendor files were left intact.

## Sources and checks

The [geometry generator](../../Tools/Assets/Remnants/fence.py) is original to Drey. Rusty Metal 04 by Amal Kumar is [free on Poly Haven](https://polyhaven.com/a/rusty_metal_04) under [CC0](https://polyhaven.com/license). Attribution is optional. The [manifest](../../Assets/ThirdParty/PolyHaven/Remnants/source.json) pins three 1K maps and their hashes. Colour is sRGB, normal is DirectX, ARM packs occlusion, roughness and metallic. Existing Fab items retain their [pack licences](Packs.md). No new purchase or plugin is needed.

From the project root, regenerate into a fresh Saved/PackImport/Remnants scratch directory. Reserve an editor slot for the last two commands.

~~~powershell
python -B Tools/Assets/Remnants/fetch.py
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Assets/Remnants/fence.py
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Assets/Remnants/stage.ps1 -Mode Import
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Assets/Remnants/stage.ps1 -Mode Check
~~~

[Reload results](../../Archive/Local/PackImport/Remnants/verified.json) matched the imported bounds, triangles, texture settings and material assignments. The exporter compensates for UE's FBX Y reflection. For another vendor audit, run [audit.py](../../Tools/Assets/Remnants/audit.py) in a disposable Audit project beside RemnantFinal with isolated copies of DerelictCorridor, Laboratory, SciFI_Lite_Assets, Meshes, Materials and Textures. Keep exported vendor review geometry private and outside Content. In game, check light spill, clearance around the broken wire and distant shimmer under suit torches on both routes.
