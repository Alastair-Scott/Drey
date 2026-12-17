# Blackpine encounters

**Blackpine pacing, 15 December 2026.** The [server director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) handles Hollow through the final pad wave. [Encounter data](encounters.json) is the offline layout reference. The runtime uses centimetre constants compiled into the director. Keep the two in sync. All positions are ground targets in Unreal metres, +X east and +Y south. Multiply by 100 for cm, project onto navigable ground and add the appropriate capsule half-height. Preserve the [starts and six objective markers](README.md).

## Make flight familiar, then break the pattern

- **Pod Hollow.** Start four permanent `ADreySquirrel` actors foraging at X 9 to 10, spread across Y -7 to +8 ahead of the four starts. Each flees independently within 5 m. Follow the four start and retreat pairs in `hollow.pairs`. Keep them harmless even if chased. No score or threat cue.
- **70 m from the clearing centre.** Stage one ordinary-looking `ADreyNibbler` on each occupied trail by this point. Let it forage, head down, just right of the path. Preload early enough to avoid popping into view. This is a new subject, independent of the four at the pods.
- **78 m.** The first eligible player crossing the warning line towards the mill makes the squirrel stop, look directly back and hold its ground. Position it 28 m farther up the path and 1.6 m to the right. At 5 m/s the leader is still about 4 m short when it attacks. Keep the subject still through the change. No camera lock.
- **Afterwards.** Each witnessed trail can release three small packs after the first attack. The first sustained wave starts at the mill. The optional harmless runner at the east bridge exit is unused.

| Trail | Stage centre | Warning centre and forward yaw | Squirrel feet | Yard entry and forward yaw |
| --- | --- | --- | --- | --- |
| Ridge | 30.83, -60.54, 6.94 | 37.68, -64.34, 7.81 at -26.565 degrees | 63.29, -75.36, 10.81 | 254.22, -51.74, 6 at 60.75 degrees |
| Creek | 63.75, 28.13, -3.90 | 70.75, 31.98, -4.33 at 28.855 degrees | 94.46, 46.88, -5.83 | 262.19, -27.45, 6 at -67.17 degrees |

At 10 Hz the server checks a corridor 7 m either side of each gate, 5.5 m vertical tolerance around the gate elevation. The subject spawns when an eligible pawn enters from 16 m before the gate. From the gate to 24 m beyond, check the player view direction and visibility trace. Keep trying while the player is in that stretch. Looking away for the entire stretch can skip the reveal.

| Relative time | Picture and gameplay | Local sound |
| --- | --- | --- |
| 0.00 s | Feet plant. Head rises. Face the approaching group. | Cut ordinary chitter, leave a pause against wind and water. |
| +1.40 s | Begin visible change in place. | First crack. Distorted chitter at +2.40 s. Restore ambience from +4.40 s. |
| +4.80 s | Finish the change and release the first lunge. Damage can only follow contact. | Attack sound on launch. No global music sting. |

Audio and art should use the same time origin. The two rigs have different topology. Keep the feet and actor identity stable across the visual transition. BeginTurn starts the replicated phase on the server. Stare lasts 1.40 s, the change lasts 3.40 s, the attack lasts 0.72 s. See the [shared contract](../Archive/FirstEncounter.md).

## Packs after each turn

The [director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) checks each trail separately. A witnessed turn arms its first pack after 6 to 7.5 seconds. Later packs wait 5 to 7 seconds after the last release. A leader can trigger a site from 11 m before its centre to 16 m beyond. Skipped sites expire. Starting the shared mill wave ends both pack schedules.

Each site stages two foragers on the path and one in a shrub picked from the forest layout. They turn together when seen within 28.5 m or when the leader reaches 4.5 m before the centre. Reinforcements follow 2.6 s later. Count the staged animals against the pack roll.

Solo rolls are 3 to 5, 5 to 8 and 4 to 7 Nibblers. Each extra living player within 28 m adds two. Surviving swarm members within 60 m count against a reinforcement limit of six plus twice the player count. The staged animals always turn, even if survivors fill that limit. The third group also tries to place one Springheel when there is room for reinforcements.

The director looks along the [trail bends](../../Tools/Blackpine/valley.py) from the leader's progress. It tries the verges 17 to 31 m ahead, then the track 44.5 to 55.5 m ahead. After projection onto navigation and ground it rejects points less than 8 m forward of the lead plane. Within 42 m of any living player it checks concealment against the entire crew at 53 cm for Nibblers and 100 cm for a Springheel. Beyond that distance the fog and the 38.5 m torch limit provide the visual margin. Actual visibility depends on local lighting and fog settings. If no spawn succeeds, retry after 0.65 s while eligible. There is no rear fallback.

### Host checks

Start a fresh mission for each route. Run each command in order, facing forward. Let the turn play, wait at least eight seconds between positions and clear each pack to test the full budget. Repeat with a second player about 15 m behind, then try both branches at once.

| Stage | Ridge | Creek |
| --- | --- | --- |
| Reveal | `Drey.PlaceCrew 0 3800 -6450 890 3 -26.565` | `Drey.PlaceCrew 0 7110 3218 -320 -6 28.855` |
| First | `Drey.PlaceCrew 0 8700 -8900 1490 2 -33` | `Drey.PlaceCrew 0 11400 4920 -490 -4 8` |
| Second | `Drey.PlaceCrew 0 13400 -12600 2050 0 -11` | `Drey.PlaceCrew 0 15800 4810 -437 0 -9` |
| Springheel | `Drey.PlaceCrew 0 19200 -12940 2110 -5 0` | `Drey.PlaceCrew 0 20400 3890 -315 -2 -21` |

Each host pack line includes `front` and `rear` from actual spawn positions relative to the lead plane along the site's forward direction. Expect `rear=0` and `front + rear = released + springheel`. These counts cover reinforcements only. Look for three separate visible turn lines for the staged animals. Watch the approach separately for pop-in, especially with the torch on, and for the Springheel's subsequent flanking movement.

Offline checks matched all bend coordinates to the generated map routes. Random forward samples across the six sites stayed ahead of the lead plane and outside the mill yard. This check excludes UE navigation projection, cover and actual AI movement.

## Split squad and one mill wave

1. Track one reveal per branch per mission run. First eligible arrival claims the branch before any cue is sent. A party together sees one subject. A split party can see one on each occupied trail at different times. Never start both from one crossing. A player who already witnessed a turn cannot trigger a second by backtracking.
2. Only mark nearby players with a view as witnesses. A late arrival on the unused branch can still trigger its own warning before the core is taken, even during the mill fight. Players joining an active reveal see its current phase. A spent branch stays spent. A late follower on that same branch can miss the reveal. Keep the warning local so a fight at the mill cannot mask it on the other trail.
3. Both routes feed **one mission-wide mill event**. First entry into the yard box (244, -56, 3) to (294, -20, 10) starts a 12 s window. Trigger when the whole living crew is inside, someone uses a relay or the window expires. Disconnects, respawns and joins affect the current count but never reset the deadline.
4. Require someone in the yard or a relay activation to start. If everyone leaves, retain the original deadline and resume on return. Claim the single event before scheduling the 1.5 s rustle from the log stacks. Issue one roster for the entire crew, even on simultaneous crossings, re-entry, reconnect or simultaneous respawns. Freeze the size at warning start. Only a fresh mission resets it.
5. Either switch starts the [relay countdown](../Campaigns/Blackpine/Spillway.md). A timeout resets both switches without replaying the mill wave. Linking them starts the 60 s bridge descent. Reinforcements come from the yard, ridge and creek. The climb, lab and archive stay locked until the host opens the crossing.

Within 72 m of the yard centre, stage four animals at the yardTurns positions, two on each approach. They turn on sight within 28.5 m, at 11 m regardless of facing or when the yard wave starts. They count against the opening roster. Unused trail groups retire at the mill.

The two reference points inside the yard are 362 m and 309 m along the paths. Runtime uses the box, which can trigger slightly earlier. At 5 m/s from the clearing centre the creek reaches the yard at 61.8 s and ridge at 72.4 s. The 12 s window covers the 10.6 s difference with 1.4 s spare. Delays in combat can exceed it. No player needs to wait at a trigger to release the others.

## Wave sheet

See [heavy attacks and co-op checks](HeavyAttacks.md) for action timing, damage and interruption rules.

The four budgets in each cell are for one, two, three and four living players. A budget limits releases across the event. A cap limits concurrent nearby hostile Nibblers when the server admits the next group. Before the pad, the first heavy is due when its event starts. Additional specials list their required crew size and event-relative time. Directions and world positions are in [encounters.json](encounters.json).

| Event and trigger | Nibbler budget | Nearby cap | Pulses | Specials |
| --- | --- | --- | --- | --- |
| Mill, 1.5 s after the stack warning | 6 / 10 / 14 / 18 | 6 / 10 / 14 / 18 | 4 | None |
| Bridge 1, linked +6 s | 8 / 14 / 20 / 26 | 6 / 10 / 14 / 18 | 16 | Springheel |
| Bridge 2, linked +24 s | 10 / 18 / 26 / 34 | 6 / 11 / 16 / 21 | 16 | Springheel with 2+ at +4 s |
| Bridge 3, linked +42 s | 12 / 22 / 32 / 42 | 7 / 12 / 17 / 22 | 17 | Springheel, then another with 4 at +7 s |
| Climb, bridge open and east-bank bend | 10 / 18 / 26 / 34 | 7 / 12 / 17 / 22 | 11 | Gallnut |
| Lab, bridge open and Station 09 approach | 8 / 14 / 20 / 26 | 6 / 10 / 14 / 18 | 10 | Bulwark, then Springheel with 3+ at +7 s |
| Escape, core taken and service door | 12 / 22 / 32 / 42 | 8 / 14 / 20 / 26 | 13 | Springheel, then Gallnut with 2+ at +7 s |
| Hold, dock +2 s | 14 / 28 / 42 / 56 | 8 / 16 / 24 / 32 | Variable | Keep the south gap clear. Roar at +24 s |
| Breach, dock +30 s | 24 / 48 / 72 / 96 | 10 / 20 / 30 / 40 | Variable | Matriarch charges from the south with an escort |
| Siege, dock +78 s | 35 / 70 / 105 / 140 | 10 / 21 / 32 / 42 | Variable | Full perimeter |
| Last, dock +134 s | 33 / 66 / 99 / 132 | 11 / 22 / 33 / 44 | Variable | Full perimeter during the hold and while the Matriarch lives afterwards |

### Release rules

- Each event fixes its roster at activation. Caps and pack sizes use the smaller of that crew size and the current living squad. Survivors within 90 m consume nearby slots. At the first pulse of each event, remove ordinary wave enemies more than 110 m from everyone. The global wave limit is 44 Nibblers.
- The mill releases every 1.5 s. The bridge, climb, lab and escape release every second. Each pulse admits at most 2 / 3 / 4 / 5 Nibblers. Up to one special per living player can be active before the pad. Retry blocked special orders for up to three pulses. Each wave ends when its budget, time or location limit is reached. Docking ends the previous schedule.
- Keep new arrivals at least 10 m away, 14 m for specials. Within 28 m require cover or a position outside every living player's forward cone. Exposed mill Nibblers can appear from 20 m. Blocked sites can reduce actual counts.

### Freight Pad

- The first pack starts at +2 s. The server draws each subsequent interval in whole seconds. Most are 4 to 8 s. The chance of a 9 to 20 s interval is 30%, 25%, 20% or 15% for one through four living pilots, subject to the phase roster. Leave four seconds clear before the Matriarch. Her entrance counts as a pack. Neither later phase boundary resets the timer. If full or blocked, retry in one second until there is room. Never bank missed waves.
- Pick a random bearing on a 35.5 m radius, at least 60 degrees away from the previous approach. Reserve the south gap until the charge. Check the route to the centre, floor, navigation and player clearance before admitting a group. The sixteen padRing points in the layout file sample the continuous ring for geometry checks.
- Each ordinary pack rolls two to three Nibblers per pilot within the budget and live caps. Starting with the first pack of each phase, request 1 / 1 / 2 / 3 specials every 4 / 3 / 2 / 1 packs. Allow 2 / 4 / 6 / 8 active ordinary specials. Every fourth pack starting with the first can include a Bulwark if none is active, with Gallnuts in the remaining slots. Other packs mix Springheels and Gallnuts.
- At +30 s the Matriarch replaces the ordinary pack. She brings 2 / 4 / 6 / 8 Nibblers and 1 / 1 / 2 / 2 Springheels. Hold back special slots during the opening and use the increased breach cap for the Nibblers. Try wider flanks if the squad covers her entrance. The escort respects placement and population limits. The boss has a separate slot and shifts 11 m inward if a player camps within 8 m of her marker. Reveal the bonus only on spawn.
- The core unlocks at +180 s. Retrieve it from the beacon before boarding. If the Matriarch is still active, ordinary packs keep the last wave's cadence and live caps without a cumulative budget. Brood volleys keep their own limits. New releases stop when both the timer has expired and the Matriarch has withdrawn, or immediately on extraction or a wipe.

### Matriarch Brood

The [Matriarch](../../Source/Drey/DreyHeavy.cpp) picks a visible target 7 to 26 m away, tracks that player and asks the director for capacity at wind-up. A full volley is 2 / 3 / 4 / 5 mutants. A single free slot permits one, zero suppresses the action. Launches start at +1.60 s and repeat every 0.18 s through +2.32 s at most. The action ends at +3.10 s. The 13 s cooldown starts at wind-up.

- Brood can add 4 / 6 / 8 / 10 live Nibblers on top of the ordinary wave caps. Each living or airborne brood member uses one of those slots until killed or retired. Ordinary packs keep their full allowance.
- Each index makes one server request. Recheck the mission outcome, bonus, living crew and brood allowance. Launches count towards total releases. Nearby counts and peaks track ordinary waves separately. A blocked arc or expired slot is skipped permanently.
- Launch from the supplied mouth, measured 501 cm forward and 415 cm above the feet. Try six points per lane. Require walkable static ground near the navmesh, more than 115 cm from living players, a clear landing capsule and a swept arc. Each launch uses the current runner velocity and estimated flight time. Radial speed changes landing distance and sideways speed shifts the fan around the Matriarch.
- Each [Nibbler](../../Source/Drey/DreyNibbler.cpp) is a real, vulnerable mutant. Replicated Chase with IsBroodAirborne true drives its flight pose and launch audio. Pawn collisions and pursuit resume on landing. The first attack can start 0.35 s later. A lost flight expires after four seconds.

**Original fixed fan, 13 December 2026.** Offline arithmetic covered 100,275 clear, flat-ground trajectories across 1 to 5 animals, ranges of 7 to 26 m and seven mouth heights. At 501 / 415 cm, predicted flight time to the clearance point is 1.18 to 1.30 s under 980 cm/s^2 gravity. Across the sample, minimum spacing between primary landing points was 165 cm and minimum distance to the original target was 120 cm. Capacity arithmetic covered 1 to 4 crew, 0 to 44 live wave actors and 0 to 46 nearby threats. These calculations exclude level geometry, alternative landings and character movement simulation. Combined build and Unreal verification are with integration.

### Integration checks

1. Use the [host positions](README.md#host-checks) for solo, a 2+2 split and four together. Activate either relay first, allow it to expire and retry in reverse order. Hold the yard for 60 s after linking the relays, then stay at the climb, lab and exit gates for 11, 10 and 13 s respectively. Check that a late join, return, drop or repeated reset never creates another roster. A short teleport script may bypass the relay response.
2. For a no-fire load test use four living, invulnerable players on the pad with distinct positions around (620, 65, 7.12). Keep the entrances open. Check the host log for `pad pack` lines with time, yaw, number of arrivals, nearby population and next delay. Check the entry line for one escort. With no earlier survivors, the opening phase can reach 32 before the Matriarch. Check for up to 40 ordinary Nibblers at Breach and 44 during Last, plus up to ten brood. The last solo phase allows eleven plus four brood. Check frame time, AI movement and client replication at peak.
3. Repeat with active clearing. Verify releases resume from changing directions after kills, with no burst over three Nibblers per living pilot per pad pack. Check any exposed arrivals and whether 200+ actual four-player releases are sustainable. Camp a flank, down a player, split the team and rejoin. Compare proximity and spawn coverage with all four on the pad.
4. Verify one boss, with the bonus hidden before arrival and optional afterwards. Board with the core during the fight, then repeat after repelling her. Check that an early retreat preserves the 180-second hold and a late retreat stops further releases. Try a separate early wipe. Time an unassisted session at normal speed. Scripted placement and invulnerability only establish scheduling and load.
5. With one and four players, keep a target in sight at 7 m then 26 m. Match each server log entry for `Blackpine: brood launch` to a distinct actor on host and peer. Check one launch sound, a visible arc and no pursuit or bite until touchdown. Match `Blackpine: brood landed` by actor name. Kill one in flight and confirm it cannot land or score twice.
6. Repeat beside cover, with a full swarm, on a player death and across dock +180 s. Check skipped lanes with LogTemp Verbose (`no safe brood arc`). Verify launches can straddle ship arrival. No delayed retries after a blocked launch. Investigate any `brood flight expired` line.

**15 December verification.** A listen host and three local clients filled the opening cap of 32. The Matriarch charged in at +30.05 s with eight Nibblers and two Springheels, bringing the nearby Nibbler count to 40. Across the session, packs approached from all eight compass sectors. The three clients left during the siege. The host continued with solo limits. A separate solo run camping the south marker still received two Nibblers and one Springheel at +30 s and reached boarding. That run recorded gaps from 4 to 20 seconds. Offline geometry checks passed at all sixteen sample points.

These tests used scripted positions, invulnerability, accelerated time and periodic removal of Nibblers to free up slots. Normal-speed combat difficulty still needs a playtest.

## Creature scale and clearance

The four Hollow squirrels stay harmless at 1.0 scale. The trail and yard subjects start at that size and can mutate. The [shared Nibbler code](../../Source/Drey/DreyNibbler.cpp) controls the change to 1.05 scale. The director still requests already-mutated Nibblers for unstaged reinforcements.

| Actor | Radius (cm) | Half-height (cm) | Concealment target above authored feet (cm) |
| --- | ---: | ---: | ---: |
| Squirrel and pre-turn Nibbler | 18 | 24 | Staged directly |
| Mutant Nibbler | 18.9 | 25.2 | 53 |
| Springheel | 37.4 | 45.1 | 100 |
| Gallnut | 54 | 96.75 | 200 |
| Bulwark | 79.95 | 95.94 | 200 |
| Matriarch | 245 | 327.25 | Reserved entry at +30 s |

The cover ray aims just above each capsule after spawn lift. Limbs and tails can still be visible. [Clearance inputs](../../Tools/Blackpine/clearance.py) are shared by the offline and editor checks. The editor check now covers all primary and secondary special orders and the alternate Matriarch position. It has not run with these sizes. Earlier editor results used smaller heavies.

Run from the project root with the verified [geometry inputs](README.md) present in Saved/Blackpine. This check opens Blender in background and reads the generated FBX files and scene.json. It writes only Saved/Blackpine/encounter-check.json.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Blackpine/check_encounters.py
```

- [Blender results](../../Archive/Local/Blackpine/encounter-check.json) and [run log](../../Archive/Local/Blackpine/SizeCheck-20261213-121452-064.log) cover 265 floor probes, 30 static camera rays, and 172 capsule checks. Those checks comprise 44 Hollow positions, four turn poses, 29 projected swarm points, 18 special orders including the alternate boss spawn, 25 positions down the south lane and 52 Station doorway positions. The script samples capsule axes at intervals of at most 2 cm against the original collision FBXs and nearby original firs. It excludes later editor collision proxies, animated silhouettes, player and enemy bodies, fog and actual movement.
- Check the rear climb Nibbler at (367, -35, 7) in game. The floor is 2.71 cm above its authored feet and the initial lift is 2 cm. Spawn collision handling may adjust the actor. Also watch the Station service door at (550, -150.5, 36) and the Matriarch crossing (620, 96, 7). At the exact seams a low-side ray left 3 cm and 5 cm overlaps respectively. Using the adjacent 7 cm and 9 cm higher surfaces cleared the capsules. Both rises are below the 44 cm step limit. Check motion on the server and observe both arms of the Matriarch. Her standing width is about 9.59 m while her capsule diameter is 4.9 m.
- At a constant 5 m/s the opening warning plus travel predicts a first release at 63.3 s for solo creek, 73.9 s for four on ridge or a 2+2 split, and 75.3 s for two if ridge starts 35 s late. These estimates exclude combat and sprinting. The new rear points sit on swept paths. They have not had a separate Unreal spawn clearance pass.
- **Master** owns server authority, replicated phase timestamps, movement, hostility, damage, objective state and combined builds. **Mission** owns placement, scheduling and navigation. Runtime verification belongs to master. **Art** supplies idle, flee, watch, transition and attack clips. **Audio** supplies spatial cues and listener-local mix changes. See [Phase 1 playtest evidence](../Archive/FirstEncounter.md) and the [current editor checks and host commands](README.md).
