# Brood | Heavy creatures

For the current boss, see [Matriarch movement and launch handoff](Matriarch.md). The Phase 2 Matriarch numbers below describe the previous pursuit and roar.

## Phase 2 playback

[HeavyVisualComponent](../../Source/Drey/Brood/HeavyVisualComponent.cpp) creates one collision-free skeletal component on the character. The skin uses the current capsule half-height for the ground offset. A -90 degree yaw maps UE mesh +Y onto actor +X. UpdatePose uses elapsed server phase time for both looping pursuit and clamped actions. GetHeadLocation reads the animated head in world centimetres on the host and clients. It returns the actor centre before the first visual pose or on a dedicated server.

| Creature | Skin scale / stride per cycle (cm) | Source pursuit loop | Action | Runtime source and sample |
|---|---|---|---|---|
| Springheel | 1.10 / 99.69 | 0.34 s | Vault 1.74 s | [Blend](../../Assets/Creatures/Rigged/HeavyRuntime/springheel.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyRuntime/springheel_motion.glb) / [Stride](../../Archive/Local/Brood/HeavyPhase2/springheel_025.png) |
| Bulwark | 1.23 / 92.25 | 0.74 s | PlateWarning 2.08 s | [Blend](../../Assets/Creatures/Rigged/HeavyRuntime/bulwark.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyRuntime/bulwark_motion.glb) / [Stride](../../Archive/Local/Brood/HeavyPhase2/bulwark_055.png) |
| Gallnut | 2.25 / 88.90 | 0.44 s | PouchHeave 1.92 s | [Blend](../../Assets/Creatures/Rigged/HeavyRuntime/gallnut.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyRuntime/gallnut_motion.glb) / [Stride](../../Archive/Local/Brood/HeavyPhase2/gallnut_033.png) |
| Matriarch | 1.75 / 239.82 | 0.98 s | DockRoar 2.90 s | [Blend](../../Assets/Creatures/Rigged/HeavyRuntime/matriarch.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyRuntime/matriarch_motion.glb) / [Stride](../../Archive/Local/Brood/HeavyPhase2/matriarch_073.png) |

The source chain is Alastair's [original GLBs](../../Assets/Creatures/GLBs/), [working rigs](README.md), single-action HeavyStudies below, then HeavyRuntime copies. The original action samplers and their bytes match across both sets. Pursuit adds diagonal steps, a soft extension limit, torso movement and delayed tail movement. The boss has two additional pelvis children to move her lower paws independently of her arms. The 100 Hz Blender check evaluates every vertex, seats the lowest point on the floor and verifies a closed loop. Both stride phases were rendered for review. All four two-clip GLBs passed Khronos validation with zero errors and warnings.

[Independent Blender reimport](../../Assets/Creatures/Rigged/HeavyRuntime/playback.json) sampled all eight exported clips every 10 ms. In pursuit the minimum vertical distance from hip to knee was 48 mm for Springheel, 214 mm for Bulwark, 42 mm for Gallnut and 235 mm for Matriarch. The lowest vertex stayed within 0.001 mm of level ground. These figures describe the flat-floor test.

The game holds the action's neutral first frame while stopped. The [shared size factors](../../Source/Drey/DreyHeavy.h) scale each skin uniformly around the capsule foot and multiply the authored pursuit stride. The pursuit phase uses elapsed time and configured maximum speed divided by the scaled stride. Only pursuit is speed-adjusted. Expect some foot sliding when accelerating or turning and no slope adaptation. Actions always run at the times below. The mesh itself has no collision.

### Springheel pounce

Pass Vault clip time (0 to 1.74 s) to UpdatePose. The capsule supplies the flight path. From 0.45 to 1.21 s the skin subtracts the [authored pelvis lift](../../Tools/Creatures/GLBs/studies.py) in centimetres using `air = clamp((Elapsed - 0.45) / 0.76, 0, 1)` and `lift = 490.5 * 0.76^2 * air * (1 - air)`. Multiply this lift by the skin scale before subtracting it from the skin location. The 70.8282 cm authored peak gives a 77.911 cm correction at 0.83 s at scale 1.10. It is zero at takeoff, landing and outside Vault. Seeking directly into flight uses the same correction. Ending the action restores the normal ground offset immediately.

The formula matched all 175 exported Vault pelvis samples within 0.001 cm. Integration still needs to check host and client head alignment, mid-flight joins and paw contact on landing with the moving capsule.

### Matriarch height at 1.75 scale

Offline checks used every skinned vertex at 10 ms intervals for the [close, medium and far meshes](../../Assets/Creatures/Rigged/Quality/matriarch/) and [original pursuit mesh](../../Assets/Creatures/Rigged/HeavyRuntime/matriarch_motion.glb). The four source hashes match the quality audit. Pursuit stayed above 6 m in all 99 samples per level. Across all four levels the lowest-to-highest vertex span ranged from 6.311 to 6.686 m, and the highest point above the ground pivot ranged from 6.328 to 6.690 m. DockRoar ranged from 6.357 to 6.678 m over 291 samples per level.

The smallest pursuit span occurred at 0.42 s on the far mesh. Its lowest point can float up to 3.52 cm above the pivot during the stride. Check distant foot contact and pad clearance in game. These measurements exclude UE animation compression, terrain and capsule motion. No engine run was performed for this size change.

### Unreal 5.9 verification

The original Phase 2 import installed 32 packages totalling 102,763,992 bytes. See [package hashes](../../Archive/Local/Brood/HeavyPhase2/installed.json) and [fresh reload log](../../Archive/Local/Brood/HeavyPhase2/Check.log). For each Form in the table the mesh is at `/Game/Brood/<Form>/SK_<Form>/SkeletalMeshes/SK_<Form>`. Append the action name or `Pursuit` directly to the mesh path for its sequences. The skeleton and generated physics asset sit beside the mesh. Each form folder contains an opaque skeletal material and two textures. The [quality import](QualityImport.md) added multiple detail levels and raised Matriarch colour to 4096. All other heavy maps remain capped at 2048. The colour sampler is sRGB with the rig tint, roughness uses linear G and metallic uses linear B scaled by 0.15.

- Mesh ingest warned once per temporary GLB about absent materials. The import script separates the original embedded JPEGs for explicit sampler control. Both material creation and fresh reload finished with zero errors and warnings. The eight extracted JPEGs matched the rig reports.
- Reload checked mesh size, zero floor, material, texture settings, compatible skeletons, clip durations, stationary root, forward head position and head motion. In table order the hind paw travelled 28.86, 35.35, 15.90 and 73.62 cm along the forward axis. The maximum head or sampled hind paw endpoint difference was zero for the first three. Interchange sampled the Matriarch loop at 0.979167 s, giving a 1.167 mm endpoint difference. All four actions retained their cue clocks.
- The six original GLBs and 19 Nibbler packages matched their existing hashes. The [initial integration build](../../Archive/Local/Integration/Phase2/DreyEditor-backup-2026.12.13-02.09.56.log) compiled HeavyVisualComponent.cpp and DreyHeavy.cpp. Integration corrected a shared GameState naming conflict and the [combined editor rebuild](../../Archive/Local/Integration/Phase2/DreyEditor.log) succeeded. Integration owns host/client tests and the cooked build. In play, check actor facing and floor, idle versus pursuit, obstacle turns, the landing and attack cues, a client joining mid-action, and the boss arm clearance on the pad. Check for body clipping outside the gameplay capsules.

### Rebuild the original single-LOD set

For the current assets, follow the [quality import](QualityImport.md) after rebuilding the original stage.

Run from the project root. The Blender step replaces only generated HeavyRuntime derivatives and review stills. Reserve an editor slot for Unreal. Use a fresh stage name starting with HeavyPhase2 for a subsequent import. Installation checks successful reload and refuses to overwrite changed destination files.

~~~powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Creatures/GLBs/pursuit.py --
node Tools/Creatures/GLBs/check_pursuit.mjs
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 3 --factory-startup --python-exit-code 1 -P Tools/Creatures/GLBs/check_heavy.py
$stage = 'HeavyPhase2'
foreach ($mode in 'Import','Materials','Check') {
    & ./Tools/Creatures/GLBs/brood.ps1 -Stage $stage -Mode $mode
}
python Tools/Creatures/GLBs/install_brood.py $stage
~~~

## Original action studies

Four action studies use the packed working rigs. Open a Blender file and scrub the marked timeline at 100 fps. The GLBs have one action each, with source textures and no horizontal root travel. Times below are in seconds from clip start. Treat them as audition points for animation and audio, independent of the encounter clock.

| Creature | Action and cue times | Files |
|---|---|---|
| Springheel | Vault, 1.74 s. Compress at 0.32, take off at 0.45, peak at 0.83, land at 1.21, settle at 1.32. The pelvis includes a ballistic arc. Avoid applying a second lift in gameplay. | [Blend](../../Assets/Creatures/Rigged/HeavyStudies/springheel.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyStudies/springheel_motion.glb) / [Apex](../../Archive/Local/Brood/HeavyStudies/springheel_083.png) |
| Bulwark | PlateWarning, 2.08 s. Three shoulder knocks at 0.48, 0.84 and 1.20, then brace at 1.61. Armour follows the shoulders as one skin. | [Blend](../../Assets/Creatures/Rigged/HeavyStudies/bulwark.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyStudies/bulwark_motion.glb) / [Knock](../../Archive/Local/Brood/HeavyStudies/bulwark_048.png) |
| Gallnut | PouchHeave, 1.92 s. Gurgle at 0.45, inhale at 0.88, hiss at 1.12, recoil at 1.33. The cheek pouches pivot independently. No particles. | [Blend](../../Assets/Creatures/Rigged/HeavyStudies/gallnut.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyStudies/gallnut_motion.glb) / [Hiss](../../Archive/Local/Brood/HeavyStudies/gallnut_112.png) |
| Matriarch | DockRoar, 2.90 s. Draw breath at 0.60, roar at 1.23, arms high at 1.77, downswing at 2.11, recover at 2.34. The working copy isolates the lower paws from the arms. | [Blend](../../Assets/Creatures/Rigged/HeavyStudies/matriarch.blend) / [GLB](../../Assets/Creatures/Rigged/HeavyStudies/matriarch_motion.glb) / [Raise](../../Archive/Local/Brood/HeavyStudies/matriarch_177.png) |

All four GLBs passed Khronos validation with zero warnings and errors. Evaluated the skinned meshes every 10 ms and inspected key renders. Springheel's lowest vertex clears the ground by 64 cm at peak. Bulwark has up to 3.15 mm ground overlap. The other three have no measurable penetration at the reported precision. The Matriarch's original bind pulled the lower paws into the air, so the study transfers some arm influence back to the chest and pelvis. This change is confined to the study GLB and Blender copy. The original rest rigs remain untouched.

Rebuild serially with the [rig prerequisites](README.md) installed. The script replaces the generated studies, measurements and stills. For a single study pass its lowercase name after the double dash. Use the Phase 2 rebuild above to append pursuit to these action exports.

~~~powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Creatures/GLBs/studies.py --
node Tools/Creatures/GLBs/check_studies.mjs
~~~
