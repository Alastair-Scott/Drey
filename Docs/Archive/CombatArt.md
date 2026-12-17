# Blackpine combat art

All three packs were claimed at ?0 on 13 December 2026 through Fab in Epic Games Launcher. The [Fab Standard licence](https://www.fab.com/eula) permits modification and distribution in a game. No credit is required. Keep the source repository private, share source only with project collaborators and distribute the cooked game to players.

| Pack | Launcher selection | Installed subset |
| --- | --- | --- |
| [PStudio Sci Fi gunpack](https://www.fab.com/listings/3166deb2-8c4a-4a74-b56d-30f6ea6cc339) | UE 5.8, v1.0 | 106 packages in `/Game/Pack`. Four skeletal props, their skeletons, physics and surfaces. |
| [Night447 Studios NEON WEX Free Muzzle Flash FX](https://www.fab.com/listings/f81d7b34-525f-4700-9794-cb436a71dfb0) | Personal, UE 5.8, v2.2 | 31 packages in `/Game/NW_MuzzleFX`. Four flash systems with smoke and their dependencies. |
| [Epic Games Niagara Examples Pack](https://www.fab.com/listings/0e188eca-4e54-4fb2-a9ed-d8b8a565e600) | UE 5.7 | 87 packages in `/Game/NiagaraExamples`. Tracer ribbon and concrete, metal and wood impacts. |

## Rebuilding the subset

1. Add the three packs to an empty UE 5.9 staging project. In the Launcher use Show all projects and select the engine versions above. The installed roots preserve the original case and spelling.
2. Use the four skeletal mesh references in [DreyCrewComponent](../../Source/Drey/Orbital/DreyCrewComponent.cpp) and eight systems in [DreyCharacter](../../Source/Drey/DreyCharacter.cpp) as seeds. Include recursive hard and soft package dependencies from the Asset Registry under /Game. Exclude sample maps. Copy the subset to a separate scratch project at `Saved/Integration/CombatArt/Finish/Finish.uproject` with PythonScriptPlugin and EditorScriptingUtilities enabled.
3. Run [finish_gear.py](../../Tools/Effects/finish_gear.py) with UE 5.9's PythonScript commandlet, `-AllowCommandletRendering -RenderOffscreen`. This caps source texture dimensions at 2048 on the PStudio copies and adds the DreyStripe paint parameter to 14 opaque materials. Normal maps, roughness, wear and transparent details stay in place. Leave the full-resolution staging project intact.
4. With Drey closed, verify and copy only those package paths to Content. The initial 224 copies matched their staging SHA-256 hashes. The prop references are hard references. The effects load at BeginPlay so Unreal's Chaos Niagara module has registered. [DefaultGame.ini](../../Config/DefaultGame.ini) includes their two folders in cooks.

## Runtime

The crew component uses the existing hand pose and slot colour. The visual props use their reference pose with collision disabled. The host still resolves damage. Each rendering machine uses the existing shot message and probes a short distance around the reported world hit to find its surface. This uses Blackpine's mesh names and hidden trunk colliders. Mixed materials on one merged mesh share one response. Unknown geometry uses the stone response. The Scout draws all 13 pellet trails beyond 30 cm from the muzzle. Each shot shows up to three world impacts and a separate wound burst on the first creature hit.

## Verification on 13 December 2026

- The UE 5.9 staging material pass saved 14 finishes with zero errors or warnings. The art is about 307 MiB in the source tree. Packaged size has not been measured.
- The solo runs went through Orbital selection and descent. [Lead](../../Archive/Local/Integration/CombatArt/FinalLead/Frame269.png), [Scout](../../Archive/Local/Integration/CombatArt/FinalScout/Frame353.png), [Heavy](../../Archive/Local/Integration/CombatArt/Sight/Frame353.png) and [Medic](../../Archive/Local/Integration/CombatArt/FinalMedic/Frame269.png) show the raised poses. These captures predate the final change to attach flashes to the moving hand. All four logs exercised wood, stone and metal. On the Lead pass the eight Niagara systems finished compiling by frame 183, ahead of the first shot at frame 266.
- To repeat, use OrbitalLoadout 1 through 4 in the lobby. Focus on the rocks at the Pod Hollow fork and the wet freight deck. In an editor game, use `Drey.PlaceCrew 0 2000 250 180 0 0` for a tree and `Drey.PlaceCrew 0 62000 6500 822 -19 90` for the deck. With LogTemp Verbose, compare Drey fire and Drey FX entries on the host and peer.
- The final Win64 Development [editor](../../Archive/Local/Integration/CombatArt/EditorAttached.txt) and [game](../../Archive/Local/Integration/CombatArt/GameAttached.txt) builds passed. The editor build still reports the engine Fab plugin's ToolsetRegistry dependency warning.
- [Listen host](../../Archive/Local/Integration/CombatArt/Attached/host.log) and [client](../../Archive/Local/Integration/CombatArt/Attached/client.log) on loopback selected Heavy and Scout and travelled to Blackpine. Both recorded all ten Scout flashes. The client recorded 33 Heavy flashes before its scripted exit. The host continued firing after the client left. [The side view](../../Archive/Local/Integration/CombatArt/Attached/Host812.png) shows the Scout flash aligned with the raised prop. Both processes exited normally with no logged errors. An earlier run had an editor HTTP port conflict, resolved by giving the test processes separate ports.
- Scope is editor games on one PC. Four-player performance, a packaged build, remote machines and Steam remain untested. The presentation uses static reference poses for the props. Their internal pieces have no independent animation.

## Creature wounds, 15 December 2026

The host sends the remaining health fraction and the latest impact relative to the creature. Each viewer projects that line through the nearest bone into the rest pose and retains up to three marks. A Scout shell leaves one mark per victim, favouring head hits. A grazed hit sphere can miss the visible mesh. Rapid hits between network updates can share a mark. Late arrivals see the current stain and the latest mark.

As health falls, irregular wet patches spread across both the skin and the close-up guard hairs. The final mark travels with the death cue and the ragdoll and resting body inherit the stains. The Matriarch stays relevant to all clients and uses her full health at spawn as the denominator.

The [UE 5.9 material pass](../../Archive/Local/Integration/Wounds/coat1.log) compiled and saved all five enemy coats and the shared guard hair material. To rebuild, run [build_wounds.py](../../Tools/Effects/build_wounds.py) with the PythonScript commandlet and `-AllowCommandletRendering -RenderOffscreen` after any coat or hair reimport. For a visual check, hit a Bulwark in several places with the torch on, watch it turn, then compare the resting body on both host and client. Toggle `Drey.Fur 0` and `Drey.Fur 1` at close range to check both layers.
