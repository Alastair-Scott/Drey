# Blackpine heavy attacks

13 December 2026. Source handed to integration for the combined Unreal build and host/client tests. Offline checks covered action timing, the nominal travel cap at 24 to 120 Hz, pool patch bounds, tick budget and the aggregate hit signature. These checks do not verify movement prediction, navigation, rendering or sound.

[Heavy behaviour](../../Source/Drey/DreyHeavy.cpp) runs on the server. Clients seek poses, glob and sound from replicated Kind, action start, active flag and aim. All offsets below use the start of the warning. The [pool](../../Source/Drey/DreyAcidPool.cpp) replicates independently. No map, movement component or encounter budget changes.

| Encounter | Behaviour and timing | Damage |
| --- | --- | --- |
| Trail and relay, Springheel | Attempts a lateral approach for up to 1.2 s inside 16.5 m. Skips flanking inside 3.5 m. Warns within 10 m, takes off at +0.85 s towards the original position and lands around +1.61 s. Ends at +2.14 s. | 25 within 1.85 m at touchdown |
| Climb, Gallnut | Withdraws inside 18 m even when ready to spit. Holds with sight at 18 to 32 m. Cheeks brighten until release. First warning eligible after 1.5 s. Glob at +1.12 s, pool at +1.79 s, pose ends at +1.92 s. Next warning after 10 to 15 s, longer if out of range or blocked. | 15 at impact, then 5 once a second while inside, up to five pulses |
| Station 09, Bulwark | Warns within 15 m. Commits to one heading and rushes from +1.61 s at 12 m/s until a wall, interruption or +3.11 s. The first inactive update tells audio to stop the rush. | 30 on contact, another 15 if a carried player hits a wall |

The Gallnut checks static terrain under the target and along the arc before committing. Killing the caster before impact cancels the cast. Once landed, one PlayAcid multicast supplies the splash and fizz. The puddle lasts six seconds even if the caster dies. Its ground-aligned film has a scalloped perimeter, darker patches and locally animated bubbles. The server checks feet within 2 m, within 40 cm of the surface plane and clear of static cover. The visible edge varies slightly inside that radius. A single plane may clip or overhang sharp terrain changes.

## Integration checks

1. Enable LogTemp Verbose on the server. Compare warning times with Springheel launch and landing, Bulwark charge, contact and stop, and Acid pool creation and damage. Observe from host and remote player.
2. Sidestep the Springheel after the cry. Confirm the capsule leaves the ground and the landing stays committed. Repeat on stairs and slopes.
3. Stand still through one Gallnut hit, then test leaving, reentering, standing behind cover and killing the caster just after impact. Check a second warning with uninterrupted sight. Verify a late observer sees the pool until server expiry without replaying its initial splash.
4. Line up two crew members in the rush, then test a slanted wall and an open lane. Each vulnerable player should take one hit. Roll through first contact and roll again in a separate trial while being pushed. Check protected spawns, target death, disconnect, charger death and mission end. Movement should return promptly with no push after respawn. Watch for client corrections under latency.
5. Check one aggregate hit against a low-health heavy and against the Matriarch. HitByPlayer accepts an optional hit count defaulting to one. It adds the headshot bonus once, limits credit to remaining health and awards one kill. Confirm the shared Matriarch bonus and the existing extraction clock.

See the [wave sheet](Encounters.md#wave-sheet) for multiplayer variants.
