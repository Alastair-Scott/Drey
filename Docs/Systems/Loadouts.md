# Blackpine loadouts

Press **L** on the Orbital chart or in the bay. Click a role or press **1** through **4**. Changing role clears ready and updates the held prop. Only the Medic carries a small right-thigh pouch. The pilot still matches the assigned pod. Press **Esc** or **L** to return, then ready up. Roles can repeat. Every role can interact with every objective.

| Key | Role | In Blackpine |
| --- | --- | --- |
| 1 | Lead | Burst rifle. A tap completes three pulses. |
| 2 | Scout | Shotgun. A tight group of 13 pellets can hit several creatures together. |
| 3 | Heavy | Heavy MG. Holding fire increases the cadence over the first 0.65 seconds. |
| 4 | Medic | Pulse carbine and **Q** for a medkit. |

Left mouse fires and right mouse focuses. Rebind these actions in **Esc > Keybinds**. Camera shake controls visual recoil. Sprinting keeps its forward and strafe speed. Moving backwards, including diagonally, caps speed at a walk. The host resolves hits, deaths, Flight Log credit, healing and cooldowns. Visuals and audio run locally. One Scout blast can hit several creatures. Only the portion that hits a head gets the critical multiplier.

## Aim and kick

The host adds a small random offset to each shot. Focused spread is 0.12 degrees while standing or walking. Hip fire adds 0.70 degrees. Movement above walking speed adds up to 0.65 degrees, reaching 1.47 degrees for hip fire at full sprint. The crosshair gap shows relative accuracy. The Scout keeps its pellet pattern around the displaced centre.

Press **F** on the ground to kick one enemy in front. Face a Nibbler without aiming down. The kick sweeps at shin height after 0.15 seconds, deals 36 body damage and sends a killed Nibbler tumbling up and away in the direction you face. Larger enemies take the damage without knockback. It ignores wildlife, teammates and targets behind cover. Held fire resumes after 0.44 seconds. Kicks have a 0.8 second cooldown. A roll before contact cancels the hit. **T** toggles the torch. In Orbital, **F** still opens Friends.

In two solo Freight Pad takes, kicked Nibblers travelled [13.6 m](../../Archive/Local/Integration/KickFlight/Launch/game.log) and [14.8 m](../../Archive/Local/Integration/KickFlight/Follow/game.log) horizontally, including the landing and slide. Both kills counted once. See the [real-time and half-speed recording](../../Archive/Local/Integration/KickFlight/Drey-Kick-Knockback.mp4). For co-op verification, have a guest kick across open ground and check that the host sees the same launch direction. Local physics can produce different landing positions.

## Magazines and damage

Press **R** once to reload. Empty magazines reload automatically and reserves are unlimited. The ammo counter shows loaded rounds and capacity. White icons represent loaded rounds and outlines show spent rounds. Watch the bar beside the reticle for reload progress. A roll interrupts the action.

| Role | Capacity | Reload | Body damage |
| --- | ---: | --- | ---: |
| Lead | 30 | 1.8 s | 24 per pulse |
| Scout | 8 | 1.5 s for the first shell from empty, then 0.5 s each | Up to 180 |
| Heavy | 90 | 4.2 s, retains the halfway point after a roll until firing | 18 |
| Medic | 24 | 1.3 s | 20 every 0.12 s |

The Scout fan starts at the pilot's depth along the crosshair. Its outer radius is about 31 cm at 6 m. Each pellet deals full damage through 30 m from the suit. The centre contributes 36, four inner pellets contribute 18 each and eight outer pellets contribute 9 each. From 30 to 60 m, each pellet's damage drops linearly to five sixths of its starting value, then stays there to the 80 m limit. Spread determines how many pellets land. The host rounds the total per creature. Critical hits deal double damage, or 1.5 times against the Matriarch. The flight log excludes overkill.

Scout fires once every 0.78 s while loaded. A manual top-up waits for the remaining shot cooldown before adding a shell. Firing interrupts a top-up if a shell is available. Holding fire from empty waits 1.5 s for each new shot. Release fire to keep loading at 0.5 s per additional shell.

| Enemy | HP | Damage to players |
| --- | ---: | --- |
| Nibbler | 36 | 10 per bite |
| Springheel | 120 | 25 on landing |
| Gallnut | 180 | 15 on impact, then 5 per pool tick |
| Bulwark | 3,300 | 30 on contact, another 15 if carried into a wall |
| Matriarch | 25,000 per player at spawn | 35 swipe, 45 charge |

Players have 100 HP and 0.6 s protection after taking damage. After 10 seconds without damage they recover 5 HP per second. A carried wall collision is part of the same charge. Rolling breaks the carry. Squirrels in the clearing stay harmless.

## Matriarch timing

The ship arrives 180 seconds after docking. The Matriarch enters at 30 seconds. She withdraws at 40% of her initial 25,000 HP per pilot. A four-player squad must deal 60,000 damage to repel her. The optional bonus has no effect on the landing time.

On 16 December 2026, each role fired continuously from a full magazine in separate UE 5.9 sessions. Each rolled 10 times in the first 135 seconds. The recorded shot times include automatic reloads, interruptions and Heavy spin-up. The projection counts four head hits at 1.5 times damage followed by one body hit. It assumes all shots land, including every Scout pellet at full damage.

| Role | Shots in 135 s at 60 fps | Projected boss DPS |
| --- | ---: | ---: |
| [Lead](../../Archive/Local/Integration/FinalCombat/Sixty/Lead.log) | 639 | 159.1 |
| [Scout](../../Archive/Local/Integration/FinalCombat/Sixty/Scout.log) | 84 | 157.3 |
| [Heavy](../../Archive/Local/Integration/FinalCombat/Sixty/Heavy.log) | 956 | 178.5 |
| [Medic](../../Archive/Local/Integration/FinalCombat/Sixty/Medic.log) | 763 | 158.3 |

Combining the four shot timelines reached 60,000 damage after 92.73 seconds at both [30 fps](../../Archive/Local/Integration/FinalCombat/Cadence) and [60 fps](../../Archive/Local/Integration/FinalCombat/Sixty). That leaves about 57 seconds before the core unlocks. A live squad still needs to test the moving target. Range, partial pellet hits, different role mixes, missed shots and time spent on escorts can change the outcome.

The [solo encounter check](../../Archive/Local/Integration/FinalCombat/Keys/boot.log) verified the old controls reset while retaining an 89 degree field of view. The boot moved forward at contact, killed a lunging Nibbler, left a Springheel at 70% and ignored a passive animal and a hostile behind the suit. To repeat in play, try **F** facing a charging Nibbler, then hold fire while switching focus and sprint independently. Watch the crosshair gap and check the Flight Log after extraction.

## Medic and crew

While down, cycle living teammates with **Fire** and **Focus** (left and right mouse by default). Hold **Interact** (default **E**) beside a fallen teammate for 3 seconds to revive them. Any role can do this. They return with 25 HP, keep their remaining ammo and must wait 10 seconds for regeneration. A full wipe before docking returns the team to a checkpoint with full magazines. A full wipe after docking ends the mission.

The Medic HUD shows the selected injured teammate and their health. Face a living ally within 12 m with a clear line of sight. Inside 3 m a teammate can also be behind you. **Q** restores up to 60 HP, capped at 100. Only a successful heal starts the 18 second cooldown. Solo Medics can heal themselves. The kit does not revive a fallen player.

The [lobby](../Orbital/README.md) and mission use the same four 3D suits. Your slot assigns Ash in orange, Finch in green, Rook in yellow or Pip in white. The role selects the held prop and carry pose. The Medic also wears a small canvas pouch on the right thigh. Slots and roles persist through travel within a hosted session.

## Creature encounters

- Hollow Squirrels and the natural stage of the reveal keep the original coat. The four orange mutants use the [grey materials](../Assets/Coats.md). The Matriarch stays unchanged. With UE closed, run `python -B Tools/Creatures/GLBs/Coats/styles.py Original --apply` from the project root to restore the backed-up materials.
- After the reveal, both routes have three pack sites. Solo targets are 3 to 5, 5 to 8 and 4 to 7 Nibblers. Each additional nearby player adds two per group. The last group can include a Springheel. Two animals on the path turn alongside one in a nearby shrub. Reinforcements rush from the verges or beyond torch range. The server checks concealment against living players and stops adding reinforcements at eight nearby Nibblers solo plus two per nearby teammate. A skipped site never releases a backlog at the mill.
- Nibblers rush and bite. Springheels flank and cry twice. They predict movement at takeoff and commit to a leap from up to 20 m away. Gallnuts try to keep 18 to 32 m away and warn every 10 to 15 seconds with a clear shot. Each pool lasts six seconds independently of its caster. Bulwarks track during a 1.61 second warning, then steer up to 18 degrees per second until the last 4 m or first contact. They carry players straight ahead until blocked or interrupted. Rolling can escape the push.
- See [attack timings](../Blackpine/HeavyAttacks.md) and [combat audio](../Audio/README.md). The 28 new sounds use SFX. Shot effects use [Niagara](../Archive/CombatArt.md). Pools use [M_CombatGlow](../../Content/Effects/CreatureDeath/M_CombatGlow.uasset), a project material with instanced mesh support. The moving [surface film](../../Content/Effects/CreatureDeath/M_AcidFilm.uasset) uses the same normal map as Blackpine Creek. The [generator](../../Tools/Effects/build_combat_glow.py) uses the same Python commandlet as the [death effects](../Integration/README.md#creature-death-effects).

## Approach and death checks

- Nine scripted pack releases placed 17 enemies ahead on [Ridge](../../Archive/Local/Integration/Phase10/Ridge/solo.log), 18 on [Creek](../../Archive/Local/Integration/Phase10/Stream/solo.log) and 25 on [Ridge with a trailing teammate](../../Archive/Local/Integration/Phase10/Duo/host.log). These totals include the Springheels. The host recorded zero rear spawns. Existing enemies can still catch up or flank. The [Ridge mix](../../Archive/Local/Integration/Phase10/Profile-solo/Saved/Audio/Mixer-6184-DA7EE30F483CB73296A48FA41D2D581F.wav) captured approaching pawbeats over the rain and peaked at -12.18 dBFS.
- At Freight Pad a [Gallnut](../../Archive/Local/Integration/Phase10/ArtFinal/solo.log) warned from 25 m. Closing to 12.3 m made it retreat to 18.3 m. See the [cheek warning](../../Archive/Local/Integration/Phase10/ArtFinal/Cheeks.png), [projectile](../../Archive/Local/Integration/Phase10/ArtFinal/Glob.png) and [pool](../../Archive/Local/Integration/Phase10/ArtFinal/Pool.png).
- The [crowd test](../../Archive/Local/Integration/Phase10/StressFinal/solo.log) recorded 56 Nibbler deaths, six bodies still simulating and 48 retained in total. The Matriarch settled after 3.03 s. The count stayed at 48. Read [fallen creature limits](../Assets/FallenBrood.md) for the local simulation and late joins.

## Scout tuning check on 15 December 2026

In a staged solo game, [centred body shots](../../Archive/Local/Integration/ScoutBalance/Centred/solo.log) on a stationary Matriarch dealt 180 at 15 m, 165 at 45 m and 90 at 60, 62 and 79.9 m. At 80.1 and 81 m they missed. Across the 62 m Freight Pad deck, the centre and four inner pellets contribute 108 before falloff and 90 afterwards. The outer ring misses the body. A [different angle](../../Archive/Local/Integration/ScoutBalance/Limit/solo.log) gave 180 at 30 m and 101 at 60 and 62 m with a critical hit in each long shot.

Holding fire through an empty magazine produced shots at 14.6, 16.1 and 17.6 s. Releasing fire let the first shell load at 19.1 s and the remaining seven at 0.5 s intervals. A manual top-up after firing at 24.433 s finished at 25.713 s, including the 0.78 s cooldown.

## Magazine and encounter checks

UE 5.9 Win64 Development, 13 December 2026. The following links point to local test outputs under Archive/Local.

- [Lead](../../Archive/Local/Integration/Phase9/Lead/solo.log) finished a burst before honouring R, then reloaded in 1.8 seconds. [Scout](../../Archive/Local/Integration/Phase9/ScoutFinal/solo.log) loaded one shell in 0.5 seconds, fired during the next cycle, stopped refilling at five, then reached eight after another press. This earlier build still maintained cadence when empty. [Heavy](../../Archive/Local/Integration/Phase9/Heavy/solo.log) interrupted a 4.2 second reload after halfway with a roll and resumed for 2.1 seconds. [Medic](../../Archive/Local/Integration/Phase9/Medic/solo.log) restored 24 rounds after 1.3 seconds. All four automatically reloaded at zero.
- The [host](../../Archive/Local/Integration/Phase9/Network/host.log) and [client](../../Archive/Local/Integration/Phase9/Network/peer.log) agreed on all four reload deadlines. The client received its own spent rounds and saw the Lead reload deadline. See the [client keybinds](../../Archive/Local/Integration/Phase9/Network/Keys.png) and [reload HUD](../../Archive/Local/Integration/Phase9/CreekFinal/Reload.png).
- Using Drey.PlaceCrew at the reveal and the three sites, [Ridge](../../Archive/Local/Integration/Phase9/Ridge/solo.log) released 4, 5 and 5 Nibblers. [Creek](../../Archive/Local/Integration/Phase9/CreekFinal/solo.log) released 4, 6 and 6. Both added a Springheel at the last site. Each test cleared survivors between sites to check fresh groups. Pack sizes vary with cover and surviving enemies.
- With the second player about 15 m back, the first [two-player check](../../Archive/Local/Integration/Phase9/Pair/host.log) found too few concealed spots. The earlier rear spawn fallback, now retired, produced 5, 7 and 7 Nibblers plus the last Springheel on the [repeat run](../../Archive/Local/Integration/Phase9/Pair2/host.log). The [client](../../Archive/Local/Integration/Phase9/Pair2/peer.log) saw the original reveal plus five, then seven and seven after the scripted clears. The host quit before the client, which logged the expected closed connection.
- A standalone arithmetic check of the previous Scout curve confirmed nonincreasing damage at each centimetre through 28 m and the five specified distance values. This does not measure how many traces hit a moving target.
- With the [new environment](../Blackpine/Weather.md), an offscreen 1280 by 720 Creek run recorded median GPU times of 4.63, 4.81 and 4.28 ms in the three short pack samples. A [climb view](../../Archive/Local/Integration/Phase9/CreekFinal/Mist2.png) and the [lowered bridge](../../Archive/Local/Integration/Phase9/CreekFinal/Falls.png) show the suit light. A 39.64 second offline mix peaked at -9.07 dBFS with no full-scale samples.

These are scripted local checks. Four-player difficulty, sustained boss damage under pressure and remote Steam latency still need playtesting.

## Earlier loadout verification on 13 December 2026

UE 5.9 editor game runs used isolated profiles and staged encounters on Freight Pad. After removing the temporary encounter driver, both [DreyEditor](../../Archive/Local/Integration/Arsenal/DreyEditor.log) and [Drey](../../Archive/Local/Integration/Arsenal/Drey.log) built successfully for Win64 Development. The editor build retains the existing Fab dependency warning. The captures show in-game presentation under the pad lighting.


- [Lead](../../Archive/Local/Integration/Arsenal/Lead/solo.log), [Scout](../../Archive/Local/Integration/Arsenal/ScoutFinal/solo.log), [Heavy](../../Archive/Local/Integration/Arsenal/Heavy/solo.log) and [Medic](../../Archive/Local/Integration/Arsenal/Medic/solo.log) each selected a role, lost readiness after a change, readied again and travelled. A Lead tap completed its burst. Heavy accelerated. Scout registered one [special kill](../../Archive/Local/Integration/Arsenal/ScoutFinal/Impact.png) and two [Nibbler kills](../../Archive/Local/Integration/Arsenal/ScoutFinal/PackHit.png) with three kills in total. Logs include the earlier passes before the final presentation changes.
- A [listen host](../../Archive/Local/Integration/Arsenal/Net/host.log) and [client](../../Archive/Local/Integration/Arsenal/Net/client.log) ran on one PC with sound off. Both selected Medic and kept their [distinct highlights](../../Archive/Local/Integration/Arsenal/Net/Patient.png). The host healed the peer from 30 to 90. An immediate repeat did nothing. The peer healed the host from 40 to 100. Both processes tracked the acid pool after the caster was removed. This first run predates the instanced material fix. The client logged a disconnect on scripted host shutdown.
- [Solo](../../Archive/Local/Integration/Arsenal/Final/solo.log) confirmed the 100 HP cap, successful reuse after 18 seconds, both relays, core handoff, docking, defeat and [return with Medic selected](../../Archive/Local/Integration/Arsenal/Final/Returned.png). [Keybinds](../../Archive/Local/Integration/Arsenal/Final/Keys.png) includes the medkit.
- In the [enemy run](../../Archive/Local/Integration/Arsenal/Enemies/solo.log), two Gallnut warnings were 11.1 s apart. The [Springheel](../../Archive/Local/Integration/Arsenal/Enemies/Spring634.png) moved sideways, launched at +0.867 s and landed at +1.633 s. A [roll](../../Archive/Local/Integration/Arsenal/Pool/solo.log) escaped an active push. After fixing early stops on raised floor markings, the [beacon test](../../Archive/Local/Integration/Arsenal/Seam/solo.log) carried the player 4.93 m before contact and stopped a second push on removal of the Bulwark. A new headless [host](../../Archive/Local/Integration/Arsenal/Push/host.log) and [peer](../../Archive/Local/Integration/Arsenal/Push/client.log) test saw one charge damage both players once, with matching final positions.
- UE's offline mixer loaded six Orbital and 68 Blackpine waves. Four solo role recordings and the [enemy recording](../../Archive/Local/Integration/Arsenal/Profile-solo/Saved/Audio/Mixer-37740-D2A7EF1546794E2878B86EA5C589DC1F.wav) contained signal with zero full-scale samples. The [combat reel](../../Archive/Local/Audio/Combat.wav) is a separate offline audition.
- The [last solo run](../../Archive/Local/Integration/Arsenal/Last/solo.log) showed the [impact](../../Archive/Local/Integration/Arsenal/Last/Splash.png) and [moving acid surface](../../Archive/Local/Integration/Arsenal/Last/Pool.png) after the first-use material fix. The pool inflicted 20 on landing, then 5 per pulse, including after the Gallnut was removed. The [mixer recording](../../Archive/Local/Integration/Arsenal/Profile-solo/Saved/Audio/Mixer-26184-79D65C1F4645D9955385518CA86F145E.wav) peaked at -12.74 dBFS with zero full-scale samples.

This pass covers solo and two local processes. Four-player combat balance, high-latency movement, separate PCs, physical audio output, a cooked build and Steam are still unverified.
