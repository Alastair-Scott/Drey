# Steam playtest

Use the Windows Development package only for personal, non-commercial testing. App ID 480 belongs to Valve's Spacewar sample and is shared by developers. Steam can show Spacewar in the friends list. Register a Drey App ID before shipping. The [music and effects credit](../Audio/Sources.md) travels with the ZIP.

## Connect

1. Extract the full ZIP locally on each PC. Each player signs in to a different Steam account with the overlay enabled. Everyone should be a Steam friend of the host.
2. Everyone starts Drey.exe first. Remain in Orbital until invited. A cold invite can open Spacewar instead.
3. The host opens Friends with F, hosts with H and presses I to open Steam's invitation window. Guests accept in Steam while Drey is open. Returning players should leave any previous lobby first.
4. Esc closes Friends. Choose a role with L. The host selects Blackpine with Enter. Everyone readies with R, then the host launches with Enter. X in Friends closes the lobby for the host or leaves it for a guest. There is no host migration.
5. For a trusted LAN, use Drey Offline.cmd on all PCs. See [the direct IP steps](README.md). No Steam identity checks apply to this mode.

## Build

From the project root in Windows PowerShell with UE 5.9 installed:

~~~powershell
.\Tools\Steam\Package.ps1
~~~

The [packager](../../Tools/Steam/Package.ps1) builds editor and game, cooks the two maps and path-loaded assets, stages IoStore containers and tests the ZIP before replacing the previous copy in [Builds/Latest](../Development/Packaging.md). It only packages staged runtime files, cooked containers and [player instructions](../../Tools/Steam/Playtest.txt). It checks for per-machine config files and the Steam API DLL. Leave source art, test logs and raw audio out of the ZIP. The development Steam subsystem creates its temporary app ID file at launch.

## Runtime

- [UDreySteam](../../Source/Drey/DreySteam.cpp) owns the named session across worlds. The host starts a SteamSockets listen server and creates a Steam friends-only lobby with four public slots including the host. The overlay handles sending invitations. No API key is needed.
- Accepting a running-game invite checks the DREYBUILD tag, engine build ID, owner friendship, lobby settings and capacity. Bump DreyBuild on incompatible playtest releases. Joining checks the actual lobby owner and restricts the travel address to that owner's Steam P2P endpoint. On admission the host compares the remote SteamSockets identity with the Unreal login ID, checks friendship and requires Steam lobby membership.
- Launch closes admissions. Networked travel uses ?listen?SeamlessTravel so Steam never has to rebind the same P2P port while the old socket is closing. Returning to Orbital assigns the seats again and reopens the lobby. Network errors clear the guest session. A failed or expired join can be retried from solo Orbital.
- The engine must finish registering Niagara stateless emitter templates before loading the cooked creature effects. Load them at mission start and retain their directory in DefaultGame.ini. The crew's runtime geometry supplies texture density metadata because the packaged game skips the editor pass.

## Packaged checks on 13 December 2026

Both Development targets built with UE 5.9. Extracted the Windows ZIP to a clean directory and started the top-level executable. A regular window reported Steam online, App ID 480, overlay enabled and a four-seat friends-only lobby listening through SteamSockets on port 7777. Steam reported relay availability. The regular Steam and offline windows both exited with code 0.

The [Steam host](../../Archive/Local/Integration/Steam/PackedSteam/Hosted.png) closed and recreated the lobby, launched Blackpine and [returned to Orbital](../../Archive/Local/Integration/Steam/PackedSteam/Return.png). A separate two-process direct IP test kept Lead and Medic in their original seats on [return](../../Archive/Local/Integration/Steam/PackedIP/ClientReturn.png). Both tests requested the return via server travel to exercise the transition without playing a full mission.

The scripted runs reached engine shutdown without logged errors, then returned 777003. This also happened with the CSV profiler scheduling only quit. Closing the window normally and an immediate console quit without CSV both returned 0. The overlay reports disabled during offscreen rendering.

One Steam account was available. No invitations were sent. The next check needs a friend on another PC to accept an invite, play through the mission, return to Orbital and verify disconnect handling. Relay availability alone does not prove an internet game connected.

## Evidence

- [Epic Steam subsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/online-subsystem-steam-interface-in-unreal-engine) and [Steam Sockets](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-steam-sockets-in-unreal-engine)
- [Valve lobby invitations](https://partner.steamgames.com/doc/features/multiplayer/matchmaking), [overlay](https://partner.steamgames.com/doc/features/overlay) and [initialization and App ID handling](https://partner.steamgames.com/doc/sdk/api)
- Installed UE 5.9 OnlineSubsystemSteam sources under Engine/Plugins/Online/OnlineSubsystemSteam/Source/Private. See OnlineSessionAsyncLobbySteam.cpp lines 71, 448 and 658 for privacy and admission, OnlineExternalUIInterfaceSteam.cpp line 68 for the overlay, and OnlineSessionInterfaceSteam.cpp lines 230, 862, 1123, 1298 and 1580 for settings, invitation handling and connect strings. SteamSocketsModule.cpp under Engine/Plugins/Runtime/Steam/SteamSockets checks game process and provider availability.
