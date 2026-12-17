# Blackpine audio

## Exploration level, 16 December 2026

[Listen to the 42-second solo recording](../../Archive/Local/Audio/ExplorePlus4/Blackpine.wav). Exploration enters by the creek at 5 s, continues under the mutation and through Station 09, then gives way to combat at 32 s. Only the exploration song gained 4 dB. Player settings and other mix levels are unchanged.

Both [editor](../../Archive/Local/Audio/ExplorePlus4/DreyEditor.log) and [game](../../Archive/Local/Audio/ExplorePlus4/Drey.log) Win64 Development builds passed. The [default mix](../../Archive/Local/Audio/ExplorePlus4/Default/solo.log) peaked at -9.89 dBFS. Comparing seconds 6 to 16 of the [music-only run](../../Archive/Local/Audio/ExplorePlus4/Music/solo.log) against the previous forest run confirmed a 4.00 dB increase. In this recording, combat at 34 to 41 s measured 9.8 dB above the trail and 4.9 dB above Station 09 at 19 to 26 s by RMS. These differences vary with the arrangement and encounter. Multiplayer and packaged playback remain untested for this adjustment.

## Earlier forest mix, 16 December 2026

[Listen to the creek encounter](../../Archive/Local/Audio/ForestMix/Creek.wav). In Esc > Audio, lower SFX to hear the water and ordinary squirrel calls under the music. Lower Ambience instead to isolate the score and mutation. Apply saves each player's mix locally. The turn no longer cuts off chatter or lowers the weather and water. Special attack warnings and swarm mixing still apply.

Both [editor](../../Archive/Local/Audio/ForestMix/DreyEditor.log) and [game](../../Archive/Local/Audio/ForestMix/Drey.log) Win64 Development builds passed. The [default solo mix](../../Archive/Local/Audio/ForestMix/Default/solo.log) peaked at -14.4 dBFS. Three additional runs used isolated player profiles. [Ambience](../../Archive/Local/Audio/ForestMix/Ambience/solo.log) contained the chitter at 6.04 s and continued through the turn. [SFX](../../Archive/Local/Audio/ForestMix/SFX/solo.log) was silent for the first 11 s, followed by the cracks, rattle and inhale. [Music](../../Archive/Local/Audio/ForestMix/Music/solo.log) matched the exploration source throughout those cues. Multiplayer and a packaged build remain untested for this change.

## Earlier mutation over music pass, 16 December 2026

[Listen to the 27-second solo recording](../../Archive/Local/Audio/MutationMusic/Blackpine.wav). Leave Pod Hollow by either trail. Exploration fades in 50 m from the clearing centre and stays low through the first turn. This earlier recording includes the old drop in ambience during the turn. The score continues through later turns, with combat rock available from the mill onwards.

Both [editor](../../Archive/Local/Audio/MutationMusic/DreyEditor.log) and [game](../../Archive/Local/Audio/MutationMusic/Drey.log) Win64 Development builds passed. The [scripted ridge and mill run](../../Archive/Local/Audio/MutationMusic/Ridge/solo.log) started exploration once. Matching the recording to the source clips located the first cracks at 8.31 s and 19.01 s, followed by the rattle, breath and lunge in both cases. The exploration track retained its timing through both turns. Combat rock entered at the mill lunge at 22.4 s. Peak was -9.95 dBFS. The creek route, multiplayer and packaged playback remain untested for this change.

## Earlier exploration music pass, 16 December 2026

[Listen to the solo game recording](../../Archive/Local/Audio/Exploration/Blackpine.wav). A scripted run jumps from the quiet forest to Station 09 at 3 s, back to the mill for a mutation at 17 s, then away from the fight. Listen for the combat track at 22 s and the exploration track returning at 38 s. This older recording predates the change to keep exploration playing under mutations.

The [new loop](../../Content/Audio/Music/Exploration_Loop.uasset) lasts 236.24 s. A one-bar crossfade joins the ending to the opening. The first strong beat follows the fade-in. The older procedural Explore and Tension assets remain available for the offline demos only. To render just the new song from the project root, run `python -B -c "import sys; sys.path.insert(0, 'Tools/Audio'); import music; music.exploration()"`.

Both [editor](../../Archive/Local/Audio/Exploration/DreyEditor.log) and [game](../../Archive/Local/Audio/Exploration/Drey.log) Win64 Development builds passed. The [import](../../Archive/Local/Audio/Exploration/import.log) and [reload](../../Archive/Local/Audio/Audio-Check-20261216-194156-33216.log) verified a looping stereo SoundWave at quality 85. All 106 PCM assets and six auditions passed. The [solo run](../../Archive/Local/Audio/Exploration/Solo/solo.log) resumed exploration at 14.633 s. Correlation against the source placed its 16 s passage at 38.977 s in the 58.88 s recording. Peak was -10.03 dBFS. Multiplayer and a newly packaged build remain untested.

## Core alarm and damage feedback, 15 December 2026

Taking the core at Station 09 starts the [original four-second buzzer](../../Assets/Audio/ElevenLabs/08-Alarm.mp3) at its recorded pitch and cadence. The only processing is conversion to 48 kHz mono PCM and gain adjustment to -26 dBFS RMS. The [UE import](../../Archive/Local/Audio/AlarmRefresh/import.log) verified looping and compression quality 85. The PCM check passed for all 105 assets and six previews.

Take a hit while firing in co-op. The injured player should hear one of the three existing helmet grunts alongside the damage flash, 6 dB louder than before. These cues now have higher priority and their own playback outside the two hit-confirmation voices. Switch between living teammates while downed to check location-based music, ambience and nearby creatures follow the camera. Personal damage and low-health breathing stay with the player who owns the suit. Check these interactions on the combined build.

## Industrial horror pass, 15 December 2026

Blackpine and Orbital use 105 SoundWaves. The 32 [ElevenLabs sources](../../Assets/Audio/ElevenLabs/takes.json) contributed to 53 replacements and 20 new cues. Music and the natural sounds around Pod Hollow remain unchanged. The [offline player](../../Archive/Local/Audio/ElevenLabs-02/Listen.html) pairs each source with representative game clips. Its single sounds play in sequence, while the mutation preview follows the game clock.

- Start in Orbital with music alone. Check the hatch and four-second descent, then walk through wet leaf litter and enter Station 09 to hear steel underfoot. The station shelter volume selects the surface. Toggle the torch, roll and listen for the harness.
- Listen for the first crack at 1.4 seconds, tearing at 2.4, inhalation at 3.38 and lunge at 4.8. At the mill, simultaneous identical transformation sounds share one onset per listener within 100 ms. Both relays still sound during the turn.
- Test all four roles with a second player. Firing uses individual shots. Roll during a reload to check the lock only plays on completion. A non-lethal first wound can play a positional animal cry, throttled under sustained fire. The existing body event plays a death voice that can finish after the actor disappears. Gore remains independent. Use matching game builds on all machines because the shot message now includes the wound voice.
- Listen for a short local grunt after taking damage. At 1 to 25 HP the local helmet breath and heartbeat fade in. Heal, die or finish the mission to clear them. Confirm a successful medkit produces a click, hiss and lock.
- Check the relay ratchet, rotating mill, core siren and docking latch. The Matriarch warning still starts at dock +24 seconds. The same take contributes to her three attack cues. Her death has its own longer call.

UE 5.9 imported [73 changed waves](../../Archive/Local/Audio/ElevenLabs-02/Import.log) and verified [all 105](../../Archive/Local/Audio/Audio-Check-20261215-135505-15988.log). Both Win64 Development builds passed. The [solo test](../../Archive/Local/Audio/ElevenLabs-02/Final/solo.log) used an offline audio device and accelerated parts of the encounters. The final 52.544 s recording peaked at -8.10 dBFS with no full-scale samples. In the four-role offline mix, Springheel, Bulwark and Gallnut warnings measured +12.1, +7.4 and +4.9 dB over the background in the 750 to 3600 Hz band. [Packaged Orbital](../../Archive/Local/Audio/ElevenLabs-02/PackagedOrbital.log) and [packaged Blackpine](../../Archive/Local/Audio/ElevenLabs-02/PackagedBlackpine.log) both launched with audio.

A local [listen host](../../Archive/Local/Audio/ElevenLabs-02/Coop/host.log) and [client](../../Archive/Local/Audio/ElevenLabs-02/Coop/client.log) both logged the same Nibbler death event. The host logged all eight boot variants and all three hurt sounds. Orbital travel and reload confirmations also passed for [Medic](../../Archive/Local/Audio/ElevenLabs-02/Roles/Medic.log), [Scout](../../Archive/Local/Audio/ElevenLabs-02/Roles/Scout.log) and [Heavy](../../Archive/Local/Audio/ElevenLabs-02/Roles/Heavy.log). A [Medic run](../../Archive/Local/Audio/ElevenLabs-02/Heal/healing.log) confirmed the injector played and breathing faded out when healing from 20 to 80 HP. The tests used the offline mixer and local network. A four-person listening pass and a full live Matriarch kill remain to be checked.

The following notes record earlier versions. Use the procedure at the end to reproduce the current pass.

## Hostile footsteps

Running sounds use ground travel and the existing spatial SFX route. Nibblers alternate short, high-passed leaf taps in pairs. The four larger creatures use lower, longer impacts at their own pursuit cadence. The Matriarch plants twice per walk cycle. Paws attenuate from 16 to 45 m and heavy steps from 18 to 56 m. Weather and combat affect how far they can be heard.

Only the nearest contact in each group can play per movement sample. Two paw voices and three heavy step voices are separate from player boots and special attacks. Paws are at least 65 ms apart, rising to 110 ms in a swarm. Heavy steps are at least 120 ms apart. Skipped contacts never queue. Special warnings reduce new contacts to 32% and the local turn suppresses them.

**Offline checks.** Confirmed all six packages are present and measured their 48 kHz source clips. In a 10 s cadence simulation at 30, 60, 90 and 120 fps, a single Nibbler at 625 cm/s produced 5.2 to 6.6 taps/s. A staggered 48-animal swarm produced 6.7 to 9.0 taps/s total. Approximate source RMS at 32 m was -18.6 dBFS for the Gallnut call and -19.9 for the cast before spatial panning. These are source estimates. Integration owns the build and listening pass.

1. Check Pod Hollow and the stare for silence from hostile steps. After the turn, face away from a pack and rotate to check direction. Stop a pursuer against scenery and listen for running in place.
2. Check a lunge near +0.49 s and a Brood landing. Listen for one impact, with no running in flight. The Springheel vault and both charges retain their authored impacts. Compare each heavy approaching through fog.
3. At 30 to 32 m during a pack attack, listen for the Gallnut warning and release at +1.12 s, then the pool at +1.79 s. Repeat on a client. Muting SFX should leave weather and music audible.

## Reloads and spillway

[Listen to the new foley](../../Archive/Local/Audio/Field.wav). Lead starts at 0.15 s, Scout at 2.65 s, Heavy at 4.20 s and Medic at 9.20 s. The Matriarch calls at 11.00 s. [field.py](../../Tools/Audio/field.py) renders this audition and the eight new mono 48 kHz WAVs.

`DreyAudio::PlayReload` receives a start event and a separate server confirmation. The positional SFX use four voices and duck for the first turn and special warnings. A roll can leave a brief opening sound but never schedules a completion cue.

| Role | Interval | Start | Success |
| --- | ---: | --- | --- |
| Lead | 1.8 s | Dry clacks over a short scrape | Heavy contact, slide and snap |
| Scout | 0.5 s per cycle | Silent to avoid doubling the previous finish | One 239 ms double click with slight pitch variation |
| Heavy | 4.2 s | A low clunk and a run of five lighter contacts | Slow metallic closure |
| Medic | 1.3 s | Light click and a short air release | Bright double snap |

One low-passed `Creek_Loop` follows the nearest point along the five spillway curtains at X 30300 to 32700, Y -4020, Z 150 cm. It uses Ambience, fades with distance from 9 to 43 m and drops 8.2 dB during nearby combat before other ducking.

**Verification.** The [import log](../../Archive/Local/Audio/Audio-Import-20261215-125916-15572.log) reports 85 waves. All eight additions have mono 48 kHz PCM16 source files and matching packages. The highest offline 4x oversampled peak was -2.63 dBFS. Listen for doubled contacts during chained Scout actions and false completions on interrupted actions. Check SFX and Ambience mute separately.

## Matriarch entrance

After docking, the 180-second defence uses the server clock. Within 85 m of the shuttle, listen for a roar from the south gap at +24 s. The call has distant reflections and lowers the score for 3.2 s. Its tail ends before the planned +30 s charge. Entering midway seeks into the call. Leaving and returning does not restart it. Check the log for a single `QueenApproach dock +24` per listener already present. The first three seconds measured 14.9 to 15.5 dB above the ducked score alone in offline mixes with both finale tracks, before distance attenuation. Check the cue in a busy squad.

## Matriarch attacks

[Listen to the 30-second audition](../../Archive/Local/Audio/Matriarch.wav). Swipe, Brood and Charge start at 0.30, 2.63 and 6.15 s. They repeat with four roles, bites and the two finale arrangements at 10 and 20 s. The last pass has two releases and a blocked charge. This is an offline mix at close range with approximate panning.

- **Swipe** starts with a shoulder crack and three scraping claws. The air rush ends in a heavy arc impact at +1.05 s.
- **Brood** draws breath through a wet throat and opens into a roar at +1.60 s. Each airborne Nibbler carries its own short release sound. Missed or skipped spawns stay silent.
- **Charge** starts with four accelerating stamps and breaks into a pounding run at +1.50 s. At a wall or the end of the rush, the moving sound fades over 45 ms and a crunch stays at the stop position.

Each attack uses one spatial SFX wave timed from the replicated warning, with late listeners seeking into the action. The existing mix lowers the score and ordinary calls within 30 m of the Matriarch. [Offline measurements](../../Archive/Local/Audio/MatriarchCheck.txt) put the warnings 5.0 to 8.2 dB above the combined squad and music in the 750-3600 Hz band. The comparison uses 77-87 s of both finale tracks, with three crew outside the 2.15 m near field. The highest estimated 4x peak across the audition and five cues was -3.95 dBFS.

UE 5.9 [imported](../../Archive/Local/Audio/MatriarchStage/Audio-Import-20261213-160812-46424.log) and [reloaded](../../Archive/Local/Audio/MatriarchStage/Audio-Check-20261213-160839-9308.log) all five [SoundWaves](../../Content/Audio/Matriarch) in isolation with zero errors or warnings. Both runs used -nosound. The [installed hashes](../../Archive/Local/Audio/MatriarchStage/StagedHashes.csv) matched staging and the repeat render matched every PCM sample. The [integration build](../../Archive/Local/Integration/Queen/Pre.log) compiled DreyAudio.cpp successfully. The first [Brood](../../Archive/Local/Integration/Queen/Prelim/solo.log) and [contact](../../Archive/Local/Integration/Queen/Contact/solo.log) tests used -nosound, so in-game playback is still unverified. In the next audio-enabled run check a late client, a short Brood, wall interruption, a cancelled windup and SFX mute. Use `-LogCmds="LogDreyAudio Verbose"` for cue names and offsets.

## Adaptive rock music

Blackpine uses one exploration song. Each local player gets a random A or B mix for Orbital, combat and extraction at map load. Only the selected mixes load. [Sources and usage](Sources.md) cover all seven personal-use Suno tracks.

- In Orbital, the theme plays alone. There is no bay ambience or menu, seat, role or ready sound. It fades as the hatches latch, just before descent and starts again if launch fails. The Music slider controls it independently of Ambience.
- Walk to the mill. Pod Hollow stays quiet. Drey - Exploration starts on the trail and continues under the mutation. From the mill onwards it rises around nearby threats and softens inside Station 09. Combat and exploration crossfade and each resumes at its previous position. The combat edits start 29.8 s into A and 24.5 s into B. Swarms raise the level. The track holds through the mill defence and while carrying the core. Elsewhere it tails off for twelve seconds after combat pressure ends, resuming from the saved position next time.
- Dock the core at Freight Pad. The finale follows elapsed defence time, including when re-entering the area. It builds with the waves and Matriarch. Boarding softens it and the flight log clears it. Heavy warnings duck the active music.

### Music checks on 13 December 2026

[In-game excerpts](../../Archive/Local/Audio/DreyMusic.wav) run from Orbital and launch at 0 s to the trail and mill at 19 s, docking at 36 s, Matriarch at 52 s and boarding at 66 s. These are cuts from two solo UE 5.9 offscreen master captures with short edge fades. [Six takes](../../Archive/Local/Audio/DreyTakes.wav) plays 12 seconds each of Orbital A/B, Blackpine A/B and Matriarch A/B before game mixing.

- [Import](../../Archive/Local/Audio/Audio-Import-20261213-154335-44124.log) and [reload](../../Archive/Local/Audio/Audio-Check-20261213-154405-6960.log) verified 83 waves with zero errors or warnings. [DreyEditor](../../Archive/Local/Audio/MusicEditor.log) and [Drey](../../Archive/Local/Audio/MusicGame.log) Win64 Development passed.
- [Orbital](../../Archive/Local/Audio/LobbyMusic/solo.log) loaded just the theme, latch and descent. The 33.408 s recording included seat menu, role and ready changes, with music alone until launch. Peak was -10.26 dBFS.
- [Blackpine](../../Archive/Local/Audio/MusicFinal/solo.log) used fixed steps, God and scripted crew placement. Combat resumed at 19.733 s, the pad theme rejoined at 28.633 s and extraction succeeded. The 135.509 s mix peaked at -8.69 dBFS. Neither recording clipped. New music remains untested in multiplayer, through hardware and in a packaged game.

## Combat and role selection

[Listen to the 26 s combat reel](../../Archive/Local/Audio/Combat.wav). Lead begins at 0.25 s, Scout 1.93, Heavy 4.31, Medic 6.11, hit and critical 7.58 and 7.92, medkit 8.39, Nibbler 9.64, Springheel 11.00, Bulwark 13.51, Gallnut 17.57 with the acid tail at 19.36. The [squad mix](../../Archive/Local/Audio/CombatSquad.wav) layers all four roles, hits and bites against the warnings. [Springheel](../../Archive/Local/Audio/SpringheelCombat.wav) plays at 0.25 s alone and at 3.10 s over an older extraction recording. All three are offline previews with approximate positioning.

- `PlayShot` takes one event per pulse, including all three Lead pulses. Each role has three recorded variations. Lead has a sharp crack, Scout has the longest open-air tail, Heavy layers a metal impact under its accelerating cadence, and Medic has a short dry snap. The reflections are baked into the mono cues, including indoors. Nearby reports share six voices and drop to 42% during special warnings and 25% during the first turn.
- Only the shooter supplies hit flags. A wet impact confirms damage and a second, deeper break signals criticals. Two voices are reserved for feedback. Rapid ordinary hits space out by at least 105 ms. `PlayHeal` plays a latch, pressure hiss and soft confirmation at the patient. Role changes are silent in Orbital.
- The original 28 waves in the [combat batch](../../Assets/Audio/Waves/Combat) rendered byte-identically on repeat. [Offline checks](../../Archive/Local/Audio/CombatCheck.txt) measured Springheel, Bulwark and Gallnut at +11.42, +6.08 and +4.99 dB respectively over the squad in the 750-3600 Hz band. The highest estimated 4x peak among the sources and two combat previews was -1.83 dBFS. The squad test assumes three other players beyond 2.15 m and warning ducking throughout. It simulates the Heavy speeding up over 0.65 s.
- UE 5.9 [imported](../../Archive/Local/Audio/CombatStage/Audio-Import-20261213-140856-18448.log) and [reloaded](../../Archive/Local/Audio/CombatStage/Audio-Check-20261213-140914-23424.log) all 28 waves in isolation with zero errors and warnings. Duration, mono playback, non-looping flags and quality 85 matched. The [installed packages](../../Content/Audio/Combat) matched the [staging hashes](../../Archive/Local/Audio/CombatStage/StagedHashes.csv). Both commandlets used -nosound.

### Blackpine recording check

On 13 December 2026, four separate solo editor games travelled from Orbital to Blackpine. Each applied the chosen role, loaded 68 waves, recorded two firing sequences and triggered the ridge mutation with Bite_01. All four 48 kHz stereo master captures lasted 14.165 s, peaked between -13.14 and -11.71 dBFS and had zero full-scale samples. There were no audio warnings or logged errors.

[In-game excerpts](../../Archive/Local/Audio/BlackpineCombat.wav) play Lead, Scout, Heavy and Medic, then the ridge turn. [Matched offline comparison](../../Archive/Local/Audio/CombatBeforeAfter.wav) alternates old then new at matched RMS for each role, hit feedback, Nibbler and four specials. Both files are local review copies. This pass did not test network play, hardware output or the packaged build.

## Earlier previews

Listen to [Creek](../../Archive/Local/Audio/Blackpine_Creek.wav) or [Ridge](../../Archive/Local/Audio/Blackpine_Ridge.wav) from the start for ordinary squirrels, or jump to 13 s. [Effects](../../Archive/Local/Audio/Effects.wav) plays Pulse, Blood, HeadBurst, Goo and both layers for a Gallnut headshot. [Orbital](../../Archive/Local/Audio/Orbital.wav) launches at 7 s. [Mill to pad](../../Archive/Local/Audio/Mill_to_Pad.wav) and [Score](../../Archive/Local/Audio/Score.wav) preview heavy calls from 4 s and the four music layers respectively. These offline stereo mixes predate the rain, combat and rock music passes. Their attack sounds are historical.

## Live volume settings

Call `DreyAudio::SetLevels(World, Master, Ambience, Music, SFX)` on world start, preview and revert. Each value is linear from 0 to 1. New player profiles start at 40% Ambience and 100% for the other three sliders. The subsystem keeps early settings until playback begins. Each output uses Master multiplied by its own slider. Muting leaves voices, fades and score timing running. One-shots that finish while muted stay finished.

- **Ambience** controls wind, rain, branch drops, creek, spillway, birds, trees, foraging, squirrel chatter, fleeing, the turbine and the bay air under the flight log.
- **Music** controls Orbital, the Blackpine ambient score, combat and extraction.
- **SFX** controls movement including wet steps, mutations, hostile creatures, combat, warnings, objectives, the core alarm, interface sounds, latch and descent.

[Integration recordings](../Systems/Settings.md) verified mute, restore and revert in both maps before this combat pass. All new combat sounds use the same SFX output.

## Local playback

[Public hooks](../../Source/Drey/Audio/DreyAudio.h) feed the [world subsystem](../../Source/Drey/Audio/DreyAudio.cpp) in L_Orbital and L_Blackpine. The subsystem skips dedicated servers and review worlds. /Game/Audio is on the shared cook list. Blackpine requests 99 waves and Orbital three. Nine superseded combat waves remain on disk for earlier previews.

- Orbital starts the latch and descent effects only at launch. LandAt sets the seek offset into the 4 s drop. Radio ends at 3.56 s and impact starts at 3.735 s. The theme returns on a failed launch.
- Ground travel drives steps every 138 cm at 500 cm/s and 192 cm at 800 cm/s (about 4.2 steps/s). Foot plants are approximate. The local harness sounds every third step outside heavy warnings.
- UpdateNibbler follows replicated phase time. Wildlife, hostile calls and common pounces each have two voices. Each reveal follows its own animal outside that limit. Full level through 32 m, silent by 45 m. Within 39 m the turn softens competing effects while water, weather, wildlife and music continue. Late updates seek into active cues and skip expired ones.
- BeginRoll calls PlayRoll once on each rendering machine. A leaf scrape at the start and harness attached to the rolling character last 0.50 s. Steps ignore the distance covered by a roll or jump. The roll conveys movement for its full duration, including recovery after the dodge window.
- The mill warning lasts 1.5 s at the north stacks. Death effects share four voices. Standard deaths use Blood, Gallnuts use Goo, headshots use HeadBurst and Gallnut headshots layer HeadBurst with Goo.

The older offline demos below use the original ambience fades. Live gameplay keeps the forest audible throughout.

| Offline | From stop | Event |
| --- | --- | --- |
| 15.60 s | 0 | Stop chitter, lower ambience to 18% over 240 ms |
| 17.00 s | +1.40 | TurnCracks starts the change |
| 18.00 s | +2.40 | TurnRattle |
| 18.98 s | +3.38 | TurnBreath draws air before launch |
| 20.00 s | +4.40 | Restore over 1.35 s |
| 20.40 s | +4.80 | Attack triggers Bite at the start of the 0.72 s lunge (Pounce in the earlier preview) |

The preview assumes 78 m at 5 m/s. In play the [mission](../Blackpine/Encounters.md) starts the clock on a clear view about 28 m from the squirrel. No camera or movement changes come from audio.

## Rain and shelter

- Two versions of Creek_Loop play independently. Slower water follows the nearest bank. A faster, high-passed layer over the stereo canopy gives light rain. Five short splashes from the same recording add scattered drops and occasional spray under local boots, more often at a sprint. Branch drops continue outside shelter. Boot spray pauses during the turn, heavy warnings and swarms. Timber creaks are more frequent than distant birds at night.
- [StationShelter](../../Source/Drey/Audio/DreyAudio.h) takes the local pawn position in centimetres. The [roof](../../Tools/Blackpine/valley.py) spans X 51900 to 55500, Y -17350 to -15050 and the shelter applies between Z 3500 and 4265. Cover rises from zero to one over 75 cm on either side of the edge. [Rain visuals](../../Source/Drey/DreyRain.cpp) switch at 0.5. Inside, wind falls away, rain narrows to 410-1360 Hz, boots lose the splash and exploration music softens until pickup. The creek and heavy cues retain their own positioning.
- At mission end, combat and score clear in under a second. Rain trails off for 1.6 s. A quiet, slowed Bay_Loop sits under the 18 s flight log with a darker filter for a wipe. Its exit fade follows the replicated ReturnAt, starting 2.5 s before travel.

## Encounter pacing

UpdateHeavy takes seconds since the replicated warning began. Each animal advances its own cue index, seeking on late updates and skipping expired sounds. Springheels and Gallnuts each have their own two voices, separate from three Bulwark voices. Matriarch is independent. Special calls have increased mixer priority.

| Creature | Seconds from warning | Audible event |
| --- | --- | --- |
| Springheel | 0, 0.215, 0.55, contact | The moving air rush fades the second cry at takeoff. The thump follows ground contact, nominally at 1.31 s. |
| Bulwark | 0, 1.61, stop by 3.11 | Three knocks and a deep bellow, attached pounding rush, detached impact on the first non-acting update after a rush |
| Gallnut | 0, 1.12, 1.79 | Wet throat rattle, sharp spit, then PlayAcid at the pool for six seconds of splash and fizz |
| Matriarch swipe | 0, 1.05, end 1.90 | Scrape, arc contact and recoil |
| Matriarch brood | 0, 1.60, end 3.10 | Inhale and roar, up to five launches 180 ms apart |
| Matriarch charge | 0, 1.50, stop by 3.00 | Stamps, rush and stop |

- The first GameState snapshot restores ongoing layers. Subsequent changes trigger nearby relay clanks, core pickup, loss and recovery, beacon latch, bonus and boarding cues once. Both powered relays start the turbine. Taking the core starts the station alarm until docking. Local loops enter at 38 m and leave at 42 m.
- Exploration fades in 50 m from Pod Hollow. The combat track becomes available at X 240 m. A local turn softens competing effects without stopping the score or wildlife.
- At the mill and beyond, a nearby hostile adds tension. Four hostile Nibblers within 22 m, one within 8 m, an attack or a close heavy bring in the combat song. Twelve within 22 m sustain a denser mix for three seconds. Chase rattles start at least 760 ms apart, or 440 ms in a swarm. Ordinary pounces start at least 240 ms apart. Skipped attacks stay skipped.
- Within 22 m of a Springheel or Bulwark, 35 m of a Gallnut or 30 m of the Matriarch, the score dips to 54% over 80 ms from the warning onset. Nearby hostile calls soften, new rattles pause and ordinary pounces drop in level and space out to 420 ms. The mix starts recovering within 150 ms of the last active warning or strike. Footsteps and ordinary impacts soften too. Separate limits allow five crew steps, gear or water accents combined, four roll layers and two acid splashes. These per-group limits favour closer sources. The engine still controls total channels.
- Docking brings in extraction music within 85 m of the shuttle. It builds at +27 s, on the actual Matriarch spawn and with 17 s remaining. Boarding lowers the finale. The bonus never gates departure. Success closes with a latch and confirmation, a wipe with a low descending tone.

## Offline Unreal capture

For the integration owner's UE 5.9 editor game tests, add these arguments to a solo Blackpine run. Omit -nosound. Start after map load and stop before travel or quit.

~~~text
-game -RenderOffscreen -AudioMixer -NonRealtimeAudio -UseFixedTimeStep -FPS=30
-csvCaptureFrames=420 -csvExecCmds=30:Drey.AudioStart,360:Drey.AudioStop,400:quit
~~~

The editor-only commands record the offline master submix in memory. They refuse a live device. No microphone or system volume changes. Leave au.nrt.RenderEveryTick at 1 and run game frames between commands. The renderer takes its time step at initialization, so variable frame times can skew recorded duration. LogDreyAudio prints the float peak and a unique Saved/Audio/Mixer-*.wav path. Check the printed file with Python using the actual filename.

~~~powershell
python -B Tools/Audio/check_mix.py "Saved/Audio/Mixer-PID-GUID.wav"
~~~

## Verification and handoff

The [earlier Springheel log](../../Archive/Local/Integration/Creek/Vault/solo.log) and [recording](../../Archive/Local/Audio/Springheel-UE.wav) used the previous six-layer treatment. The new single-wave warning keeps the 215 ms interval between cries independent of frame rate. The old landing cue played at +1.61 s, 34-67 ms before contact in the earlier test. The current [Springheel audition](../../Archive/Local/Audio/SpringheelCombat.wav) uses the new takeoff and nominal flight time. The updated warning measured 11.7 dB above the earlier pad mix at 750-3600 Hz.

The [night pass](../Campaigns/Blackpine/Night.md#verification-on-13-december-2026) passed both builds and produced a 146.453 s mixer recording at -10.08 dBFS peak. It predates the new Springheel.

The [prior movement and swarm pass](../Systems/Movement.md#evidence-from-13-december-2026) passed editor and game builds. Integration reached 44 nearby Nibblers in a network test. Its separate solo mixer capture ran 144.597 s with peak -10.26 dBFS and no full-scale samples.

The **prior Phase 2** [combined runs](../Campaigns/Blackpine/Valley.md#verification) passed editor and game builds, reported extraction and wipe, and produced a [120.149 s UE mixer recording](../../Archive/Local/Integration/Phase2/Final/solo/Saved/Audio/Mixer-25848-87A8BF9E41977C019C77698E50068193.wav) at 48 kHz stereo, peak -8.38 dBFS, RMS -26.25 dBFS and zero full-scale samples. Hardware playback and cooked Windows balance remain unverified.

All 88 [WAVs](../../Assets/Audio/Waves) and six earlier previews passed [offline checks](../../Archive/Local/Audio/Levels.txt) including CC0 hashes, loop boundaries, score alignment, peak estimates and both pauses. The two renderers reproduced their respective WAVs on repeat runs. Cross-correlation located the cracks, rattle, breath and pounce at their intended sample in both mixes. [Sources and rights](Sources.md) cover original work, CC0 recordings and personal-use music.

Phase 1. The [combined UE 5.9 editor build](../../Archive/Local/Integration/Phase1/DreyEditor.log) passed after correcting a pawn pointer type. UE 5.9 [imported the five additions](../../Archive/Local/Audio/Phase1-Import.log) and [reloaded all 49 SoundWaves](../../Archive/Local/Audio/Phase1-Check.log) in a fresh process with zero errors and warnings. Duration, channels, loop flags and quality 85 matched. Both commandlets used -nosound.

The Phase 1 [rendered solo log](../../Archive/Local/Integration/Phase1/View/solo.log) shows 6 Orbital and 33 Blackpine waves loaded, one descent at 50 ms offset and one successful component spawn for each priority cue. Cracks, rattle and breath triggered at +1.417, +2.430 and +3.382 s, seeking 17, 30 and 2 ms respectively. The first attack began at +4.802 s with Pounce_01 at zero offset. Unreal reported muted application volume in the offscreen run. This verifies dispatch only.

## Reproduce

For just this pass, run `python -B Tools/Audio/industrial.py` with the existing WAVs. The older renderers produce intermediate sounds. Always finish rendering with the industrial pass before importing. Keep [the credits](Credits.txt) alongside the packaged executable.

PowerShell at the project root with Python 3.12.6. Rendering overwrites generated WAVs and previews. Only run the last two commands during a coordinated editor slot. Import skips existing assets unless given -Refresh. Add -Refresh to the import and -CombatStage to both commands to import and verify only the combat palette in an isolated content-only project under Saved/Audio/CombatStage. For just the seven Matriarch assets use -MatriarchStage in place of -CombatStage. Neither staging option installs files in Drey.

~~~powershell
python -m pip install --target Saved/Audio/lib numpy==2.5.5 scipy==1.18.1 imageio-ffmpeg==0.8.2
python -B Tools/Audio/render.py
python -B Tools/Audio/combat.py
python -B Tools/Audio/music.py
python -B Tools/Audio/industrial.py
python -B Tools/Audio/combat_mix.py
python -B Tools/Audio/queen_mix.py
python -B Tools/Audio/check.py
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Audio/Import.ps1 Import -Refresh
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Audio/Import.ps1 Check
~~~
