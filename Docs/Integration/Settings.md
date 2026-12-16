# Flight Log settings

Press **Esc** on the Orbital chart, in the ready bay or in Blackpine. Close the brief, friends or loadout panel first. Solo missions pause. In a hosted mission the clock keeps running. Descent and the Flight Log discard pending changes and take over the screen.

The first tab is [Session](../../Saved/Integration/Phase10/Menu/Session.png). Choose Resume, Return to Lobby or Exit Game. Returning from Blackpine as host takes the whole crew back to Orbital. A guest leaves the session for a local lobby. Return and Exit both ask for confirmation. In Orbital only Resume and Exit are shown.

Use the mouse, Tab or 1 to 5 to switch tabs. Use the arrows to select and adjust a row. **Enter** selects the highlighted Session action. In a settings tab it applies the draft. **Esc** cancels the current prompt or discards the draft. **R** restores just the current tab after confirmation. Apply to save.

- Keybinds covers 14 mission actions including Kick on F, Torch on T, Medkit on Q and Reload on R. Profiles saved before Kick reset to the default controls. Apply to save new bindings. Other preferences stay in place. Click a row or press Space, then press a key or mouse button. Confirm a [swap](../../Saved/Integration/Settings/Final/Swap.png) if needed. Delete or the curved arrow resets one action. Escape, the console key, F11 and wheel scrolling stay reserved.
- [Gameplay](../../Saved/Integration/Settings/Final/Gameplay.png) adjusts both look axes, mouse and focus sensitivity, field of view, camera shake and sprint mode. Both inversion switches default to off. The capture shows an inverted test profile.
- [Graphics](../../Saved/Integration/Settings/Final/Graphics.png) covers display, resolution, frame cap, VSync, presets, shadows, textures, fog, reflections and motion blur. Borderless uses desktop resolution. Display changes revert after 15 seconds without confirmation. Fog quality changes grid resolution while retaining the mission lighting.
- [Audio](../../Saved/Integration/Phase10/Menu/Audio.png) previews Master, Ambience, Music and SFX immediately. Ambience starts at 40% and the other channels at 100%. Existing saved levels are respected. Cancel restores the saved levels.

[Preferences](../../Source/Drey/DreySettings.cpp) use the local `[Drey.Settings]` section of `GameUserSettings.ini`. Unreal's game user settings store standard video options. The [Slate menu](../../Source/Drey/DreySettingsMenu.cpp) keeps a draft for one local player. Each world reloads saved preferences and each new local pawn reapplies the bindings.

## Session checks, UE 5.9

- [Solo](../../Saved/Integration/Phase10/Menu/solo.log) paused on Escape. Cancelling the [return prompt](../../Saved/Integration/Phase10/Menu/Confirm.png) stayed in Blackpine. The fresh profile showed Master 100%, Ambience 40%, Music 100% and SFX 100%. Confirming Return opened Orbital. Confirming Exit there closed the process.
- The [listen host](../../Saved/Integration/Phase10/Net/host.log) returned both players through seamless travel. The [peer](../../Saved/Integration/Phase10/Net/peer.log) saw both seats in Orbital with Lead and Scout retained.
- In a separate loopback session the [guest](../../Saved/Integration/Phase10/Guest/peer.log) used Escape and returned to a solo lobby. The [host](../../Saved/Integration/Phase10/Guest/host.log) remained in Blackpine with two kills and both settled bodies visible. Both runs used direct IP on one PC with Steam off.
- Both Win64 Development targets built after removing the input driver. The [packaged game](../../Saved/Integration/Phase10/Play.log) started with a new profile, travelled from Orbital into Blackpine with Steam disabled and exited cleanly. Both maps logged the same 100/40/100/100 mix.

## Earlier settings checks, UE 5.9

Offscreen game runs used isolated user directories. The temporary Slate input driver was removed after these checks. Both [DreyEditor](../../Saved/Integration/Settings/DreyEditor.log) and [Drey](../../Saved/Integration/Settings/Drey.log) then built successfully for Win64 Development. The editor build still reports the Fab plugin dependency warning.

- [Solo](../../Saved/Integration/Settings/Final/play.log) exercised conflict swap, single reset, rebinding Interact to G, inversion, FoV, level changes and travel. The [relay prompt](../../Saved/Integration/Settings/Final/Prompt.png) showed G and the relay responded. Opening [Settings](../../Saved/Integration/Settings/Final/Mission.png) paused play, then Escape restored viewport focus.
- A [fresh process](../../Saved/Integration/Settings/Audio/play.log) loaded the saved options. Both [manual revert](../../Saved/Integration/Settings/Audio/Reverted.png) and [timeout](../../Saved/Integration/Settings/Timed/Timeout.png) restored 1280 x 720 from 1280 x 1024. [Restoring defaults](../../Saved/Integration/Settings/Timed/play.log) returned Interact to E, both axes to normal, FoV to 85 and all levels to the previous default of 100%.
- The [Blackpine mixer recording](../../Saved/Integration/Settings/Isolated/Saved/Audio/Mixer-30936-73A5CD974FD139EB36587EB712B70E3B.wav) isolates Music, SFX and Ambience in turn. The settled portions of the Music, SFX and Master mute intervals contained only zero samples. Cancel restored the mix. The [Orbital recording](../../Saved/Integration/Settings/Profile/Saved/Audio/Mixer-40544-73BB1A6E481E4F2F3579D9807566569C.wav) also verified Ambience mute and restore.
- A [listen host](../../Saved/Integration/Settings/Wipe/play.log) kept running with the menu open, displayed the [Flight Log](../../Saved/Integration/Settings/Wipe/Outcome.png) on defeat and returned to Orbital. In a second test both [host](../../Saved/Integration/Settings/Peer/Host.log) and [client](../../Saved/Integration/Settings/Peer/Client.log) joined Blackpine over loopback. Descent closed the client's [unapplied mute](../../Saved/Integration/Settings/Peer/Edited.png). The client loaded Master at 100%, reopened Settings during play and regained viewport focus. This run used disabled sound. The second editor's optional MCP listener could not bind port 8000. Game traffic used port 17857.

Physical fullscreen switching, hardware audio output, separate PCs, Steam and a packaged build remain unverified for this change.
