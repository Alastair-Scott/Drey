# Drey

Four-player co-op for friends on Windows, Unreal Engine 5.9. Start with one player hosting and a single playable Blackpine mission. The reference board is `mockups/Blackpine-v1/Studio.html` and full-resolution art is in `mockups/Blackpine-v1/Art/`. These are design targets. Check the actual project before assuming features exist.

## T3 thread directory

All threads use this same project root. The link suffix is the full thread ID. When starting a new thread at Alastair's request, record its ID and scope here. Reuse the existing owner for follow-up work when possible.

- [Drey 00 | Master \& integration](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:0)
  - ID `thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:0`
  - Shared gameplay and integration. Owns this file, root docs, `Config/`, `Drey.uproject`, build rules, shared C++ and `Docs/Integration/`. Owns `Content/Effects/CreatureDeath/` and `Tools/Effects/` for Niagara gore and decals. Coordinate editor builds, map travel and network testing.
- [Drey 01 | Blackpine mission](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:1)
  - ID `thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:1`
  - Mission layout and encounters. Owns `Content/Blackpine/`, `Source/Drey/Blackpine/`, `Tools/Blackpine/` and `Docs/Blackpine/`. Target map `/Game/Blackpine/Maps/L_Blackpine`.
- [Drey 02 | Orbital lobby](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:2)
  - ID `thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:2`
  - Lobby and ready flow. Owns `Content/Orbital/`, `Source/Drey/Orbital/`, `Tools/Orbital/` and `Docs/Orbital/`. Target map `/Game/Orbital/Maps/L_Orbital`.
- [Drey 03 | Models \& asset packs](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:3)
  - ID `thread:mcp:d2075afa-a264-4d01-9a7a-14b29cb1035b:drey-blackpine-20261212-group01:3`
  - Creature rigs, material correction, scale, player art and free pack research. Owns `Source/Drey/Brood/`, `Assets/Creatures/Rigged/`, `Assets/Characters/`, `Tools/Creatures/GLBs/`, `Content/Brood/`, `Content/RecoveryCrew/` and `Docs/Assets/`. Also owns `Assets/ThirdParty/PolyHaven/`, `Tools/Assets/` and `Content/ThirdParty/PolyHaven/` for the approved CC0 imports.

- [Drey 04 | Music \& sound design](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/mcp:launch:a5c9e12aede2051a5dcf3466573d3e5a94f76f665bbb6ee8d0161f3d3ac84b88)
  - ID `mcp:launch:a5c9e12aede2051a5dcf3466573d3e5a94f76f665bbb6ee8d0161f3d3ac84b88`
  - Music and sound design. Owns `Assets/Audio/`, `Content/Audio/`, `Source/Drey/Audio/`, `Tools/Audio/` and `Docs/Audio/`. Covers adaptive score, ambience, creatures, player and environment sounds, Orbital UI and descent. Track source licences and attribution.

- [Drey 05 | Dynamic rock score](t3-thread://v2/eb05f149-1701-4f25-85ed-fb19c33543bb/94524fc3-54c4-4b3c-8a26-06d1b953de19)
  - ID `94524fc3-54c4-4b3c-8a26-06d1b953de19`
  - Integrates Alastair's music and adaptive crossfades. Coordinate edits in the Audio paths with Drey 04 | reserve build and import time with master.

## Working together

- Work in your own paths. Coordinate shared changes with the master. Use distinct output and log paths under `Saved/`. Avoid concurrent builds or competing writes to the same Unreal packages. Alastair accepts the public visibility of Alastair-Scott/Drey for now. Public visibility alone does not block a requested push or GitHub release. Leave visibility unchanged unless asked. Preserve the current source assets and playable levels. Keep credentials out of Git and check redistribution rights for new third-party assets. Publish only packaged runtime files, player instructions and credits in the Windows ZIP. See README.md for Git LFS and the asset guides.
- Each owner should leave a short status and handoff in their docs folder covering what actually works, how to test it, and remaining integration needs. Use T3 thread reads for current progress.
- Lobby direction proposed for the first pass combines the galaxy table (A) with the ready bay (C). Use the reference crew colours and silhouettes. Mission selection, friends, ready status, launch, pod descent, then the four spawn points at Pod Hollow. No class should be mandatory. The host controls travel. Keep local testing possible without Steam. Distinguish mocked controls from working invitations.
- In Orbital, L opens Lead, Scout, Heavy and Medic loadouts. Keep role and pod separate. Roles can repeat, the pod determines highlights, and switching roles clears ready. Medic uses Q by default. R reloads from unlimited reserves. See `Docs/Systems/Loadouts.md` for combat and test results.
- Mutants, Springheels, Gallnuts and Bulwarks use the grey coats. Preserve the original materials on the `project-baseline` tag. The comparison renders and checksums stay in `Assets/Creatures/Rigged/Coats/`. Nibblers rush, Springheels flank and leap, Gallnuts leave short-lived acid pools at range, and Bulwarks charge with limited steering. Both Bulwarks and the Matriarch lead less than Springheels and commit near contact. Her entrance stays straight. Her airborne Nibblers spread across the runner's path and use a separate live limit.
- Blackpine runs west to east. The cache ridge and foggy creek rejoin at Spillway Mill. Link the two power relays within 20 seconds solo, 14 in a pair or 8 with three or four players. Defend the mill while the bridge lowers for 60 seconds, cross to Station 09, collect the archive core and reach Freight Pad. Survive a 180-second extraction. The Matriarch roars at 24 seconds and charges in at 30. Aim for 12 to 15 minutes. See the annotated route in the board.
- Four Squirrels forage and flee at Pod Hollow. They use the original base model at its authored size and never mutate. A separate Nibbler stops, watches, visibly mutates and attacks on either approach to the mill. Keep the Matriarch at least 6 m tall. See `Docs/Systems/CreatureSizes.md` for runtime sizes. For the first pass, hold the stare for 1.4 seconds, then stretch the transformation over 3.4 seconds before the lunge at 4.8 seconds. Keep the forest almost music-free so the mutation is audible. Three small packs follow each witnessed turn, with a Springheel in the last. Spillway Mill introduces the first sustained wave. Mutated Nibblers then swarm alongside heavier enemies. Mission owns placement, pacing and waves, the model owner handles animation and the transition, audio owns cues, and master owns shared behaviour, combat and replication.
- Keep Blackpine moonlit, misty and dark. Use F to kick and T for white suit torches. Use rain and warm amber or red reflections for wayfinding. Preserve the selected flight log on both outcomes, with per-player kills and special kills. Reveal Matriarch damage only once she appears. Return to Orbital after 18 seconds. See `Docs/Campaigns/Blackpine/Night.md`.
- Phase 2 uses E for either relay, taking or retrieving the core, docking and boarding. The Matriarch is an optional squad bonus. Keep it hidden until she spawns. Credit the squad when she retreats at 40% health. Do not mark the threshold on the health bar. At 180 seconds, unlock the core at the beacon regardless of the bonus. Only the carrier boards for the squad.
- Creature deaths use a burst of blood. Headshots produce a larger explosion of blood and Gallnuts spill luminous green goo. Combine both on a Gallnut headshot. Keep the visuals local to each player and send only the death cue from the server.
- Original inputs in `Assets/Creatures/GLBs/` are read-only. Work from derivatives. All six have around five million triangles each. Check scale and orientation before rigging, scale uniformly, retain embedded UVs and textures, and use measured deformation tests. Skip cosmetic cleanup and real fur. The two Nibbler meshes have different topology. Use `Assets/ConceptReferences/NibblerMultiView-v1/` and `Assets/ConceptReferences/BroodMultiView-v1/` for colour and anatomy.
- Prioritise free, realistic assets suitable for a packaged UE5 game shared with friends. Record the source, current cost, licence, attribution, version and any acquisition steps. Keep third-party source assets separate from distributable game builds. No purchases.

## Housekeeping

- Use `Docs/Campaigns/<campaign>/` for mission flow, `Docs/Systems/` for shared behaviour and `Docs/Development/` for build and test procedures. Keep historical reports under `Docs/Archive/`. The existing map and asset owners keep their production guides.
- Keep original sources, licence records, editable models, art references and the two coat restoration tags. Check Unreal package dependencies, dynamic loads and the cook before retiring content.
- Put repeatable scripts under `Tools/` and focused tests under `Tests/`. Write disposable results under `Saved/`. Preserve unique inputs outside it. Keep unpublished sources and historical test evidence in the ignored `Archive/Local/` folder.
- Package with `Tools/Steam/Package.ps1`. Keep only the verified Windows ZIP, notes and checksum under `Builds/Latest/`. Leave `Build/Windows/PipelineCaches/` in Git. Remove temporary test builds after verification and keep historical releases on GitHub.
