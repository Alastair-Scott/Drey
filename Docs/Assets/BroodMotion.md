# Brood movement and coats

This pass keeps all six skeletons and 18 authored clips. [BroodAnimInstance](../../Source/Drey/Brood/BroodAnimInstance.cpp) blends from the last evaluated bone transforms for 75 ms into actions and 115 ms into locomotion or idle. It does not advance, delay or replay a gameplay cue. [BroodBody](../../Source/Drey/Brood/BroodBody.cpp) takes the displayed local pose into Chaos, including interrupted blends. The older clip-time-only handoff in [Fallen Brood](FallenBrood.md) is superseded.

[BroodMotion](../../Source/Drey/Brood/BroodMotion.cpp) integrates planar speed for ordinary pursuit and escape. It tilts the skin using the existing floor hit, limited to about 18 degrees. The boss stays upright to protect her launch position. Flight returns to upright. The capsule, targeting rules, replication and attack timings are unchanged. Gait and secondary motion are local and can differ across clients.

| Form | Playback changes | Extra triangles nearby | Fur cut, metres from camera |
|---|---|---:|---:|
| Squirrel and pre-turn Nibbler | Offset forage cycles, distance-driven fleeing, six-bone tail lag | 4,400 | 6.50 |
| Mutated Nibbler | Alert posture when stopped, chase linked to speed, shorter lunge blend | 4,700 | 6.50 |
| Springheel | Alert glances, turn response, retains the airborne pelvis correction | 6,100 | 6.50 |
| Bulwark | Breathing and ears at rest, smoothed transitions into and out of the rush | 7,300 | 8.39 |
| Gallnut | Alert posture between spits, keeps the pouch light and spit clocks | 5,200 | 10.11 |
| Matriarch | Speed-linked biped cycle, retains Sentinel, blends out of interrupted actions | 12,800 | 18.00 |

When a heavy creature covers the local third-person camera from behind, its skin and guard hairs hide on that client until the view clears. Collision and animation continue throughout.

## Skinning corrections

Two areas pulled sharply in opposite directions during movement. The [weight pass](../../Tools/Creatures/GLBs/Quality/refine.py) anchors the centre of the Bulwark's underside to its pelvis. On the Matriarch it transfers some hind leg influence to the small paw controls, then smooths the attachment over connected surface edges. Each change covers all four detail levels. Skeletons, actions, vertex positions at rest, triangle indices, UVs and normals are retained. The previous [Matriarch](Matriarch.md) and [quality](QualityImport.md) package hashes for these two meshes are historical.

For every edge touching an edited vertex, the check measures its largest increase over rest length at 33 samples per clip, in centimetres before game scaling. Both the maximum and the 99th percentile improved on all eight levels. Floor extrema changed by less than 1 mm at sampled poses and all sampled boss poses stayed over six metres high at gameplay scale. These figures exclude Unreal compression, pose blending, slopes and physics.

| Close mesh | 99th percentile before | After | Maximum before | After |
|---|---:|---:|---:|---:|
| Bulwark | 3.02 | 1.84 | 20.26 | 3.13 |
| Matriarch | 12.15 | 7.81 | 68.68 | 28.70 |

## Fur

[Skinned guard hairs](../../Assets/Creatures/Rigged/Fur/) add a fine moving silhouette, concentrated on the tails. The [generator](../../Tools/Creatures/GLBs/Fur/tufts.py) samples the existing colours, coat treatment, surface normals and weights. Each tuft is a tapered triangle with a buried root. It uses the same four bone influences throughout. The [shared material](../../Content/Brood/Fur/M_GuardHair.uasset) uses vertex colour and custom primitive data for a damped response to motion and breeze. The extra mesh follows the main bone pose, has one section and casts no separate shadow. The tips retract over the last 35% of the visible range, and the layer hides during the cross-skeleton reveal and disappears on death. The sculpted coat remains throughout.

This is an approximation for swarms. There is no groom solver or individual strand collision. Existing assets and local generation cost no fal credits. These derivatives inherit the original private source terms. The six hair GLBs and eight corrected LOD inputs passed Khronos validation with zero errors and warnings. [Attachment checks](../../Tools/Creatures/GLBs/Fur/check.py) sampled all 18 animation sources at 33 times each. The largest distance from a buried root centre to its sampled surface anchor was 4.55 mm on the base and 35.33 mm on the unscaled boss. This includes intentional burial. Both UE 5.9 commandlets completed with zero errors. The correction pass retained skeleton, material and physics links and mesh detail thresholds. Unreal imports use material-free GLBs and bind the material in the commandlet, so a missing material warning per input is expected.

## Playtest

1. Compare `Drey.Fur 1` and `Drey.Fur 0` near Pod Hollow and approach the wildlife with the torch. Inspect the outline, especially at distance cutovers. Check for a detached coat during a late join or the first turn.
2. Watch acceleration, obstacles, steep banks and the landing after a vault. Check a death while a transition is visible. Look for sliding on sharp turns and the fast Bulwark charge. The pursuit animation caps at five cycles per second. This pass uses body tilt rather than per-paw IK.
3. Inspect the Matriarch's belly on the walk and charge, and the mouth when releasing the brood. Compare CPU animation, skin cache and GPU base pass cost on a busy wave with the fur toggle. In-game performance remains unmeasured.

## Rebuild

Use the [quality Python dependencies](CreatureQuality.md), with the local Queen working GLBs from the [paws and animation steps](Matriarch.md). From the root run the following.

~~~powershell
python -B Tools/Creatures/GLBs/Quality/refine.py
python -B Tools/Creatures/GLBs/Fur/tufts.py
python -B Tools/Creatures/GLBs/Fur/check.py
~~~

The measurements land in `Saved/Brood/Refine/weights.json` and `Saved/Brood/Fur/check.json`. In a coordinated Drey editor slot run [import_fur.py](../../Tools/Creatures/GLBs/Fur/import_fur.py) via the Python commandlet with `-AllowCommandletRendering -RenderOffscreen` to create missing packages and the shared material. Then [import_refine.py](../../Tools/Creatures/GLBs/Quality/import_refine.py) updates the two bodies and those two coats, checking their skeletons, physics links, materials, detail thresholds and triangle counts before saving. The other four coats require explicit reimport if regenerated with changed geometry. No regeneration is necessary for a normal checkout with Git LFS.
