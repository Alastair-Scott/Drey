# Refined Nibbler animation diagnostics

`../animate.py` owns animation authoring only. It does not save the source file, change anatomy/materials, export FBX, or author the mutation morph.

## Public contract

```python
clips = animate_rig(rig, 'base')  # or 'mutant'
# Each item: {name, action, start_frame, end_frame, fps, loop}
```

`name` is the short clip name. `action` is the actual Blender Action. Generated Action names derive from `rig.name`, e.g. `A_Nibbler_Base_Scamper`. Every deform bone is keyed in quaternion/location/scale channels at 24 fps. Existing actions are retained. The first Idle is active when the function returns.

The object scale must be applied. Authoring uses armature-local metres, -Y forward and Z up. Required limb joints must be contiguous. The helper temporarily suspends geometry viewport evaluation while baking and restores it in a `finally` block. Solid skin proxy points are read for nail/pad/hock/corpse clearance; alpha fur cards and groom surfaces are excluded. Bare skeleton fixtures also work.

## Behaviour

Base: Idle, Scamper, Sniff, Startle. Idle has breathing, occasional ear flicks and gaze shifts without constant jaw motion. Scamper couples the hind push-off and offsets fore/hind contacts. Sniff lowers and sweeps the gaze. Startle recoils, pins ears and briefly lifts the forepaws.

Mutant: Idle, Bound, Threaten, Attack, Death. Bound is slower and heavier. Threaten opens the scythes and jaw. Attack has a clear wind-up, staggered left/right strike and recovery. Death rolls around the torso, folds limbs, lets the head follow and settles against the solid envelope.

## Current evidence

`actual-rig-validation.json` and `actual-rigs-final.log` are the final weighted-mesh checks against `Assets/Creatures/NibblerV2/NibblerV2.blend`. They inspect every authored frame for finite geometry, solid grounding, loop endpoint equality and large rotational discontinuities. Diagnostics never save that source .blend.

`verify_actual_rigs.py -- --no-render` runs only the checks. Without that argument it also renders small side-view diagnostic poses. PNGs here can be from an earlier anatomy/groom iteration; they are troubleshooting images, not final presentation renders.

`verify_fixture.py` covers a generic alternate skeleton. `verify_defined_rigs.py` uses the model generator's rest definitions. `verify_baked_playback.py` tests baked action playback and stance goals on those definitions. Fixture .blend files contain only skeletons and diagnostic actions.

## Remaining practical limits

- Contacts are authored for level ground. Runtime uneven-ground IK belongs in Unreal.
- Ground support is computed from solid geometry, with fur allowed to brush surfaces.
- Death is a baked collapse, not a physics ragdoll.
- Gameplay movement, footstep timing, hit windows, blends and Animation Blueprints remain integration work.
- Sampling is 24 fps as requested; exact contact metrics refer to authored frame samples.
