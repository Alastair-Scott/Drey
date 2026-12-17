# Local working archive

The ignored Local folder preserves production sources and evidence that previously lived beside Unreal's generated data. Keep a private backup of it. Git and Git LFS cannot restore these local originals. None of these files is required to build the game from a checkout.

- **Intro** holds source footage, score, narration, edit scripts and intermediate mixes. Keep the earlier cuts together. For example, Cinematic-v5 reads Cinematic-v4 and ScoreTail-v1 reads Auditions-v1. The current game uses [the finished movie](../Content/Movies/DreyIntro.mp4).
- **Audio** includes the editing environment and audition exports. The [Springheel mix](../Tools/Audio/springheel.py) also reads a local extraction recording in Local/Integration/Night/Optional/solo/Saved/Audio.
- **Brood**, **Blackpine**, **Frontier** and **PackImport** contain previous staging projects, source studies, import records and map generation inputs. Preserve them for reference. Use the [asset guides](../Docs/Assets/README.md) to regenerate intermediates. For a historical tool that requires an old stage, copy the specific stage from Local to the equivalent path under Saved in a clean workspace first. Avoid writing back into the archive.
- **Integration**, **Orbital**, **PerfPass** and **Playtests** hold historical logs, selected captures, benchmarks, release notes and one-off scripts. Some old scripts assume an earlier game revision. Use the [maintained checks](../Tests/README.md) for current work.

Links into Local in the project notes open on the original workstation. They are intentionally absent from public clones. The important conclusions are recorded in the guides. The archive excludes old ZIPs, extracted builds, large unreferenced frame sequences and generated registry caches.

The versioned [Ash comparison](../Assets/Archive/Ash/README.md), [original model](../Assets/Frontier/Originals/Ash.glb) and [historical design notes](../Docs/Archive/) live separately from these machine-local files.
