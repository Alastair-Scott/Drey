# Steam invitations for Drey

Research only, 13 December 2026. The current Friends panel documents direct IP. Steam invites, authentication, relays and access restrictions have not been enabled or tested. No purchases or app registration.

## Dependencies

- Use UE's Online Subsystem Steam lobby API for discovery and the **SteamSockets** plugin for the actual peer connection. The installed UE 5.9 tree contains both plugins, Steamworks 1.64 and the Win64 Steam API DLL. The separate SocketSubsystemSteamIP plugin describes itself as lacking NAT punchthrough. Avoid mixing the two drivers.
- Keep the current IP/Null build for solo, LAN and multiple local processes. In a separate Steam build, master enables OnlineSubsystemSteam and SteamSockets, links OnlineSubsystem and OnlineSubsystemUtils for session calls and checks staging of steam_api64.dll. Use the supplied SDK version. Set DefaultPlatformService to Steam, OnlineSubsystemSteam bEnabled, bUseSteamNetworking and bAllowP2PPacketRelay to true. Set GameNetDriver to /Script/SteamSockets.SteamSocketsNetDriver. UE's base config already specifies its SteamSocketsNetConnection. Preserve unrelated drivers. Check the actual driver and identity in the startup log. Fail visibly if the Steam build falls back to IP. Both peers need the same transport.
- For an approved development experiment Epic documents SteamDevAppId 480 (shared Spacewar). Filter by build and a Drey session tag. Never use that ID for distribution or assume a cold invite launches Drey under it. A real Steam launch needs a Drey App ID, launch configuration and access for the test accounts. Use signed-in clients with overlay enabled and separate Windows machines/accounts. Keep development steam_appid.txt out of Steam depots. No credentials belong in this repo.

## Implementation sequence

1. Add a dedicated session service as a game instance subsystem. Bind OnSessionUserInviteAccepted during initialization, before the lobby UI appears. Unbind delegates on shutdown and complete each async request once. A successful Steam login, existing named lobby, valid listen driver and working overlay should gate the invite affordance.
2. Host Orbital as a listen server. Create NAME_GameSession with four public connection slots **including the host**, zero private slots, bIsLANMatch false, bUsesPresence and bUseLobbiesIfAvailable both true, bShouldAdvertise true, bAllowInvites true, bAllowJoinViaPresenceFriendsOnly true and bAllowJoinInProgress true while forming the squad. UE 5.9 checks that presence and lobby flags match. The friends-only flag maps an advertised lobby to k_ELobbyTypeFriendsOnly. Verify host friendship or invitation and authenticated membership during admission as well if restricting entry to the host's friends. The existing four-seat check only enforces capacity.
3. In Orbital Friends, call IOnlineExternalUI::ShowInviteUI for the local user and NAME_GameSession. Only report that the invitation UI opened. Show a player in a pod after authoritative PostLogin. Retain the offline explanation for disabled Steam or an unavailable overlay.
4. Handle both a running game's GameLobbyJoinRequested_t and a cold +connect_lobby launch through the OSS invite delegate. Validate the result, Drey tag, build, phase and capacity. Leave any previous session cleanly before JoinSession. On success use GetResolvedConnectString then ClientTravel to that address. Clear failed joins, timeouts and cancellations and allow retry.
5. Before descent lock new joins with UpdateSession and bAllowJoinInProgress false. Keep the named lobby through absolute ServerTravel. Distinguish reconnecting members from new joiners at Blackpine. Check that session registration and network IDs survive reconnect, especially with the listen host. Restore joinability if launch fails. Destroy the session on host exit and return clients to Orbital on disconnect.

## Acceptance checks

Run a staged build with two accounts on separate networks, then four. Verify overlay disabled, cold and warm acceptance, wrong build, non-friend, duplicate join, full party, late join during drop, distinct retained suits after travel, host quit and rehosting. Confirm the actual Steam connection and relay path in the logs. Repeat the IP build with Steam closed. Log only non-sensitive state and result codes.

## Evidence

- [Epic Steam subsystem](https://dev.epicgames.com/documentation/en-us/unreal-engine/online-subsystem-steam-interface-in-unreal-engine) and [Steam Sockets](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-steam-sockets-in-unreal-engine)
- [Valve lobby invitations](https://partner.steamgames.com/doc/features/multiplayer/matchmaking), [overlay](https://partner.steamgames.com/doc/features/overlay) and [initialization and App ID handling](https://partner.steamgames.com/doc/sdk/api)
- Installed UE 5.9 OnlineSubsystemSteam sources under Engine/Plugins/Online/OnlineSubsystemSteam/Source/Private. See OnlineSessionAsyncLobbySteam.cpp lines 71, 448 and 658 for privacy and admission, OnlineExternalUIInterfaceSteam.cpp line 68 for the overlay, and OnlineSessionInterfaceSteam.cpp lines 230, 862, 1123, 1298 and 1580 for settings, invitation handling and connect strings. SteamSocketsModule.cpp under Engine/Plugins/Runtime/Steam/SteamSockets checks game process and provider availability.
