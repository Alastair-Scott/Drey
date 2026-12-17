# Blackpine | Nibbler runtime

Phase 1 uses the [shared timing](../Archive/FirstEncounter.md) below. The [Phase 1 study](../../Assets/Creatures/Rigged/FirstTurn/FirstTurn_Phase1.mp4) uses the new Ridge audio, with the watch at 2.40 s and launch at 7.20 s in the film. The [original Blender film](../../Assets/Creatures/Rigged/FirstTurn/FirstTurn.mp4) is a faster motion study with an earlier audio edit. Do not time gameplay to that film.

## Authoritative clock

Each occupied trail has a separate subject and replicated start time. The actor faces the witness. Both rigs stay on the same ground pivot and the camera stays with the player. Audio attaches to the actor and seeks or skips elapsed cues. No animation notify duplicates a shared event.

| Seconds from stop | Action | Sound |
|---|---|---|
| Before | Loop Forage (2.4 s). Ordinary animals at Pod Hollow use Flee (0.34 s loop). | Stop ordinary chitter at the warning. |
| 0 to 1.40 | Play StopWatch once across 1.40 s. | Listen for the quiet gap. |
| 1.40 | TurnBase and TurnMutant start together. Each 1.45 s clip plays over 3.40 s. | Crack on the first shoulder recoil. |
| 2.40 | The wave reaches the face and forelimbs. The head query switches to the mutant. | Distorted rattle. |
| 3.94 | Hide the original skin. The mutant finishes growing and coils. | Restore the local ambience from 4.40. |
| 4.80 | Launch Attack at authored speed. | Pounce on release. |
| 5.14 | Maximum reach reference. Only the server resolves actual contact. | No damage notify. |
| 5.52 | End Attack after 0.72 s. Chase loops every 0.30 s. | No replay on phase seek. |

Later mill spawns enter Chase directly. [Mission placement](../Blackpine/Encounters.md) and [audio](../Audio/README.md) are separate handoffs. One party crossing must not spend both branch reveals. Test simultaneous arrivals, late relevance partway through Turn and a delayed second branch during an active mill wave.

## Implemented and checked

[UNibblerVisualComponent](../../Source/Drey/Brood/NibblerVisualComponent.cpp) creates two local, non-colliding skeletal mesh components in BeginPlay for creatures that can mutate. The four permanent Pod Hollow squirrels use ADreySquirrel. They allocate only the base skin, keep its default RevealCM of zero and need no dynamic material instances. They only forage or flee. UpdatePose takes seconds since the replicated phase started. The player is paused between explicit seeks. No local animation timer, camera override or collision change. GetHeadLocation returns the active head bone in world space with an actor-relative fallback before the rig is available. The shared character owns locomotion, hostile state, damage, replication and gore.

Both [Base](../../Content/Brood/Base/) and [Mutant](../../Content/Brood/Mutant/) use their own skeleton, physics asset, clips, masked material and two original embedded image sources. The [quality import](QualityImport.md) raised the colour cap to 4096, kept masks at 2048 and added four detail levels per form. Only visible skins tick. Interchange imported forward as local +Y, so both skins use -90 degrees yaw and sit at the negative of the capsule's current half-height. The shared ground pivot stays fixed as the skins grow. Both rest bounds start at Z 0. The GLBs retain their own topology and UVs.

[SmallScale](../../Source/Drey/DreyNibbler.h) keeps squirrels and pre-turn Nibblers at 1.00 with an 18 cm radius and 24 cm half-height. From 1.40 to 4.80 s of Turn both skins ease together to 1.05. The mutant is then about 88 cm long including its tail, with a capsule radius of 18.9 cm and half-height of 25.2 cm. Verify all four squirrels flee without revealing a mutant. Watch for foot drift through the turn and check a late join during the reveal.

The RevealCM parameter stays in mesh-local centimetres at every scale and drives an irregular expanding boundary around mesh-local (0,17,21) cm. Two sine fields perturb the shared distance. The masks overlap by roughly 6 cm to cover noncoincident surfaces. A red emissive edge on the mutant marks the advancing tissue. The runtime material uses this inexpensive approximation of the [Blender scene](../../Assets/Creatures/Rigged/FirstTurn/FirstTurn.blend) noise. The authored pelvis scale of 0.88 to 1 remains part of the clip alongside the shared component scale.

| Seconds from stop | 1.40 | 1.61 | 2.06 | 2.40 | 2.88 | 3.42 | 3.94 |
|---|---|---|---|---|---|---|---|
| RevealCM | 0 | 9.2 | 14.5 | 32.3 | 35.8 | 57.4 | 76 |

UE 5.9 commandlet results on 13 December 2026

- [Import](../../Archive/Local/Brood/Nibbler/Import.log) read the [base](../../Assets/Creatures/Rigged/FirstTurn/nibbler_base_motion.glb) and [mutant](../../Assets/Creatures/Rigged/FirstTurn/nibbler_mutated_motion.glb) animation sets after SHA-256 checks. Two expected empty material warnings came from the intermediate GLBs. The [material pass](../../Archive/Local/Brood/Nibbler/Materials.log) assigned custom graphs and finished with zero errors and warnings.
- [Fresh reload](../../Archive/Local/Brood/Nibbler/Check.log) passed with zero errors and warnings. Both materials, masked mode, RevealCM, skeletal usage, colour space and texture caps were checked. Mesh lengths are 72 and 84 cm. All seven durations and skeleton references matched. At 10 ms samples the roots stayed fixed, heads stayed forward and each clip moved the head by at least 4.65 cm. [19 original packages](../../Archive/Local/Brood/Nibbler/installed.json) matched the staged hashes.
- [Offline validation](../../Assets/Creatures/Rigged/FirstTurn/checks.json) covers the original glTFs. The [revised chase pose](../../Assets/Creatures/Rigged/FirstTurn/Chase.png) uses independent hock bending. Both knees stayed at least 45 mm below the hips in Flee and 43 mm in Chase. Maximum sampled ground overlap was 1.57 mm.

The combined editor build passed per the integration owner. The [solo log](../../Archive/Local/Integration/Phase1/Solo/solo.log) records Turn at 4.037 and Attack at 8.837. The [rendered run](../../Archive/Local/Integration/Phase1/View/solo.log) recorded crack at 1.417, rattle at 2.430, breath at 3.382 and pounce on release. See [watch](../../Archive/Local/Integration/Phase1/View/Watch.png), [change](../../Archive/Local/Integration/Phase1/View/Change.png) and [launch](../../Archive/Local/Integration/Phase1/View/Launch.png). These are local captures by integration.

Master owns the combined builds and playtests. Confirm the two materials in the actual scene, phase continuity under latency, travelling paw slip, changes of direction, shadows, framerate and slope alignment. A phase interrupt can jump from the current forage pose to the first watch pose. This component seeks directly and does not crossfade unrelated phases. Check headshot placement and the cooked build. No editor playtest or package build was run by the art owner.

## Rebuild the original single-LOD set

For the current assets, follow the [quality import](QualityImport.md) after rebuilding the original stage.

Use a coordinated commandlet slot. Run from the project root. Use a new Stage name for changed imports. The installer refuses to replace differing bytes. The original five-million-triangle GLBs and review levels remain untouched.

~~~powershell
./Tools/Creatures/GLBs/brood.ps1 Import -Stage Nibbler
./Tools/Creatures/GLBs/brood.ps1 Materials -Stage Nibbler
./Tools/Creatures/GLBs/brood.ps1 Check -Stage Nibbler
python Tools/Creatures/GLBs/install_brood.py Nibbler
~~~

The separate [first-turn.ps1](../../Tools/Creatures/GLBs/first-turn.ps1) rebuilds Blender derivatives from the packed rest rigs. It replaces generated working files. The offline Phase 1 render samples the watch and both turn actions at their slowed rates. It uses the Ridge audition from 13.20 s with the stop at 15.60 s in the WAV. Preserve manual edits separately.
