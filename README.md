# Drey

Windows co-op prototype for Unreal Engine 5.9.

## Play Blackpine

Follow the [host, client and build instructions](Docs/Integration/README.md). For a [private Steam playtest](Docs/Orbital/Steam.md), start Drey on each PC, then press F, H and I on the host to invite friends. Use -NoSteam on every PC for LAN play. Select Blackpine, have everyone ready up, then launch. In the valley, use WASD, mouse and Space. Hold right mouse to focus and left mouse to fire. Use E for objectives. See the [Blackpine mission](Docs/Integration/Phase2.md) for controls and testing.

## Creature reviews

Verified on 12 December 2026:

- Unreal Engine 5.9.0 installed and registered with Epic Games Launcher.
- Visual Studio Community 2022 updated to 17.14.37930.15, with MSVC 14.44.35230 and Windows SDK 10.0.26100. No reboot required.
- `DreyEditor Win64 Development` C++ build passed.
- Four skeletal meshes and 24 animation sequences imported into Unreal. Mesh scale, skeleton assignments and clip lengths passed the importer checks.
- Review level saved at `/Game/CreatureLab/CreatureLab` and selected as the editor startup map.

Open `Drey.uproject` in Unreal. The Content Browser has the creatures under `Content/Creatures`, with their animation sequences in each creature's `Animations` folder. Press Play in the review level to see the saved idle animations, or open an animation sequence to preview a specific clip.

[Engine/import report](Saved/EngineSetup.json) and [detailed creature import report](Saved/CreatureImportReport.json) record the observed setup. This verification used the headless editor; a rendered in-engine performance check has not been done.

## Creature sources

See [the creature pack](Assets/Creatures/README.md) for the four editable Blender models, skeletal FBXs and six animation clips per creature. These are procedural gameplay blockouts, with the final horror sculpt, textures, fur and dismemberment still to make.

## Build and import

Close the Unreal editor before running the importer. From PowerShell:

```powershell
.\Tools\Unreal\Import-Creatures.ps1
```

The script builds the editor module, imports each caste onto its own skeleton and checks animation durations and mesh bounds. The generated review map is `/Game/CreatureLab/CreatureLab`, with import details in `Saved/CreatureImportReport.json` and the engine log in `Saved/Logs/CreatureImport.log`.

The scene is an asset review space. It does not implement the mission or combat. Source assets stay under `Assets/Creatures`; Unreal assets go under `Content/Creatures`.

## Source control

The [private repository](https://github.com/Alastair-Scott/Drey) uses Git LFS. Install Git LFS before cloning, then run `git lfs pull` in the checkout. Generated builds, caches, logs and per-machine Unreal overrides are ignored. Keep the project private because it contains licensed assets. Share only a packaged game after checking the [asset terms](Docs/Assets/Packs.md).

Blackpine, Orbital and the original CreatureLab review are in the checkout. The optional earlier [Nibbler V2 study](Assets/Creatures/NibblerV2/README.md) has two files over GitHub's LFS file limit. Its 190 binary files live in a split 7-Zip archive on the [project baseline release](https://github.com/Alastair-Scott/Drey/releases/tag/project-baseline). The checkout retains its previews, scripts and [SHA-256 manifest](Docs/Integration/NibblerV2.sha256). To restore it, download all parts into one folder, check them against SHA256SUMS.txt and extract NibblerV2.7z.001 into the project root with 7-Zip while Unreal is closed. The restored study binaries stay local and are ignored by Git. Save any later study revisions separately.

## Actual animation previews

These short renders play the source rigs' Run actions:

- [Nibbler](Saved/CreaturePreviews/Nibbler-Run.mp4)
- [Razorback](Saved/CreaturePreviews/Razorback-Run.mp4)
- [Spitter](Saved/CreaturePreviews/Spitter-Run.mp4)
- [Dreadnought](Saved/CreaturePreviews/Dreadnought-Run.mp4)

They can be regenerated with Blender using `Tools/Unreal/render_creature_preview.py`. They are in-place motion studies rather than finished locomotion.
