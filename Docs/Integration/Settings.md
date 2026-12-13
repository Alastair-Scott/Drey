# Flight Log settings

Press **Esc** on the Orbital chart, in the ready bay or in Blackpine. Close the brief, friends or loadout panel first. Solo missions pause. In a hosted mission the clock keeps running. Descent and the Flight Log discard pending changes and take over the screen.

Use the mouse, Tab or 1 to 4 to switch tabs. Use the arrows to select and adjust a row. **Enter** applies all tabs. **Esc** cancels the current prompt or discards the draft. **R** restores just the current tab after confirmation. Apply to save.

- [Keybinds](../../Saved/Integration/Arsenal/Final/Keys.png) covers 12 mission actions including Medkit on Q. Click a row or press Space, then press a key or mouse button. Confirm a [swap](../../Saved/Integration/Settings/Final/Swap.png) if needed. Delete or the curved arrow resets one action. Escape, the console key, F11 and wheel scrolling stay reserved.
- [Gameplay](../../Saved/Integration/Settings/Final/Gameplay.png) adjusts both look axes, mouse and focus sensitivity, field of view, camera shake and sprint mode. Both inversion switches default to off. The capture shows an inverted test profile.
- [Graphics](../../Saved/Integration/Settings/Final/Graphics.png) covers display, resolution, frame cap, VSync, presets, shadows, textures, fog, reflections and motion blur. Borderless uses desktop resolution. Display changes revert after 15 seconds without confirmation. Fog quality changes grid resolution while retaining the mission lighting.
- [Audio](../../Saved/Integration/Settings/Final/Half.png) previews Master, Ambience, Music and SFX immediately. All start at 100% to preserve the existing mix. Cancel restores the saved levels.

[Preferences](../../Source/Drey/DreySettings.cpp) use the local `[Drey.Settings]` section of `GameUserSettings.ini`. Unreal's game user settings store standard video options. The [Slate menu](../../Source/Drey/DreySettingsMenu.cpp) keeps a draft for one local player. Each world reloads saved preferences and each new local pawn reapplies the bindings.

## UE 5.9 checks, 13 December 2026

Offscreen game runs used isolated user directories. The temporary Slate input driver was removed after these checks. Both [DreyEditor](../../Saved/Integration/Settings/DreyEditor.log) and [Drey](../../Saved/Integration/Settings/Drey.log) then built successfully for Win64 Development. The editor build still reports the Fab plugin dependency warning.

- [Solo](../../Saved/Integration/Settings/Final/play.log) exercised conflict swap, single reset, rebinding Interact to G, inversion, FoV, level changes and travel. The [relay prompt](../../Saved/Integration/Settings/Final/Prompt.png) showed G and the relay responded. Opening [Settings](../../Saved/Integration/Settings/Final/Mission.png) paused play, then Escape restored viewport focus.
- A [fresh process](../../Saved/Integration/Settings/Audio/play.log) loaded the saved options. Both [manual revert](../../Saved/Integration/Settings/Audio/Reverted.png) and [timeout](../../Saved/Integration/Settings/Timed/Timeout.png) restored 1280 x 720 from 1280 x 1024. [Restoring defaults](../../Saved/Integration/Settings/Timed/play.log) returned Interact to E, both axes to normal, FoV to 85 and all levels to 100%.
- The [Blackpine mixer recording](../../Saved/Integration/Settings/Isolated/Saved/Audio/Mixer-30936-73A5CD974FD139EB36587EB712B70E3B.wav) isolates Music, SFX and Ambience in turn. The settled portions of the Music, SFX and Master mute intervals contained only zero samples. Cancel restored the mix. The [Orbital recording](../../Saved/Integration/Settings/Profile/Saved/Audio/Mixer-40544-73BB1A6E481E4F2F3579D9807566569C.wav) also verified Ambience mute and restore.
- A [listen host](../../Saved/Integration/Settings/Wipe/play.log) kept running with the menu open, displayed the [Flight Log](../../Saved/Integration/Settings/Wipe/Outcome.png) on defeat and returned to Orbital. In a second test both [host](../../Saved/Integration/Settings/Peer/Host.log) and [client](../../Saved/Integration/Settings/Peer/Client.log) joined Blackpine over loopback. Descent closed the client's [unapplied mute](../../Saved/Integration/Settings/Peer/Edited.png). The client loaded Master at 100%, reopened Settings during play and regained viewport focus. This run used disabled sound. The second editor's optional MCP listener could not bind port 8000. Game traffic used port 17857.

Physical fullscreen switching, hardware audio output, separate PCs, Steam and a packaged build remain unverified for this change.
