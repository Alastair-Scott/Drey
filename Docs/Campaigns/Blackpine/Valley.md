# Blackpine recovery

Use the [Windows launch instructions](../../Integration/README.md) for Orbital solo or a listen host with up to three IP clients. The host moves the squad into Blackpine. WASD moves, Space jumps, right mouse focuses and left mouse casts the crew pulse. Hold left mouse to repeat. The small white dot marks aim. Each of the five outlined health segments represents 20 HP. Missing health stays black inside the light border.

## Route

1. Head to Spillway Mill via either trail. Each occupied route can trigger the [4.8-second turn](../../Archive/FirstEncounter.md). Press E within 2.5 m of the yard breaker and spillway switch, in either order. [Link both in time](Spillway.md), then defend the mill for 60 seconds while the bridge lowers.
2. Cross the bridge and follow the upper trail to Station 09. Press E to take the archive core. The glowing canister mounts on the animated upper back of the carrier, with a separate fit for each suit. Death or disconnect drops it for another player to recover with E.
3. Take the service exit and follow the route to Freight Pad. Only the carrier can dock the core at the red mast. Press E and defend for 180 seconds. The shuttle descends in the last eight seconds. Once it lands, any living pilot can press E at the mast to retrieve the core. Only the carrier can press E at the shuttle ramp to extract the squad. Recover a dropped core in place with E. The hold never restarts. The [flight log](Night.md) now runs for 18 seconds before the server returns everyone to Orbital.
4. When the Matriarch actually spawns, the bonus appears for everyone. Driving her off completes it for the whole squad. The shuttle still lands on time if she is attacking.

A fallen player drops the core, ragdolls and spectates a living teammate after a soft fade from the edges to the centre. Use Fire and Focus to cycle forward and back. Any living teammate within 2.5 m with a clear line of sight can hold Interact for three seconds. Releasing early, rolling or moving out of reach cancels the revive. Tap Interact to use an objective beside a fallen player.

A revive restores 25 HP, preserves the magazine and gives three seconds of protection. Regeneration starts ten seconds after a revive or the last hit and restores 5 HP per second. If everyone falls before docking, the squad returns to the last checkpoint together after three seconds. This also covers solo play. A full wipe after docking loses the mission.

## Shared mission tracker

The squad starts with **Reach Station 09**. The first mutation leaves that instruction alone. When a living player spots the raised bridge, everyone sees **Lower the Spillway bridge**. Looking at a nearby switch then reveals the power instructions and relay markers. Using either switch first also reveals the controls. A timeout resets the link and keeps the instructions.

The bridge opening restores **Reach Station 09**. Enter the station to start looking for the core. Turn towards it to reveal the recovery objective and distance. The carrier heads for extraction and teammates escort them. Spotting Freight Pad reveals the beacon. The countdown, bonus and instructions to retrieve the core and board follow the actual extraction state.

The host checks facing, range and static cover ten times per second, using the default field of view. Aiming or changing camera settings can shift the perceived edge of the view. Discoveries survive turnarounds and checkpoint retries. Interaction prompts and server checks work independently of the tracker.

**17 December 2026**. Both Win64 Development targets built. In the [scripted solo run](../../../Archive/Local/Integration/Discovery/Route/solo.log), the tracker held through the ridge mutation, a look away from the raised bridge and a relay timeout. Turning towards the core and pad revealed each objective. The carrier retrieved the core and boarded after the accelerated defence. In a local [listen game](../../../Archive/Local/Integration/Discovery/Duo/host.log), the [client](../../../Archive/Local/Integration/Discovery/Duo/peer.log) spotted the bridge and the host found the controls. Both received the same discoveries. Check the reveal timing on both trails during a normal co-op walk.

## Recovery checks

Win64 Development builds passed for [DreyEditor](../../../Archive/Local/Integration/Rescue/DreyEditor.log) and [Drey](../../../Archive/Local/Integration/Rescue/Drey.log) after removing the temporary staging commands. The [early](../../../Archive/Local/Integration/Rescue/Fade/Early.png), [middle](../../../Archive/Local/Integration/Rescue/Fade/Half.png) and [late](../../../Archive/Local/Integration/Rescue/Fade/Late.png) frames show the fall and gradual loss of vision.

In a [three-player listen game](../../../Archive/Local/Integration/Rescue/Multi/host.log), drop a teammate, release Interact halfway through and restart the hold. The [first attempt](../../../Archive/Local/Integration/Rescue/Multi/Revive.png) cancelled. The second restored 25 HP. The [client](../../../Archive/Local/Integration/Rescue/Multi/peer1.log) followed both living suits, returned to its own view and resumed regeneration. The subsequent full wipe brought all three back together. [Solo movement](../../../Archive/Local/Integration/Rescue/Move/solo.log) reached 500 cm/s backwards and 800 cm/s forwards.

The [Scout](../../../Archive/Local/Integration/Rescue/Inspect/solo.log) fired 13 rays. Compare the [first impact](../../../Archive/Local/Integration/Rescue/Inspect/Coat.png) with the [wounded coat during reload](../../../Archive/Local/Integration/Rescue/Inspect/Reload.png). The [pad test](../../../Archive/Local/Integration/Rescue/Pad/solo.log) set the clock past arrival and cleared surviving packs to expose the next release. New packs arrived at 181, 197, 205 and 209 seconds, then stopped after the kill. These are editor checks with staged damage and placement. A normal co-op run is still needed to judge difficulty.

## Implementation

- Shared [mission state](../../../Source/Drey/DreyGameState.cpp) checks proximity, sight, progress, ownership and time on the server. The player sends an interaction request without a target. HUD, shuttle, lights and core read the replicated state locally.
- [Mission](../../Blackpine/README.md) owns route dressing, navigation and the wave director. [Heavy creatures](../../Assets/HeavyStudies.md) add vaults, a frontal strike, aimed acid and a broad slam. The server resolves each impact after an animation warning. Gallnut deaths use green Niagara effects. Head hits add the red burst.
- [Orbital](../../Orbital/README.md) owns the animated pulse gesture and suit assignment. [Audio](../../Audio/README.md) owns combat, alarm, boss and extraction cues. The revised map references the installed assets directly. Crew, Brood and audio paths are in the cook list.

## Verification

Initial solo tests used the editor game process with fixed steps and scripted inputs. The editor-only Drey.PlaceCrew command skipped the walks using the [standing positions](../../Blackpine/README.md). Unreal's God toggle isolated progress from combat during the long defence. These tests do not measure survival difficulty or mission duration.

- [Optional kill skipped](../../../Archive/Local/Integration/Phase2/Optional/solo.log) tried pickup before either relay, then B followed by A. All eight mixed waves started. The bonus changed from Hidden to Active on the +50 s spawn. Early boarding had no effect. Boarding at +91 s succeeded while the boss was alive.
- [Bonus completed](../../../Archive/Local/Integration/Phase2/Kill/solo.log) recorded the killing hit, shared bonus completion, boarding and return.
- [Squad wipe](../../../Archive/Local/Integration/Phase2/Wipe/solo.log) switched damage back on after docking. The player died at +15.9 s and returned to Orbital.

- [Recovery](../../../Archive/Local/Integration/Phase2/Recovery/solo.log) restored damage at Station 09. The carrier died, dropped the core, respawned after three seconds and recovered it. Disconnect recovery remains untested.
- [Listen host](../../../Archive/Local/Integration/Phase2/Shared/host.log) plus [one](../../../Archive/Local/Integration/Phase2/Shared/peer1.log), [two](../../../Archive/Local/Integration/Phase2/Shared/peer2.log) and [three](../../../Archive/Local/Integration/Phase2/Shared/peer3.log) loopback clients on this PC. The host used A then B, carried and docked the core, killed the Matriarch and boarded. The clients observed Hidden, Active, Complete, then extraction. All four rejoined the same lobby. This run used accelerated time and an invulnerable host. The subsequent visibility fix for AInfo components was verified in solo.
- [Rendered game](../../../Archive/Local/Integration/Phase2/Final/solo.log) with the [carried core](../../../Archive/Local/Integration/Phase2/Final/Carrier.png), [bonus](../../../Archive/Local/Integration/Phase2/Final/Fight.png) and [shuttle](../../../Archive/Local/Integration/Phase2/Final/Shuttle.png). The [offline game mix](../../../Archive/Local/Integration/Phase2/Final/solo/Saved/Audio/Mixer-25848-87A8BF9E41977C019C77698E50068193.wav) ran 120.149 seconds at 48 kHz stereo. Peak -8.38 dBFS, RMS -26.25 dBFS and zero full-scale samples. This confirms output from the engine mixer. Hardware playback and subjective balance need a foreground playtest.
- Both [DreyEditor](../../../Archive/Local/Integration/Phase2/DreyEditor.log) and [Drey](../../../Archive/Local/Integration/Phase2/Drey.log) Win64 Development builds passed. Engine Fab plugin metadata warning persists. The shuttle and some terrain remain blockouts. No full run at normal difficulty, packaged Windows distribution, separate PCs or Steam test yet.
