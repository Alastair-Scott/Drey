# Squirrel enemy prototype pack

Four original, editable, rigged creature prototypes built in Blender 5.2.1 LTS. These are starting assets for gameplay and animation integration. They are visibly procedural blockouts, not the high-fidelity finish shown in the concept paintings.

| Creature | Role | Body and silhouette | Approximate overall bounds (metres) |
| --- | --- | --- | --- |
| Nibbler | Small infiltrator | Mostly furry squirrel, incisors, bushy tail, small secondary claws | 0.32 wide ? 0.77 long ? 0.71 tall |
| Razorback | Medium melee runner | Exposed forelimbs, dorsal spikes, long auxiliary scythes | 1.36 ? 2.15 ? 1.99 |
| Spitter | Medium ranged attacker | Olive coat, paired bile reservoirs and throat gland | 1.21 ? 2.45 ? 2.27 |
| Dreadnought | Large armoured bruiser | Broad shoulders, overlapping shell plates, cheek tusks | 3.42 ? 4.26 ? 3.98 |

Height includes the upright squirrel tail. All four currently share the same prototype bone layout but have distinct skeleton assets, proportions, meshes and skin weights. The Spitter has its own attack deformation. Further behavioural and animation differentiation remains.

## Files

`manifest.json` is the import contract, with all paths relative to this folder. Each creature folder contains:

- `<Name>.blend`: editable model, rig, six named actions and lit preview scene.
- `SK_<Name>.fbx`: skeletal mesh in reference pose, without baked animation.
- `Animations/A_<Name>_<Action>.fbx`: one animation per FBX, skeleton only.
- `Preview.png` and `AttackPreview.png`: actual Blender renders of the exported source geometry.
- `asset.json`: mesh counts, dimensions, clip definitions and limitations.

The manifest lists source files and dimensions. `validation.json` records the automated Blender/FBX checks. No engine import is claimed by this pack; Unreal import is a separate integration step.

## Actions

All clips use 24 fps and are authored in place. Vertical root movement in Run and Pounce is visual animation; it does not move the gameplay collision capsule by itself.

| Action | Frames | Duration | Loop | Purpose |
| --- | --- | --- | --- | --- |
| Idle | 1?49 | 2.00 s | Yes | Breathing, jaw movement, tail sway |
| Run | 1?25 | 1.00 s | Yes | Alternating quadruped gait and body bob |
| Attack | 1?29 | 1.17 s | No | Wind-up, jaw opening and scythe/bite strike; Spitter gland expansion |
| Death | 1?41 | 1.67 s | No | Collapse to the side and settling pose |
| Pounce | 1?33 | 1.33 s | No | Crouch/jump silhouette, folded hind legs and forward forelegs |
| Unfold | 1?37 | 1.50 s | No | Compressed torso and tucked secondary claws reveal the mutant silhouette |

Unfold is a pose-and-scale reveal, not a seamless complete small-squirrel-to-large-monster topology change. A final transformation should use purpose-built transition geometry or a synchronized mesh swap and effects.

## Unreal import

1. Import `SK_<Name>.fbx` as a Skeletal Mesh with **Skeleton = None**, **Import Animations = Off**, **Import Uniform Scale = 1**, and scene-unit conversion enabled. The FBX carries metre units; Unreal converts them to centimetres. Do not add an extra 100? scale.
2. Keep this mesh's newly generated Skeleton for its six animation imports. Import each `Animations/*.fbx` with **Import Mesh = Off**, **Import Animations = On**, and that exact Skeleton selected.
3. Compare the imported bounds with the manifest, multiplied by 100 for Unreal centimetres. Check facing in the chosen Unreal importer. The Blender authoring convention is **-Y forward, Z up** and the FBX exporter uses **-Y forward, Z up**. Apply a component yaw offset if the gameplay component expects +X facing; do not rotate the skeleton's root differently per clip.
4. Use looping Idle and Run sequences in a simple Animation Blueprint or Blend Space. Trigger Attack, Death, Pounce and Unfold as non-looping sequences or montages. Keep animation root-motion extraction disabled for this prototype.
5. Generate and tune a Physics Asset and collision deliberately. Automatic collision on every tail/scythe bone is not a suitable final gameplay setup.

The FBX exports base material colours. Blender's procedural Noise/Bump shader network is not baked into texture maps and will not reproduce automatically in Unreal. Replace imported materials with authored Unreal materials or bake a proper texture set during the art pass.

## Validation completed

The validation script reopens all four `.blend` sources and all 28 FBX files (four skeletal meshes, 24 animations). It checks:

- 29 bones on every rig and imported skeleton.
- Every vertex is weighted, with skin weights summing to one.
- Finite geometry and real evaluated mesh deformation in all 24 actions.
- Idle and Run start/end geometry matches for looping.
- Every exported animation contains a keyed action covering its expected range.
- FBX mesh dimensions survive reimport within 0.001 m.

The previews were visually inspected in idle and attack poses. No Unreal gameplay, navigation, replication or performance test is included in this asset pass.

## Remaining art work

- Anatomical sculpt, continuous deformation topology and less stylised faces/fur.
- UVs, baked normal/roughness/albedo textures and a proper fur-card or groom treatment.
- Locomotion foot contacts and IK, attack contacts, collision-aware death polish, species-specific animation character.
- Dedicated transformation art, severable sections, gore interiors and dismemberment setup.
- LODs, skeletal crowd profiling, Physics Assets and Unreal Animation Blueprints.

These near-view prototype meshes are approximately 55k?60k triangles each. The small Nibbler is not yet optimized for a large swarm.

## Rebuild

PowerShell, from any directory:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Projects\Random\xy-game\Tools\Creatures\build_creatures.py'
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Projects\Random\xy-game\Tools\Creatures\validate_creatures.py'
```

Pass `-- --only Nibbler` (or another exact creature name) to the builder for one creature. The builder rewrites only its generated creature files and preserves the source scripts. It uses no downloaded meshes or third-party character assets.
