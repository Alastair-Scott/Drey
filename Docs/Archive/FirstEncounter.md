# Blackpine first encounter

Play from Orbital through the first shared mill wave. Use the [host and client instructions](../Integration/README.md) for UE 5.9 on Windows.

- Master owns shared code, dependencies, builds and playtests. Brood imports, Blackpine save and Audio imports each completed in separate editor slots. Keep builds and running games clear of package writes.
- Mission owns ABlackpineEncounters, spawned once in ADreyGameMode::BeginPlay on authority. Call ADreyNibbler::Spawn(World, Feet, bMutant) in world centimetres. Check for null. Use FleeTo(Feet), BeginTurn(Witness) and IsHostile(). Four harmless animals at Pod Hollow, one reveal per occupied route, one mill wave.
- Art owns UNibblerVisualComponent in Brood. Master creates it on ADreyNibbler, a replicated ACharacter facing +X, 24 cm from origin to feet. The component creates visuals only. UpdatePose(Phase, Elapsed) and GetHeadLocation() use seconds and world centimetres.
- Audio owns DreyAudio::UpdateNibbler(Subject, Phase, Elapsed) and DreyAudio::PlayDeath(World, Origin, bHeadshot, bGallnut). Master calls these locally and cooks /Game/Audio.
- Lobby owns UDreyCrewComponent in Orbital and persistence across absolute server travel. Master creates this component on ADreyCharacter. Keep local play available.

EDreyNibblerPhase in DreyNibbler.h has Forage, Flee, Turn, Chase and Attack. Elapsed is seconds since that phase started on the server. During Turn the animal stares until 1.40 s, then changes over 3.40 s. Crack at 1.40, distorted chitter at 2.40, ambience returns from 4.40. Attack starts at 4.80 and lasts 0.72 s. No camera lock or movement restriction. Keep the trail quiet.

## Controls and scope

Use WASD, mouse and Space. Hold right mouse to narrow the view and left mouse to fire a repeating pulse. Aim at the centre dot. A red cross confirms a hit. Foragers, fleeing squirrels and the first transformation are protected. A hostile Nibbler takes two body hits or one head hit. A bite removes one of five health segments. After the last segment, return to Pod Hollow in three seconds. No restrictions on moving or looking away during the reveal.

The first mill wave is the end of this slice. Relay interactions, the core, heavy enemies, extraction, revives and Steam are later work. Use the [preview commands](../Integration/README.md#creature-death-effects) for Gallnut goo.

## Combined checks

- [x] Win64 Development [editor build](../../Archive/Local/Integration/Phase1/DreyEditor.log) and [game build](../../Archive/Local/Integration/Phase1/Drey.log)
- [x] Solo rendered drop, suit, flee, first turn and damage
- [x] Local listen host and client, shared phase, chase, player health and creature deaths
- [x] Split routes, mill wave and four players on the updated build
- [ ] Staged package and separate machines. [Steam invitations](../Orbital/Steam.md) remain a later task.

## Evidence from 13 December 2026

- The [rendered solo run](../../Archive/Local/Integration/Phase1/View/solo.log) selected Finch in Orbital, descended, restored the suit and walked far enough for a flee. See the [hollow](../../Archive/Local/Integration/Phase1/View/Hollow.png), [watch](../../Archive/Local/Integration/Phase1/View/Watch.png) and [change](../../Archive/Local/Integration/Phase1/View/Change.png). The [sound-synced close-up](../../Assets/Creatures/Rigged/FirstTurn/FirstTurn_Phase1.mp4) is a separate Blender study.
- Unreal loaded 6 Orbital and 33 Blackpine sounds. Cracks, rattle, breath and lunge dispatched at 1.417, 2.430, 3.382 and 4.802 s. The offscreen app reported muted audio. Check the actual mix during foreground play.
- The [final rendered run](../../Archive/Local/Integration/Phase1/ViewFinal/solo.log) went from the watch to the attack in 4.804 s. The shot hit 0.2 s later. The [capture](../../Archive/Local/Integration/Phase1/ViewFinal/Spray.png) shows the bright pulse, red spray and ground stain.
- [Solo combat](../../Archive/Local/Integration/Phase1/Solo/solo.log) recorded a head hit, one four-animal roster, five bites and return at full health after 3 s. The [local squad](../../Archive/Local/Integration/Phase1/Squad/host.log) used a listen host and three clients. Four suits restored in a different join order at distinct starts. Both pairs triggered their respective reveals. Both replicated start times matched in all four processes on this PC. The clients fired. Each process received one headshot cue. The first test ended before the final release.
- The [longer four-player run](../../Archive/Local/Integration/Phase1/SquadFinal/host.log) confirmed one mill warning, 1.5 s lead time, then groups of 3, 3, 3 and 1 at two-second intervals. Each process reported four returns to full health. The host's scripted exit then closed the connections. The clients logged connection loss and returned to Orbital. This was a local IP test without Steam.
- Tests use scripted inputs and the editor-only host command `Drey.PlaceCrew index X Y Z pitch yaw` to skip long walks. Try `Drey.PlaceCrew 0 3840 -6470 928 2.8 -24.6` for the ridge or `Drey.PlaceCrew 0 8746 4290 -420 -13.4 25.34` for a closer creek view. Use a fresh run per solo trail. For the mill use `Drey.PlaceCrew 0 27000 -4100 755 0 20`. The initial walk, detection, mutation, damage and wave logic all run normally.
- The scenery is still a blockout in places and the crew uses unarmed locomotion with a temporary pulse effect. No full-length playthrough or difficulty balance pass yet.

