# Nibbler V2

Editable creature asset for Drey. The original four prototypes are preserved separately.

## Current status

This is a substantial work in progress, **not a finished studio-quality asset or a close reproduction of the six reference images yet**. It has continuous skinned anatomy, two form rigs, a root-skinned mutation mesh, native strand fur, authored surface textures, and Unreal import/playback support. The remaining visual gap is strongest around the face, paws, natural coat breakup, and integration of the exposed tissue with the armour.

## Open and review

- Blender: `NibblerV2.blend`. `SK_Nibbler_Base`, `SK_Nibbler_Mutant`, and `SK_Nibbler_Transform` are separate objects. `Mutation` and `Convulsion` are the transition shape keys.
- Unreal: open `Drey.uproject`, then `/Game/NibblerV2/NibblerReview`.
- `/Game/NibblerV2/BP_NibblerReview` packages the meshes, default clips, fur assets, bindings and mutation caches. Its preview form selects normal, transforming or mutant. The middle map actor loops through the mutation in Play mode. `BeginMutation` is also callable from Blueprint.
- `Previews` contains actual Blender renders and animation movies. `Previews/EngineBeauty` contains accumulated UE renders of the actual assets. `Previews/UE-Nibbler-Mutation.mp4`, when present, is the actual deterministic UE mutation playback. Older `UE-Base-0.png` style diagnostic screenshots predate the current pass. These are not generated concept images.

## Asset structure

- `Exports`: skeletal FBXs, nine skeletal clips, one mutation clip, and twelve groom Alembics.
- `Textures`: 4K normal/mutant body maps, shared 2K PBR maps, source surface tiles, and the card atlas.
- `animation_manifest.json`, `material_maps.json`, `export_manifest.json`: machine-readable import data.
- `../../ConceptReferences/SquirrelMutationStudy`: the six supplied concept references.

Normal form: Idle, Scamper, Sniff, Startle. Mutant: Idle, Bound, Threaten, Attack, Death. Animation is baked at 24 fps. Mutation spans 73 samples, or three seconds. Death is an authored collapse, not a physics ragdoll.

The Blender source uses metres, Z up and -Y forward. FBX and Alembic are imported into Unreal centimetres, with matching axis conversion. Static grooms bind to the skeletal meshes. The transformation uses full strand caches synchronized to its morph animation, then switches to the mutant rig and idle animation. This is a strand-cache review approach with substantial cache storage, not the final solution for a large horde. The source retains cards for a future gameplay LOD, but the current strand FBXs deliberately omit them.

## Rebuild

Scripts are in `Tools/Creatures/Refined`, relative to the project root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python-exit-code 1 --python Tools/Creatures/Refined/build_nibbler.py -- --stage model
# Then run stages bake, animate, export, and render in that order.
```

`--stage all` runs the full sequence. Model generation replaces the refined source and its actions, so rerun the later stages after changing geometry. The full export also writes several GB of source mutation fur caches. Strand export resamples five Blender Catmull-Rom controls to thirteen points for Unreal, retaining smooth bends instead of five straight segments. `reexport_meshes.py` refreshes FBXs while retaining existing groom exports when the groom has not changed.

`build_groom_writer.cmd` compiles the small Alembic writer using the installed Visual Studio and Unreal third-party SDK. It preserves `groom_root_uv`, `groom_color`, `groom_group_id` and strand widths, which Blender's native Alembic exporter currently omits.

Import with UnrealEditor-Cmd, `-run=pythonscript`, and `-script=<absolute path to Tools/Unreal/import_nibbler.py>`. It supports a null renderer; material shaders compile on an actual renderer. `Tools/Unreal/render_nibbler.py` captures engine screenshots offscreen. Its post-tick callback keeps the Python script alive while asynchronous render resources settle.

## Validation

`Tools/Creatures/Refined/AnimationDiagnostics/actual-rig-validation.json` records evaluated solid-mesh checks on the updated rigs. The latest pass covers every frame of all nine clips: finite geometry, reachable IK goals, floor clearance, loop endpoints and pose continuity. Muscle fibres use the same skin field as their underlying surface. The mutation's hidden emerging surfaces are spread within the body to avoid coincident tangent-welding clusters during engine import.

`surface_validation.json` checks normalized weights, finite morph data and exact fur position correspondence between the normal/transition/mutant endpoints. `Tools/Creatures/Refined/validate_surface_pass.py` regenerates it.

`Saved/NibblerImportReport.json` records the actual imported engine assets, bindings and caches. Import success alone does not establish visual quality; inspect the renders and playback as well.

## Provenance

The concepts and source texture tiles were generated for this project. `Textures/source-texture-prompts.json` records the three surface-tile prompts. Geometry, rigs, fur and animation are editable project-authored assets. No commercial squirrel model or animation pack has been incorporated.

## Current refinement pass

The normal form has a shorter, fuller muzzle and enclosed teeth, ridged pinnae with short inner hairs, splayed fingers with raised joints and curved claws. The mutant has a mandibular arch, rear cheek tissue, lower shoulder scythes, reduced dorsal hooks, chipped/fluted plates and muscle surface relief. A sparse elongated connective-tissue pattern replaces the earlier regular weave. These features remain procedural and still need sculpting judgment and polish against the references.

The coat now has coherent waviness, variable strand length/diameter, sparse flyaways and darker roots. Variation derives from strand identity so it stays identical at the mutation's two switches. Unreal uses the Alembic strand widths for both static bindings and the cache. Width overrides previously made cached fur appear thicker than the final form. The saved Blender source defaults to CPU for portable F12 rendering; review scripts select the discrete HIP GPU explicitly.

`surface_pass.py` and `organic_pass.py` are versioned, idempotent post-build passes. `restore_authoring.py` restores procedural materials in earlier files that did not retain unused shader sources. New builds keep these sources through fake users, and texture rebakes reuse exact material names. `finish_surface_pass.py` rebakes, animates and exports the current source. Model generation still replaces the refined source, so checkpoint before rebuilding.

`Tools/Unreal/render_nibbler_movie.py` animates `PreviewTime` through Sequencer, rendering 121 frames at 24 fps: a one-second normal hold, three-second mutation and one-second final hold. `encode_engine_movie.py` encodes that real engine sequence using Blender's installed FFmpeg support. Groom dynamics are currently bone deformation and authored caches; secondary physical fur simulation is disabled. Gameplay LOD fur and horde performance remain open work.

Checkpoints for this pass are in `Checkpoints/BeforeSurfacePass` and `Checkpoints/SurfacePass3.blend`.

The latest native actor explicitly refreshes groom bounds during manual mutation-cache ticks, with extra bounds margin while growing. Cache-versus-bound fur shading still differs in UE; this is an open rendering issue. `evaluated_groom_validation.json` measures the evaluated source curves at the final mutation: positions agree within approximately 1.5 micrometres and strand colours agree exactly. This does not prove that runtime shading matches.

The front views also show remaining shape problems clearly: the ears are too round, the face is still stylised, and the shoulder joints need layered organic armour rather than exposed tube-like joins. The mutation currently uses a shared whole-body morph and convulsion channel; staggered local emergence and stronger physical movement remain artistic animation work.

The older Blender `Nibbler-Attack.mp4`, `Nibbler-Scamper.mp4` and `Nibbler-Mutation.mp4` clips predate the latest scythe and surface pass. Use the new UE movie for current mutation playback, current FBXs for the nine rig clips, and the new `*-turn-*.png` images for current multi-angle geometry.
