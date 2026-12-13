# Blackpine encounters

**Spillway pacing, 13 December 2026.** The [server director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) handles Hollow through the final pad wave. [Encounter data](encounters.json) is the offline layout reference. The runtime uses centimetre constants compiled into the director. Keep the two in sync. All positions are ground targets in Unreal metres, +X east and +Y south. Multiply by 100 for cm, project onto navigable ground and add the appropriate capsule half-height. Preserve the [starts and six objective markers](README.md).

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

Audio and art should use the same time origin. The two rigs have different topology. Keep the feet and actor identity stable across the visual transition. BeginTurn starts the replicated phase on the server. Stare lasts 1.40 s, the change lasts 3.40 s, the attack lasts 0.72 s. See the [shared contract](../Integration/Phase1.md).

## Packs after each turn

The [director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) checks each trail separately. A witnessed turn arms its first pack after 6 to 7.5 seconds. Later packs wait 5 to 7 seconds after the last release. A leader can trigger a site from 6 m before its centre to 16 m beyond. Skipped sites expire. Starting the shared mill wave ends both pack schedules.

Solo rolls are 3 to 5, 5 to 8 and 4 to 7 Nibblers. Each extra living player within 28 m adds two. The local cap is six plus twice that player count, less surviving swarm members within 60 m of the site. The third group also tries to place one Springheel when the Nibbler budget is positive.

The director looks along the [trail bends](../../Tools/Blackpine/valley.py) from the leader's progress. It tries the verges 17 to 31 m ahead, then the track 44.5 to 55.5 m ahead. After projection onto navigation and ground it rejects points less than 8 m forward of the lead plane. Within 42 m of any living player it checks concealment against the entire crew at 53 cm for Nibblers and 100 cm for a Springheel. Beyond that distance the fog and the 38.5 m torch limit provide the visual margin. Actual visibility depends on local lighting and fog settings. If no spawn succeeds, retry after 0.65 s while eligible. There is no rear fallback.

### Host checks

Start a fresh mission for each route. Run each command in order, facing forward. Let the turn play, wait at least eight seconds between positions and clear each pack to test the full budget. Repeat with a second player about 15 m behind, then try both branches at once.

| Stage | Ridge | Creek |
| --- | --- | --- |
| Reveal | `Drey.PlaceCrew 0 3800 -6450 890 3 -26.565` | `Drey.PlaceCrew 0 7110 3218 -320 -6 28.855` |
| First | `Drey.PlaceCrew 0 8700 -8900 1490 2 -33` | `Drey.PlaceCrew 0 11400 4920 -490 -4 8` |
| Second | `Drey.PlaceCrew 0 13400 -12600 2050 0 -11` | `Drey.PlaceCrew 0 15800 4810 -437 0 -9` |
| Springheel | `Drey.PlaceCrew 0 19200 -12940 2110 -5 0` | `Drey.PlaceCrew 0 20400 3890 -315 -2 -21` |

Each host pack line includes `front` and `rear` from actual spawn positions relative to the lead plane along the site's forward direction. Expect `rear=0` and `front + rear = released + springheel`. The counts describe initial placement. Watch the approach separately for pop-in, especially with the torch on, and for the Springheel's subsequent flanking movement.

Offline checks matched all bend coordinates to the generated map routes. Random forward samples across the six sites stayed ahead of the lead plane and outside the mill yard. This check excludes UE navigation projection, cover and actual AI movement.

## Split squad and one mill wave

1. Track one reveal per branch per mission run. First eligible arrival claims the branch before any cue is sent. A party together sees one subject. A split party can see one on each occupied trail at different times. Never start both from one crossing. A player who already witnessed a turn cannot trigger a second by backtracking.
2. Only mark nearby players with a view as witnesses. A late arrival on the unused branch can still trigger its own warning before the core is taken, even during the mill fight. Players joining an active reveal see its current phase. A spent branch stays spent. A late follower on that same branch can miss the reveal. Keep the warning local so a fight at the mill cannot mask it on the other trail.
3. Both routes feed **one mission-wide mill event**. First entry into the yard box (244, -56, 3) to (294, -20, 10) starts a 12 s window. Trigger when the whole living crew is inside, someone uses a relay or the window expires. Disconnects, respawns and joins affect the current count but never reset the deadline.
4. Require someone in the yard or a relay activation to start. If everyone leaves, retain the original deadline and resume on return. Claim the single event before scheduling the 1.5 s rustle from the log stacks. Issue one roster for the entire crew, even on simultaneous crossings, re-entry, reconnect or simultaneous respawns. Freeze the size at warning start. Only a fresh mission resets it.
5. Either switch starts the [relay countdown](../Integration/Spillway.md). A timeout resets both switches without replaying the mill wave. Linking them starts the 60 s bridge descent. Reinforcements come from the yard, ridge and creek. The climb, lab and archive stay locked until the host opens the crossing.

The two reference points inside the yard are 362 m and 309 m along the paths. Runtime uses the box, which can trigger slightly earlier. At 5 m/s from the clearing centre the creek reaches the yard at 61.8 s and ridge at 72.4 s. The 12 s window covers the 10.6 s difference with 1.4 s spare. Delays in combat can exceed it. No player needs to wait at a trigger to release the others.

## Wave sheet

See [heavy attacks and co-op checks](HeavyAttacks.md) for action timing, damage and interruption rules.

The four budgets in each cell are for one, two, three and four living players. A budget limits releases across the event. A cap limits concurrent nearby hostile Nibblers when the server admits the next group. The first heavy is due when its event starts. Additional specials list their required crew size and event-relative time. Directions and world positions are in [encounters.json](encounters.json).

| Event and trigger | Nibbler budget | Nearby cap | Pulses | Specials |
| --- | --- | --- | --- | --- |
| Mill, 1.5 s after the stack warning | 6 / 10 / 14 / 18 | 6 / 10 / 14 / 18 | 4 | None |
| Bridge 1, linked +6 s | 8 / 14 / 20 / 26 | 6 / 10 / 14 / 18 | 16 | Springheel |
| Bridge 2, linked +24 s | 10 / 18 / 26 / 34 | 6 / 11 / 16 / 21 | 16 | Springheel with 2+ at +4 s |
| Bridge 3, linked +42 s | 12 / 22 / 32 / 42 | 7 / 12 / 17 / 22 | 17 | Springheel, then another with 4 at +7 s |
| Climb, bridge open and east-bank bend | 10 / 18 / 26 / 34 | 7 / 12 / 17 / 22 | 11 | Gallnut |
| Lab, bridge open and Station 09 approach | 8 / 14 / 20 / 26 | 6 / 10 / 14 / 18 | 10 | Bulwark, then Springheel with 3+ at +7 s |
| Escape, core taken and service door | 12 / 22 / 32 / 42 | 8 / 14 / 20 / 26 | 13 | Springheel, then Gallnut with 2+ at +7 s |
| Hold 1, dock +4 s | 12 / 26 / 42 / 56 | 8 / 16 / 24 / 32 | 21 | Gallnut west, Springheel east with 2+ at +7 s, Bulwark west with 4 at +14 s |
| Hold 2, dock +27 s | 16 / 32 / 50 / 68 | 9 / 18 / 27 / 36 | 21 | Springheel east, Gallnut north with 2+ at +7 s, Springheel east with 4 at +14 s |
| Breach, dock +50 s | 14 / 30 / 46 / 64 | 10 / 20 / 30 / 40 | 21 | Matriarch south, Springheel north with 3+ at +7 s, Gallnut west with 4 at +14 s |
| Last, dock +73 s | 14 / 30 / 46 / 60 | 10 / 22 / 33 / 44 | 14 | Springheel east with 2+, Gallnut west with 3+ at +7 s |

### Test budget

| Crew | Through service exit | Pad only | Wave Nibblers | Specials including Matriarch | Peak nearby target |
| --- | --- | --- | --- | --- | --- |
| 1 | 66 | 56 | 122 | 8 | 10 |
| 2 | 118 | 118 | 236 | 13 | 22 |
| 3 | 170 | 184 | 354 | 16 | 33 |
| 4 | 222 | 248 | 470 | 20 | 44 |

These totals cover scheduled flank releases. Add up to two trail turns and any successful [Matriarch launches](#matriarch-brood). Harmless foragers never count. These are maximum opportunities with stable crew size, prompt kills, open spawn points and enough time in each area. Four players can see hundreds of enemies without keeping hundreds of actors alive. A four-player group must clear roughly 2.9 Nibblers per second over the 86 s from the first pad release to boarding to kill the entire pad roster. Reaching the peak is easiest when players hold fire. Highest total and highest concurrency are separate tests.

### Release rules

- The mill warning is a single multicast from (260, -54, 6.5). Mill pulses are 1.5 s apart. All other pulses are one server second apart. Each pulse unlocks a cumulative fraction of its roster rounded up. A pulse can release at most 2 / 3 / 4 / 5 new Nibblers, one per safe point. A hitch skips old pulses. Missed releases can use later free slots within the same event. The last scheduled pad pulse is +86 s. A living Matriarch can still release brood until the +90 s cutoff.
- Each event freezes its budget at activation. For caps, burst size and specials, use the smaller of that crew size and the current living squad. Survivors within 90 m of any living player, including hostile trail subjects, use nearby slots. Distant squad members still contribute to scaling. If a player falls, current enemies remain and new admissions slow. The server permits at most 44 live wave Nibblers and four ordinary specials across the map, plus the trail subjects and a reserved boss. On the first pulse of a new event, remove wave enemies more than 110 m from everyone without awarding kills. The four foragers, both reveals and Matriarch are exempt.
- Alternate the leading group every pulse and rotate points within each group. The mill interleaves log and turbine points. The climb and station also use rear approaches along the walking route. The service road also receives enemies from the lab. Pad flanks rotate west/east, east/north, west/north and east/west. The south gap is reserved.
- Reject points within 10 m of any player or beyond 82 m of everyone. Prefer places outside all living players' 120 degree forward cones or behind world geometry. Dynamic bodies do not count as cover. Exposed Nibbler points require 20 m at the mill or 28 m elsewhere. Keep 1.5 m from ordinary specials. The distant fallback can still be visible in open ground. The static camera and visibility tests are approximations of a player's view.
- Ordinary specials need over 14 m of clearance, 28 m if exposed, and a player within 83 m. Existing movement, attack windups and audio cues apply. Retry a blocked ordinary special for up to three scheduled pulses, then skip it. The live special allowance is one per living crew member, capped by the frozen roster size. At +50 s the Matriarch bypasses these limits. If a player camps within 8 m of her marker she shifts 11 m inward on the tested lane. Only failed requests retry. GameState reveals the bonus on actual spawn and credits the squad on death.
- For route gates use an 8 m horizontal radius. The most advanced eligible event wins, even on simultaneous crossings. End the opening yard wave if everyone moves more than 40 m from its centre. The bridge defence follows the mission clock through respawns, with the last scheduled pulse at +58 s. End a route wave beyond 90 m from its lead point. A dropped core cannot rearm the exit. Docking immediately suppresses upstream events. All remaining releases stop on a wipe, extraction or +90 s, regardless of boss status.

### Matriarch Brood

The [Matriarch](../../Source/Drey/DreyHeavy.cpp) picks a visible target 7 to 26 m away, fixes the aim at their feet and asks the director for capacity at wind-up. A full volley is 2 / 3 / 4 / 5 mutants. A single free slot permits one, zero suppresses the action. Launches start at +1.60 s and repeat every 0.18 s through +2.32 s at most. The action ends at +3.10 s. The 13 s cooldown starts at wind-up.

- Hold 2 leaves one nearby slot open, so ordinary releases stop at 8 / 17 / 26 / 35. The increase at Breach then accommodates a full first volley on a clear pad. While the boss bonus is active, ordinary pulses leave room for a volley. Killing the boss returns that room on the next eligible pulse. Survivors can reduce later volleys.
- Each index makes one server request. Recheck the mission clock, bonus, living crew, nearby and global allowances. A successful launch counts immediately towards both live limits, peak and total releases. It leaves the scheduled flank budget intact. A blocked arc or expired slot is skipped permanently.
- Launch from the supplied mouth, measured 501 cm forward and 415 cm above the feet. Try six points per lane. Require walkable static ground near the navmesh, more than 115 cm from living players, a clear landing capsule and a swept arc. The fan stays aimed at the original position if the target moves.
- Each [Nibbler](../../Source/Drey/DreyNibbler.cpp) is a real, vulnerable mutant. Replicated Chase with IsBroodAirborne true drives its flight pose and launch audio. Pawn collisions and pursuit resume on landing. The first attack can start 0.35 s later. A lost flight expires after four seconds.

**Handoff, 13 December 2026.** Offline arithmetic covered 100,275 clear, flat-ground trajectories across 1 to 5 animals, ranges of 7 to 26 m and seven mouth heights. At 501 / 415 cm, predicted flight time to the clearance point is 1.18 to 1.30 s under 980 cm/s^2 gravity. Across the sample, minimum spacing between primary landing points was 165 cm and minimum distance to the original target was 120 cm. Capacity arithmetic covered 1 to 4 crew, 0 to 44 live wave actors and 0 to 46 nearby threats. These calculations exclude level geometry, alternative landings and character movement simulation. Combined build and Unreal verification are with integration.

### Integration checks

1. Use the [host positions](README.md#host-checks) for solo, a 2+2 split and four together. Activate either relay first, allow it to expire and retry in reverse order. Hold the yard for 60 s after linking the relays, then stay at the climb, lab and exit gates for 11, 10 and 13 s respectively. Check that a late join, return, drop or repeated reset never creates another roster. A short teleport script may bypass the relay response.
2. For a no-fire load test use four living, invulnerable players on the pad with distinct positions around (620, 65, 7.12). Keep the entrances open. Check host log fields `nearby`, `peak`, `total`, `specials` and `t` in `Blackpine:` release lines. Peak is sampled after each pulse and successful mouth release. Total includes brood and excludes reveals and heavies. With no earlier survivors and free sites, aim for 32 at +15 s and 35 at +27 s. Reaching 40 at Breach and 44 during Last depends on actual volleys or killing the boss. Solo should stop at ten. Check frame time, AI movement and client replication at peak.
3. Repeat with active clearing. Verify releases resume from changing directions after kills, with no burst over five per pulse. Check any exposed arrivals and whether 200+ actual four-player releases are sustainable. Camp a flank, down a player, split the team and rejoin. Compare proximity and spawn coverage with all four on the pad.
4. Verify one boss, with the bonus hidden before arrival and optional afterwards. Check both boarding outcomes, no spawns after the cutoff, and a separate early wipe. Time an unassisted session at normal speed. Scripted placement and invulnerability only establish scheduling and load.
5. With one and four players, keep a target in sight at 7 m then 26 m. Match each server log entry for `Blackpine: brood launch` to a distinct actor on host and peer. Check one launch sound, a visible arc and no pursuit or bite until touchdown. Match `Blackpine: brood landed` by actor name. Kill one in flight and confirm it cannot land or score twice.
6. Repeat beside cover, with a full swarm, on a player death and across dock +90 s. Check skipped lanes with LogTemp Verbose (`no safe brood arc`). No delayed retries or new releases after the cutoff. Investigate any `brood flight expired` line.

## Creature scale and clearance

The four Hollow squirrels and both pre-turn subjects use the original 1.0 scale. Only the two trail subjects can mutate. The [shared Nibbler code](../../Source/Drey/DreyNibbler.cpp) controls the change to 1.05 scale. The director still requests already-mutated Nibblers for every wave.

| Actor | Radius (cm) | Half-height (cm) | Concealment target above authored feet (cm) |
| --- | ---: | ---: | ---: |
| Squirrel and pre-turn Nibbler | 18 | 24 | Staged directly |
| Mutant Nibbler | 18.9 | 25.2 | 53 |
| Springheel | 37.4 | 45.1 | 100 |
| Gallnut | 54 | 96.75 | 200 |
| Bulwark | 79.95 | 95.94 | 200 |
| Matriarch | 245 | 327.25 | Reserved entry at +50 s |

The cover ray aims just above each capsule after spawn lift. Limbs and tails can still be visible. [Clearance inputs](../../Tools/Blackpine/clearance.py) are shared by the offline and editor checks. The editor check now covers all primary and secondary special orders and the alternate Matriarch position. It has not run with these sizes. Earlier editor results used smaller heavies.

Run from the project root with the verified [geometry inputs](README.md) present in Saved/Blackpine. This check opens Blender in background and reads the generated FBX files and scene.json. It writes only Saved/Blackpine/encounter-check.json.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Blackpine/check_encounters.py
```

- [Blender results](../../Saved/Blackpine/encounter-check.json) and [run log](../../Saved/Blackpine/SizeCheck-20261213-121452-064.log) cover 265 floor probes, 30 static camera rays, and 172 capsule checks. Those checks comprise 44 Hollow positions, four turn poses, 29 projected swarm points, 18 special orders including the alternate boss spawn, 25 positions down the south lane and 52 Station doorway positions. The script samples capsule axes at intervals of at most 2 cm against the original collision FBXs and nearby original firs. It excludes later editor collision proxies, animated silhouettes, player and enemy bodies, fog and actual movement.
- Check the rear climb Nibbler at (367, -35, 7) in game. The floor is 2.71 cm above its authored feet and the initial lift is 2 cm. Spawn collision handling may adjust the actor. Also watch the Station service door at (550, -150.5, 36) and the Matriarch crossing (620, 96, 7). At the exact seams a low-side ray left 3 cm and 5 cm overlaps respectively. Using the adjacent 7 cm and 9 cm higher surfaces cleared the capsules. Both rises are below the 44 cm step limit. Check motion on the server and observe both arms of the Matriarch. Her standing width is about 9.59 m while her capsule diameter is 4.9 m.
- At a constant 5 m/s the opening warning plus travel predicts a first release at 63.3 s for solo creek, 73.9 s for four on ridge or a 2+2 split, and 75.3 s for two if ridge starts 35 s late. These estimates exclude combat and sprinting. The new rear points sit on swept paths. They have not had a separate Unreal spawn clearance pass.
- **Master** owns server authority, replicated phase timestamps, movement, hostility, damage, objective state and combined builds. **Mission** owns placement, scheduling and navigation. Runtime verification belongs to master. **Art** supplies idle, flee, watch, transition and attack clips. **Audio** supplies spatial cues and listener-local mix changes. See [Phase 1 playtest evidence](../Integration/Phase1.md) and the [current editor checks and host commands](README.md).
