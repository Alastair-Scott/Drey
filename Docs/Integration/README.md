# First hosted drop

Press **L** in Orbital to [choose a loadout](../Systems/Loadouts.md). All four roles can complete the mission. Matches allow duplicate roles.

See [creature sizes](../Systems/CreatureSizes.md) for the opening Squirrels, trail mutation and all four specials.

Press **Esc** for [Flight Log settings](../Systems/Settings.md) in Orbital or Blackpine. Controls below describe the defaults.

See [creek and Springheel changes](../Archive/Creek.md) for the terrain, mouse direction and airborne pounce. See [Blackpine at night](../Campaigns/Blackpine/Night.md) for the torch, rain and flight log. See [movement and survival](../Systems/Movement.md) for sprint, dodge, wave pacing and verification. [The Blackpine mission](../Campaigns/Blackpine/Valley.md) covers the route and interactions. [The first encounter](../Archive/FirstEncounter.md) records the earlier opening and initial combat tests.

See [the Spillway Mill defence](../Campaigns/Blackpine/Spillway.md) for the timed relay link and bridge crossing.

See [the Matriarch encounter](../Systems/Matriarch.md) for attack warnings, dodge windows and brood limits.

## Trail lighting

Follow the ruts out of Pod Hollow. T toggles the suit torch. F kicks a nearby enemy. See [fence and lamp placement](../Blackpine/Remnants.md) for route captures and test positions. The ridge and creek both lead to Spillway Mill. The relay cabinets, station and service exit retain their labels.

The [local lighting code](../../Source/Drey/DreyRecoveryVisuals.cpp) pairs each movable point light tagged Blackpine.FaultyLamp with the nearest unused static mesh actor tagged Blackpine.FaultyEmitter within 1.5 m. Slot 1 on the caged lamp is glass with a Power multiplier of 1. Slot 0 is the cage. Leave working and dead fixtures untagged. LogTemp Verbose reports each pair, location and offset.

Only the selected fixtures briefly dim. The point light and glass drop to 18% power and recover over a total of 0.56 seconds, with gaps of 7 to 13 seconds between dips. The position determines each lamp's offset against server time. The effect runs locally and has no collision or network updates.

### Checks on 13 December 2026

Both UE 5.9 Win64 Development targets passed, [editor](../../Archive/Local/Integration/Remnants/DreyEditor.log) and [game](../../Archive/Local/Integration/Remnants/Drey.log). A solo editor game visited all 46 groups. The [saved map checks](../../Archive/Local/Blackpine/Phase8/verified.json) cover 48 paths, 60 reveal rays, 21 heavy clearances and all five interactions. Captures and logs are in the local archive.

The [final solo run](../../Archive/Local/Integration/Remnants/Final/solo.log) loaded all five pairs without a Nanite material warning. Each lamp reached 18% of its placed intensity and returned to full power. Compare the [fallen ridge light](../../Archive/Local/Integration/Remnants/Final/Ridge151On.png) with its [dip](../../Archive/Local/Integration/Remnants/Final/Ridge151Dim.png), or the [creek lamp](../../Archive/Local/Integration/Remnants/Final/Creek189On.png) with its [recovery](../../Archive/Local/Integration/Remnants/Final/Creek189After.png).

A [listen host](../../Archive/Local/Integration/Remnants/CoOp/host.log) and [client](../../Archive/Local/Integration/Remnants/CoOp/peer.log) on one PC recorded the same five clock offsets and full dimming ranges. Both exited without errors. Dips can differ briefly as the client clock settles. The final run sampled every third frame at a 20 fps cap. The first samples below 70% on each machine were within 0.23 seconds of each other. This lighting pass used local editor sessions. See the [later packaged checks](../Archive/Cleanup-2026-12-13.md).

The old post probes cleared all 83 sites. In a separate [player capsule test](../../Archive/Local/Integration/Remnants/Clearance/solo.log), 82 teleports succeeded including one above the existing supply crate. The capsule shifted 9 cm by the cache and 29 cm at the creek verge. One former guide post at (219.15, 29.88, -3.14) m overlaps an old rock and rejected the teleport. The fence and lamp props have collision disabled, so walking off the road can put a fence between the camera and player.

## Pod Hollow forest check, 13 December 2026

See [woodland placement and regeneration](../Blackpine/Overgrowth.md) and [forest assets](../Assets/Forest.md). Compare the [original clearing](../../Archive/Local/Integration/Overgrowth/Before/Hollow.png) with the [new clearing](../../Archive/Local/Integration/Overgrowth/After/Hollow.png). Captures and profiles are in the local archive.

A UE 5.9 listen host and three local clients joined Blackpine directly. The host and one client rendered, with two headless clients. Scripted positions triggered all four escapes and split the crew between the [ridge](../../Archive/Local/Integration/Overgrowth/Local4/RidgeApproach.png) and [creek](../../Archive/Local/Integration/Overgrowth/Local4/Client284.png). Both turns reached Attack about 4.82 seconds after starting. The host quit first, so clients logged connection loss at shutdown. All four processes exited successfully.

At matched 1280 x 720 offscreen solo views on an RX 7900 XTX, median GPU time rose from 4.46 to 7.39 ms facing the fork, 3.49 to 5.78 ms at the ridge and 3.87 to 5.60 ms at the creek. These short fixed-step samples include the new lighting and ground material. They do not predict packaged frame rates or swarm performance.

## Steam playtest

See [Steam setup and checks](../Orbital/Steam.md). The Friends panel uses a four-seat Steam lobby when signed in. Use -NoSteam for direct IP and for multiple instances on the same machine.

## Ownership and travel

- Master owns shared C++, build rules, config, builds and network tests. Close the editor before building. Use separate logs in Saved and stop game processes before regenerating assets.
- [Orbital](../Orbital/README.md) owns the lobby map, UI, slot allocation, loadout selection and replicated ready state. For direct IP the host opens `/Game/Orbital/Maps/L_Orbital?listen` with up to three IP clients. Solo omits `?listen`. Only the host can select Blackpine or launch. Everyone connected must ready up, including the host.
- After four seconds of descent the server calls `ServerTravel(TEXT("/Game/Blackpine/Maps/L_Blackpine?listen?SeamlessTravel"), true)`. Solo omits both options. Networked travel keeps the listener across maps and recreates controllers and pawns. The server records slots and loadouts before travel and resolves them on possession using a game instance subsystem. Readiness ends at launch. Never call OpenLevel to move the group.
- World Settings leaves GameMode unset. The `L_Orbital` and `L_Blackpine` map prefixes select `/Script/Drey.OrbitalGameMode` and `/Script/Drey.DreyGameMode` respectively.
- [Blackpine](../Blackpine/README.md) owns four PlayerStarts facing the route at Pod Hollow and all mission geometry, collision and markers. GameModeBase chooses an unoccupied start for each 42 cm radius, 96 cm half-height capsule. [Art](../Assets/) owns crew and creature assets. The third-person character uses the animated crew mesh with role-specific gear and slot highlights.

## Build and play

Run these commands from the project root in PowerShell on Windows with UE 5.9 installed.

```powershell
$engine = 'C:\Program Files\Epic Games\UE_5.9\Engine'
$project = (Resolve-Path .\Drey.uproject).Path
$editor = "$engine\Binaries\Win64\UnrealEditor.exe"
& "$engine\Build\BatchFiles\Build.bat" DreyEditor Win64 Development "-Project=$project" -WaitMutex
& $editor $project '/Game/Orbital/Maps/L_Orbital?listen' -game -NoSteam -windowed -ResX=1280 -ResY=720 -log
# Run once per local client, up to three.
& $editor $project '127.0.0.1:7777' -game -NoSteam -windowed -ResX=960 -ResY=540 -log
```

Select Blackpine, ready everyone and launch. Console equivalents are `OrbitalSelect` on the host, `OrbitalReady` on each player, `OrbitalStatus` to check the roster and `OrbitalLaunch` on the host. Walk with WASD, look with the mouse and jump with Space. For a direct traversal test replace the host URL with `/Game/Blackpine/Maps/L_Blackpine`.

## Verification on 12 December 2026

- [x] DreyEditor and Drey Win64 Development compiled. Both levels loaded in editor game mode. Both editor and game now start on Orbital. See the [asset cleanup and build checks](../Archive/Cleanup-2026-12-13.md).
- [x] Solo console test in Archive/Local/Integration/solo1/solo.log. Early launch blocked, ready and descent passed, W and Space moved the character 5.64 m and returned to MOVE_Walking. Tested before the final level pass.
- [x] Local IP, separate UE game processes on this PC. Archive/Local/Integration/local4 confirmed that the fifth player was refused and peer launch attempts left everyone in the bay. Host launch brought all four through descent and back onto port 7777.
- [x] Archive/Local/Integration/move4 confirmed distinct Pod Hollow starts at Y = -750, -250, 250 and 750 cm. Each player jumped and landed. The server observed all four moving 5.63 to 5.68 m. Clients logged an unrelated editor MCP port 8000 conflict. Game networking used port 7777.
- [x] Rendered solo launch via Enter, R and Enter from the default game map. See Archive/Local/Integration/View.log, Arrival.png and Trail.png. This early check predates combat, objectives and extraction. Mission route checks are separate.
- [ ] Stage a Windows Development build. Check the two maps and path-loaded Orbital art. Check the crew, Brood and audio assets. Test a clean Windows machine, review licences and distribute only the staged game.
- [ ] Verify Steam sessions, friends-only access, invitations and transport on separate machines. Direct IP currently provides no friends-only access control.

## Windows staging

Run **Tools/Steam/Package.ps1** in PowerShell to build, cook and verify the [playtest ZIP](../Development/Packaging.md) under Builds/Latest. For direct IP, use Drey.exe /Game/Orbital/Maps/L_Orbital?listen -NoSteam on the host and Drey.exe 127.0.0.1:7777 -NoSteam for a local peer. Substitute the host's LAN address on a trusted network.

## Startup film

The Windows game plays [DreyIntro.mp4](../../Content/Movies/DreyIntro.mp4) on launch. Once the opening map has loaded, press any key or click to skip. The film runs for 38 seconds if left alone. Returning to Orbital does not restart it. For automated Development runs, pass `-NoLoadingScreen` to bypass Unreal's movie player.

[DefaultGame.ini](../../Config/DefaultGame.ini) supplies the movie name without its extension. The Windows player opens the MP4 directly, so keep it in the loose-file staging manifest. The approved cut uses HappyWan Prime footage, Brian's ElevenLabs narration, a Stable Audio 3 Medium orchestral score generated through fal, and a mix of ElevenLabs and in-game effects. Woodland ambience blends into rain before Station 09. The rain fades out by 32.49 seconds. The final brass note and its reverb fade to silence by 32.85 seconds, leaving 150 ms before the Matriarch roar and bass impact. The title briefly trembles. Keep the free-plan ElevenLabs material for non-commercial playtesting and include the [audio credits](../Audio/Credits.txt).

On 16 December 2026 the packaged Windows Development build reached Orbital offline with the approved film. Full playback took 38.2 seconds from movie player initialisation to engine initialisation. Space and left click each skipped the film after the map loaded. All three runs exited with code 0 (full-v5, skip-v5 and mouse-v5). The [CSV profiler shutdown issue](../Orbital/Steam.md) also reproduced with movies disabled. Local logs are in `Archive/Local/Intro/StartupCheck/`.

## Creature death effects

The [mission game state](../../Source/Drey/DreyGameState.h) exposes `PlayCreatureDeath(Origin, bHeadshot, bGallnut)`. Nibbler deaths call it once on the server at the world-space head or body location in centimetres. Heavy enemies use the same cue. Gallnut head hits combine the red burst and luminous green goo.

In Blackpine, open the development console on the host or in solo play. Run these commands in different places to separate the stains.

| Command | Result |
| --- | --- |
| `Drey.PreviewDeath` | Standard red spray |
| `Drey.PreviewDeath headshot` | Wide blood explosion with a dense centre |
| `Drey.PreviewDeath gallnut` | Heavier luminous green droplets and glowing residue |
| `Drey.PreviewDeath headshot gallnut` | Both bursts, green residue |

An unreliable multicast sends the location and two flags. Clients render independently with pooled Niagara systems. A downward trace adds a randomised decal to static ground within 6.5 m. It fades from 12 to 18 seconds. Particles are cosmetic, with no damage, dismemberment or lasting world state.

[Generator](../../Tools/Effects/build_fluids.py) targets UE 5.9 and uses Epic's included Niagara DirectionalBurstLightweight template and a procedural packed mask. The saved assets in `/Game/Effects/CreatureDeath` are hard referenced. To rebuild, close the editor and use the PowerShell variables above.

```powershell
& "$engine\Binaries\Win64\UnrealEditor-Cmd.exe" $project -run=pythonscript "-script=$PWD\Tools\Effects\build_fluids.py" -nullrhi -unattended -nop4 -nosound
```

Verified 13 December 2026 with DreyEditor and Drey Win64 Development builds. Solo offscreen captures in `Archive/Local/Integration/Gore/` show the preview effects at Pod Hollow. A separate headless listen host and one loopback client each logged all four cues once in `Archive/Local/Integration/Gore/Network2/`. This checks event delivery. Rendering on a remote PC and performance under large waves remain untested.
