# Orbital lobby

`/Game/Orbital/Maps/L_Orbital` uses `/Script/Drey.OrbitalGameMode` via the L_Orbital map prefix. Leave World Settings unset. The level contains a login start. Each local game viewport builds the 3D sets at play time, so the level appears empty in edit mode. Both the game and the editor start in Orbital.

For a private Windows [Steam playtest](Steam.md), run Drey with Steam open. Press F for Friends, H to host, I to invite and X in Friends to leave.

## Frontier sets

[OrbitalStage](../../Source/Drey/Orbital/OrbitalStage.cpp) creates the bridge, boarding deck and descent for the local controller. The camera uses the same 16:9 composition as the Slate interface. The sets are cinematic viewpoints with no walking or collision. The original board textures remain available per screen if a required mesh or material is missing or rendering is disabled.

* **Bridge.** A projected spiral and moving orbital paths surround a rotating forest moon. The camera pivots about the chart. The amber reticle and Blackpine label still use the original host-only click targets. The window uses a ray/sphere intersection to render the distant planet's horizon.
* **Ready bay.** Each open capsule has its own crash seat, lit step and hinged hatch. Occupied bays show the assigned suit playing the shared idle animation. Select a vacant pod to open Friends. The top right counts ready players against occupied slots.
* **Loadout.** The fitting room shows the assigned pilot on a lit plinth. Selecting a role equips the same prop as in Blackpine. Only the Medic gets a worn thigh pouch. The pilot shifts their weight and occasionally raises the prop for a look. A separate preview rig keeps the boarding crew free of equipment. Ash, Finch, Rook and Pip each use their own Frontier mesh. Only missing assets fall back to the existing Manny suit. Pod and appearance stay fixed when switching role.
* **Boarding.** Launch locks controls and starts a 3.75-second shot. Each client tracks their own pod as the crew turn, step up to the sill, pivot, sit and seal the hatches. The split hatch and shell must share the original pivot and import scale. The 340 cm bay capsule has a 24 cm step. The seat cushion sits 44 cm above the floor. The stage drives the in-place `A_Board` animation, root motion and hatches from the same replicated arrival time.
* **Descent.** Four 3D pods bank toward the valley. Thruster glow, heat wakes, drifting cloud layers and the camera move independently. The far valley is a static crop of the original artwork. Formation and fade use the final four seconds of the server countdown.

Keep `/Game/Frontier`, `/Game/Orbital/Art` and the Manny assets in packaged builds. The optional cable runs and caged work lights reuse the Laboratory and Blackpine assets. To rebuild the eight procedural materials after changing [BuildFrontierMaterials.py](../../Tools/Orbital/BuildFrontierMaterials.py), use an idle editor queue. The compiler needs a renderer.

```powershell
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = (Resolve-Path .\Drey.uproject).Path
$script = (Resolve-Path .\Tools\Orbital\BuildFrontierMaterials.py).Path
& $editor $project -run=pythonscript "-script=$script" -AllowCommandletRendering -RenderOffscreen -unattended -NoSteam -NoSound -nop4
```

**Verification.** The renderer-enabled UE 5.9 commandlet saved all eight materials and logged `ORBITAL_MATERIALS_OK`. The eight HLSL functions passed separate DXC pixel shader syntax checks. An initial offscreen run rendered the chart, loadout, ready bay and descent. That review led to a darker marine enamel material, revised lighting, pressure struts and cabling, a lit projector and softer vapour. DreyEditor Win64 Development built successfully. Across 600 sampled camera positions, the moon centre stayed within two pixels of the 1600 x 900 board reticle in the projection calculation. For a combined run, check for `Orbital 3D bridge=1 bay=1 flight=1 boarding=1` in the client log. Watch the chart through one camera move. Open Loadout and change roles, check that the suit stays fixed, then return. Ready a peer, check the amber-to-green change and launch. Verify both players see their own capsule as they step inside and the doors close. Check for a clean camera cut, matching capsules at Pod Hollow, and a fresh chart after returning from the mission. The log flag checks asset availability. It does not verify the rendered result.

## Direct IP test

Use the master's combined DreyEditor Win64 Development build. From the project root in PowerShell, launch one host.

```powershell
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$project = (Resolve-Path .\Drey.uproject).Path
& $editor $project '/Game/Orbital/Maps/L_Orbital?listen' -game -windowed -ResX=1280 -ResY=720 -NoSteam
```

Omit `?listen` to run solo. For up to three peers in separate processes run the following line once per peer in the same shell. Substitute the host's LAN address on another PC. Use a trusted network. Direct IP has no friends-only access control.

```powershell
& $editor $project '127.0.0.1:7777' -game -windowed -ResX=960 -ResY=540 -NoSteam
```

1. Click Blackpine on the galaxy table or press Enter as host to take everyone to the drop bay. The chart and drop bay explain that Station 09 has gone silent and the crew must bring its archive core back to orbit. Press M or click Brief on either screen for the missed check-in and visibility warning. With -NoSteam, F or an open pod shows direct IP instructions.
2. L opens Loadout on either screen. Click a role or press 1 through 4. Escape or L closes the panel. Changing roles clears your readiness and keeps your pod. Repeating a selection leaves readiness alone. Loadout shows your assigned suit independently of the role list. In the bay, occupied seats show the matching crew member and the overhead lamps turn green when ready. Labels show live choices.
3. Each connected player including the host clicks Ready Up or presses R. Click again or press R to unready. The host can launch with one to four ready players. A late arrival needs to ready up. A departure frees that pod.
4. Click Launch or press Enter as host. Boarding and descent lock admissions and controls for 7.75 seconds. Seamless ServerTravel preserves the listener and sends the group to `/Game/Blackpine/Maps/L_Blackpine?listen?SeamlessTravel` (solo omits both options). Mission mode supplies new controllers, pawns and starts. The server restores each slot and role on possession and again on return to Orbital. Readiness resets for the next mission.

Console checks use `OrbitalSelect` on the host, `OrbitalReady` on every player, `OrbitalStatus` at any step and `OrbitalLaunch` on the host. Try launching early and from a peer. Both should leave the crew in the bay. The log shows seat numbers from zero and pod state as R for ready, W for waiting and - for vacant.

## Loadouts

| Console command | Role | Equipment | Default slot and highlight |
| --- | --- | --- | --- |
| `OrbitalLoadout 1` | Lead | Burst rifle | 0 Ash, orange |
| `OrbitalLoadout 2` | Scout | Shotgun | 1 Finch, green |
| `OrbitalLoadout 3` | Heavy | Heavy MG | 2 Rook, gold |
| `OrbitalLoadout 4` | Medic | Pulse carbine and medkit | 3 Pip, ice white |

All four players can choose the same role. Every role can complete every objective. The Medic row reads the current Medkit binding from Settings, initially Q. A new slot starts with its default role. The callsign and highlights follow the slot throughout a mission.

[OrbitalGameMode](../../Source/Drey/Orbital/OrbitalGameMode.cpp) accepts changes from the owning controller on the chart and in the bay. Descent locks the selection. The server records player keys and roles by slot at departure. [UDreyCrewManifest](../../Source/Drey/Orbital/DreyCrewComponent.cpp) persists in the game instance for both map changes. The lobby checks occupied seats and the mission checks possessed crew. Direct Blackpine starts get the next available slot and default role. The host has a local key. Peers use the network ID with a player name fallback. Missing, changed or duplicate identities can prevent restoration. Reservations end with the server process.

[UDreyCrewComponent](../../Source/Drey/Orbital/DreyCrewComponent.h) replicates slot and loadout. `GetSuitIndex()` remains the zero-based slot and `GetLoadout()` returns the role for gameplay. A [weathered canvas pouch](../../Tools/Frontier/pouch.py) follows the right thigh only on the Medic. The mount uses the measured outer leg width for each suit. Each role has a [PStudio prop](../Archive/CombatArt.md) attached to the right hand. These attachments are collision-free. The original Manny mesh and material packages are unchanged. The [pose layer](../../Source/Drey/Orbital/DreyCrewAnimInstance.cpp) solves both arms over the gait, retracts the held prop during a roll with the component, and blends back to carry or focus. `GetPulseOrigin()` follows the hand prop tip in world centimetres, falling back to the wrist and then the actor. Shared combat owns hit resolution and healing.

**Handoff**. Source and UE 5.9 API inspection only, plus offline reach calculations using the installed Manny reference skeleton. Across 3,300 combinations of kit, pitch, raise and kick, the Heavy needed up to 4.95 cm of adjustment. Resolving the supporting arm first kept both targets within reach in every sample. This covers reference arm lengths only. These measurements predate the new focused poses. See [integration](../Archive/CombatArt.md) for the runtime checks.

1. In the bay, ready both players. On both machines run `OrbitalLoadout 4`, then `OrbitalStatus`. Expect distinct seat numbers, `pods=WW--` and `roles=MEDIC,MEDIC,-,-`. Ready again and select 4 again. Both should stay ready. Change one role and check only that player loses readiness. Try a launch before and after re-readying.
2. Check `Crew reserved`, `Crew applied` and the returned chart against the original slots and roles. Try duplicate Medics and check the colours differ. Repeat with different roles and a respawn. Check that an attempted selection during descent has no effect.
3. Inspect the hands and prop tips from a peer during walking, steep focus, pulses, sprint and roll. Check pack clearance with the core, the four silhouettes at night, a remapped Medkit label and one selection sound per change.

## Crew reload poses

The shared character supplies `SetReloadProgress(float)` on each rendering machine. A value of -1 means inactive. Values from 0 to 1 drive a single cycle. Gameplay owns timing, capacity, interruption and replication. The [crew component](../../Source/Drey/Orbital/DreyCrewComponent.cpp) keeps focus and pulse animation running under the [upper-body pose](../../Source/Drey/Orbital/DreyCrewAnimInstance.cpp). Cancellation blends out from the last sample over about 0.125 s. A roll takes priority and shortens the blend to about 0.07 s. The existing prop attachment, locomotion clips, lobby controls and layout stay unchanged.

| Role | Capacity | Duration | Motion |
| --- | ---: | --- | --- |
| Lead | 30 | 1.8 s | High salute followed by a helmet nod |
| Scout | 8 | 0.5 s per shell | One dip and rebound per cycle, staying braced across repeats |
| Heavy | 90 | 4.2 s | Settle into a low brace, then lift from halfway at 2.1 s |
| Medic | 24 | 1.3 s | Open palm sweeps upward as the helmet follows |

**Verification**. Offline calculations sampled 1,001 phases per role on the Manny reference skeleton. All 4,004 wrist target pairs were within reach. Scout endpoints matched and the Heavy motion was continuous across 0.5. These checks do not evaluate animated clips, gear clearance or network playback. Orbital ran no Unreal jobs.

**Combined check**. Use the four `OrbitalLoadout` choices above. Watch one complete cycle from the owner and a peer while moving, then interrupt with a roll and check recovery with focus held and released. Check consecutive Scout cycles for a hitch and Heavy interruptions on either side of halfway. Compare normal carry, focus and pulses before and after.

## Settings

Click **[ ESC ] SETTINGS** beside Friends on the chart or in the drop bay, or press Escape. In the mission brief, Friends or Loadout, Escape still goes back. The brief leaves the route and encounters for the crew to discover in [Blackpine](../Campaigns/Blackpine/Valley.md#shared-mission-tracker).

[OrbitalLobby.cpp](../../Source/Drey/Orbital/OrbitalLobby.cpp) passes the lobby widget to [UDreySettings](../../Source/Drey/DreySettings.h) for focus on return. Lobby shortcuts and the controller fallback are blocked while the menu is open. The shared settings subsystem handles closing on descent and travel.

**Integration check pending**. Reviewed the source and shared header only. On both screens, open by mouse and use the keyboard immediately. Repeat after closing the console. Check that R, Enter and panel shortcuts leave the lobby unchanged while in Settings. Close and verify lobby shortcuts resume. Check Escape backs out of each panel, then launch as host while a ready peer has Settings open and confirm the peer sees descent.

## Integration

The lobby uses Slate, SlateCore and InputCore. Runtime gear uses MeshDescription and StaticMeshDescription. Cook both maps and retain `/Game/RetroFuturisticSoldier`, `/Game/Audio` and `/Game/Orbital/Art` or their parents. The four textures load by path. To regenerate the map and refresh the textures from the approved Blackpine board, run `.\Tools\Orbital\Build-Orbital.ps1` from the project root with the editor and build queue idle. It reuses the existing map and only adds a start if absent.

## Directional roll and sprint

The shared character calls [PlayRoll](../../Source/Drey/Orbital/DreyCrewComponent.cpp) once per accepted roll on each rendering machine, with a world direction and a duration of 0.50 s. The [crew animation proxy](../../Source/Drey/Orbital/DreyCrewAnimInstance.cpp) tucks the limbs and spine, turns the pelvis once along that direction and blends back into the running pose or held focus. It uses the existing Manny rig. The capsule, animation root, camera and mesh component transform stay under character control. No new assets, cook changes or RPCs.

The directional blend space runs at normal cadence through 600 cm/s. Higher planar speeds increase the run rate up to 1.33x at 800 cm/s. Faster roll movement cannot push it higher. Jump, fall and land use their original rates.

**Handoff**. Inspected the shared call, Manny bone names and UE 5.9 playback code. No build, editor session or playtest run by Orbital. The roll is procedural with approximate ground clearance. For the combined test, hold Left Shift, roll with Left Ctrl forward, back, sideways and diagonally, and turn the view mid-roll. Check the helmet and boots against the floor from a peer, the upright camera on the owner, and one turn per accepted roll. Release sprint, jump and land, then repeat with focus held to check pose recovery.

## Earlier crew verification

The original [Phase 1 static check](../../Archive/Local/Orbital/Phase1Static.txt) inspected the [Red Mallet pack](../Assets/Packs.md). The [combined Phase 1 results](../Archive/FirstEncounter.md) confirmed editor and game builds, a rendered Finch drop and four retained suits in a different join order. The [Phase 2 pose check](../../Archive/Local/Orbital/Phase2Pose.txt) measured the earlier wrist gesture. Both predate independent loadouts and new gear. [Audio](../../Source/Drey/Audio/DreyAudio.cpp) owns the lobby cues. The [Steam playtest guide](Steam.md) covers invitations and transport.

## Earlier lobby verification, before Phase 1

UE 5.9 saved and reopened L_Orbital with a PlayerStart and imported bridge, bay, crew and descent as 1672 x 941 textures. The commandlet reported zero errors and warnings in `Saved/Orbital/Import.log`. Both the editor and Win64 Development builds passed. The integration solo1 test stayed in the bay on an early launch, then entered descent and spawned a mobile character in Blackpine after readying. That test used the first mission revision. Both final targets include the HUD warning fix and a keyboard shortcut fallback for viewport focus after closing the console.

The local4 test in `Archive/Local/Integration/local4/` replicated four ready slots to one listen host and three loopback peers. The fifth connection received "Server full." Each peer tried launching with everyone ready and remained in the bay. The host launched, all four loaded Blackpine and the four local characters arrived at distinct starts (Y -750, -250, 250 and 750 cm). These were console commands in separate processes on one machine. External LAN and Steam are untested.

On 17 December 2026, an offscreen 1280 x 720 game showed the recovery summary on the [chart](../../Archive/Local/Integration/Discovery/Orbital/Chart.png) and in the [drop bay](../../Archive/Local/Integration/Discovery/Orbital/Bay.png). Pressing M opened the same briefing from the [chart](../../Archive/Local/Integration/Discovery/Orbital/Brief.png) and the [bay](../../Archive/Local/Integration/Discovery/Orbital/BayBrief.png). These local captures used scripted keys.

Offscreen UE 5.9 verification at 1280 x 720 used injected controller keys F, L, 2, M, M, Enter, R, Enter. This opened Friends, switched from Ash to Finch, opened and closed the brief, entered the bay, readied and launched as Finch. Reviewed [chart](../../Archive/Local/Orbital/Chart.png), [friends](../../Archive/Local/Orbital/Friends.png), [loadout](../../Archive/Local/Orbital/Loadout.png), [brief](../../Archive/Local/Orbital/Brief.png), [bay](../../Archive/Local/Orbital/Bay.png), [ready](../../Archive/Local/Orbital/Ready.png) and [descent](../../Archive/Local/Orbital/Descent.png). Captures are local generated files. Physical mouse input and a staged build remain unchecked.
