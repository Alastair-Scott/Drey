# Blackpine project cleanup

13 December 2026, starting from commit `777c06a`. The Steam playtest still points to that build. Both the editor and game now start on Orbital.

## Scope

Removed the original four procedural blockouts, the anatomy and groom studies, their Unreal review levels, review actor, import tools, previews and local-only binaries. The optional split Nibbler V2 archive was removed from GitHub. Git history alone cannot reconstruct those untracked binaries. Keep the `project-baseline` tag for [coat restoration](../Assets/Coats.md).

The six original GLBs, editable rigs, current textures, runtime clips, map generators, art references and licensing records remain. The [asset inventory](../Assets/Meshes.csv) covers installed crew and environment imports. Earlier catalogue reports describe the original evaluations. The numbered Blackpine passes still share generators and validation code. The heavy rig studies still supply the source for the current creature animation pipeline.

## Checks

- Scanned hard and soft Unreal package dependencies before and after cleanup. Started from both maps, gameplay loads and dynamically selected sound, creature and lobby assets. Cross-checked with the previous Windows staging manifest. Kept eight editor dependencies that the Windows cook omits.
- The [fresh scan](../../Saved/Integration/Cleanup/After.log) found 727 project packages and no unresolved project references. Both [editor](../../Saved/Integration/Cleanup/DreyEditor.log) and [game](../../Saved/Integration/Cleanup/Drey.log) Win64 Development builds passed.
- The [Windows cook](../../Saved/Integration/Cleanup/Cook.log) succeeded with one warning from explicitly disabling Steam. The staged game contained 719 project packages, down from 748. The differences were 15 unused crew material presets, one dash clip, two superseded Matriarch clips and 11 sounds. No other previously cooked project package was lost.
- A [packaged local host](../../Saved/Integration/Cleanup/Play.log) opened Orbital, selected Blackpine, readied, launched, entered the mission with the Lead loadout and exited normally. Orbital loaded three sounds and Blackpine loaded 72. This short run used offline audio rendering and direct IP. It did not exercise remote Steam play or the full mission.
- All 77 source WAVs reproduced byte for byte in isolation. The six audition checks, combat mix and both finale mix checks passed. The [coat switcher](../../Tools/Creatures/GLBs/Coats/styles.py) verified the original materials in dry-run mode.
- The revised Fab selection matched all 223 required native packages using the recorded sample inventories and live dependency graph. Blender exported the five conifers and two sawmill meshes to scratch. The [isolated Unreal check](../../Saved/PackImport/selection.log) loaded all 315 installed environment and crew packages with zero warnings or errors. No source packages were reimported into the main project.

Logs under Saved are local. Removing files from the checkout does not purge earlier Git or LFS history.
