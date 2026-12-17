# Brood quality import | 13 December 2026

The later [grey coat pass](Coats.md) supersedes four material hashes. To roll back this entire quality import, restore the warm coat set first.

**Installed in [Content/Brood](../../Content/Brood/).** Six skeletal meshes and the Base, Mutant and Matriarch colour textures changed. All nine old packages were backed up and hash checked before replacement. The other 42 packages match the first two imports. No changes to maps, code, original GLBs, animation sequences, skeletons, physics assets or materials.

[Before and after renders and source measurements](CreatureQuality.md) · [Verified UE results](../../Archive/Local/Brood/BroodQuality01/FinalAll.json) · [Changed packages](../../Archive/Local/Brood/BroodQuality01/colour-plan.json) · [All 51 installed hashes](../../Archive/Local/Brood/BroodQuality01/installed.json) · [Backups](../../Archive/Local/Brood/BroodQuality01/Before)

## What to test in game

1. Watch the first turn on both approaches from near and far, with white torches and with only moonlight. Check the hind hips in flee and crouch, ear edges, teeth, ribs and shadows. The stare lasts 1.40 s. Check the crack at 1.40, rattle at 2.40, returning ambience from 4.40 and lunge at 4.80. Attack still lasts 0.72 s. Watch for a visible gap or double outline if the two meshes change detail at different times.
2. Walk toward and away from the pack. Check head targeting, paws, masked edges and leg shading during attacks. Inspect the Springheel landing, inner Bulwark legs, Gallnut ears and tail, and the Matriarch's lower paws under her arms. Test with the warm pad lamps behind them.
3. During a crowded wave, record active detail levels, CPU animation time, GPU base and shadow passes, frame-time percentiles and streaming pressure. Check actual mip residency and compression with `ListTextures` and `stat streaming`. The isolated commandlets had no rendering device. In-game appearance, frame rate and cooked footprint remain unverified by this pass.

## Imported geometry

Each cell is triangles / UE vertices including splits. The ordinary tier uses the original animated donor. The normal-only alternative was excluded. Each level uses its own authored geometry, one section and the existing material. Gallnut stops at medium because the far trial lost up to 200 mm of outline at the 99th percentile.

| Form | Close LOD0 | Ordinary LOD1 | Medium LOD2 | Far LOD3 | Screen sizes entering LOD1 / 2 / 3 |
|---|---:|---:|---:|---:|---|
| Base | 164,334 / 128,270 | 69,303 / 70,118 | 29,526 / 35,879 | 14,823 / 21,218 | .49338 / .13815 / .05756 |
| Mutant | 194,933 / 114,719 | 89,904 / 59,513 | 28,371 / 21,460 | 7,350 / 6,835 | .58029 / .25533 / .08124 |
| Springheel | 189,798 / 112,251 | 89,780 / 59,046 | 31,757 / 23,449 | 8,684 / 9,280 | .59893 / .28150 / .09343 |
| Bulwark | 234,887 / 133,709 | 109,863 / 67,638 | 42,398 / 27,544 | 11,847 / 9,041 | .61497 / .27059 / .09840 |
| Gallnut | 179,458 / 119,829 | 94,649 / 71,510 | 29,522 / 28,004 | Omitted | .58345 / .18087 |
| Matriarch | 339,913 / 200,240 | 169,842 / 111,847 | 81,823 / 57,563 | 23,659 / 22,240 | .75964 / .33148 / .10359 |

UE screen sizes use the rest sphere diameter divided by the creature length, multiplied by the target projected length divided by 1080. Hysteresis is 8% of each threshold. The first cutover targets the same camera distance for both Nibblers, around 429 projected pixels for the 72 cm base and 500 for the 84 cm mutant. The meshes select LODs independently. Animation bounds, FOV and scalability can move the actual transitions.

The six editor mesh packages grew from 103,589,587 to 357,608,026 bytes (+242.25 MiB). A hypothetical 44-mutant view with 1 close, 7 ordinary, 12 medium and 24 far would submit 1,341,113 triangles per pass versus 3,955,776 previously. Close groups can be more expensive. This estimate excludes culling, shadow passes and animation cost.

## Validation

- All six source GLB hashes still match the offline audits. All 12 original 8192 × 8192 JPEG payloads occur byte-for-byte in their installed texture packages. Colour is sRGB. Masks remain linear and capped at 2048. The three promoted colour textures allow 4096 and retain streaming and TC_Default. The other three stay at 2048. The new registry format tags say `unknown` after the null-RHI save. The old ones said DXT1. The additional 24 MiB fully resident estimate assumes BC1. Verify actual Win64 formats, including the baseline B8G8R8A8 tags on Springheel and Bulwark.
- 23 mesh-only GLBs passed Khronos checks. The [Nibbler](../../Archive/Local/Brood/BroodQuality01/ImportPair-20261213-032437257.log) and [heavy](../../Archive/Local/Brood/BroodQuality01/ImportHeavies-20261213-032536176.log) imports emitted one missing-material warning per stripped temporary input. Each final level resolves to slot 0 of its original material. Both masked Nibbler materials retain `RevealCM`. The [pair reload](../../Archive/Local/Brood/BroodQuality01/CheckPair-20261213-032526270.log), [all at 2K](../../Archive/Local/Brood/BroodQuality01/CheckAll-20261213-032701020.log) and [final reload](../../Archive/Local/Brood/BroodQuality01/FinalAll-20261213-032810306.log) each completed with zero warnings and errors in isolated UE 5.9.
- All 23 levels match the requested triangle counts. Imported normals are retained and tangents recomputed. Each rest floor is at Z 0 and the lengths match the rigs within 2 mm. Skeleton, physics and all 15 clips resolve. At 10 ms intervals each clip kept the root fixed and the head forward with measurable motion. This samples bone transforms. The separate [offline checks](CreatureQuality.md) cover skin deformation.
- The installed files were SHA-256 checked against the validated stage after the copy. No Drey build or gameplay run was performed by the asset owner.

## Reproduce or restore

Keep [the isolated project](../../Archive/Local/Brood/BroodQuality01), including `Inputs` and `Before`, plus the original [Nibbler](../../Archive/Local/Brood/Nibbler) and [HeavyPhase2](../../Archive/Local/Brood/HeavyPhase2) projects. These are under Saved and should be archived before clearing it. The mesh import metadata can still point to the old base GLB and generated LOD sources. Avoid a blanket reimport from the original single-level source.

Run from the root with a fresh stage name and a coordinated isolated editor slot. [stage.py](../../Tools/Creatures/GLBs/Quality/stage.py) reads the two verified original import projects. Their baseline registry data and all 23 temporary input hashes reproduced after installation.

~~~powershell
$tools = 'Tools/Creatures/GLBs/Quality'
$stage = 'BroodQuality02'
python -B "$tools/stage.py" $stage
& "$tools/isolated.ps1" Import Pair $stage
& "$tools/isolated.ps1" Check Pair $stage
& "$tools/isolated.ps1" Import Heavies $stage
& "$tools/isolated.ps1" Check All $stage
& "$tools/isolated.ps1" Color All $stage
& "$tools/isolated.ps1" Final All $stage
~~~

[promote.py](../../Tools/Creatures/GLBs/Quality/promote.py) defaults to a dry run. It requires the pre-upgrade hashes in Drey and refuses a second installation over the current set. The original promotion used `BroodQuality01 --colour --install`. The [six-mesh plan](../../Archive/Local/Brood/BroodQuality01/mesh-plan.json) excludes the three colour assets.

For rollback, first coordinate an editor-free window. Confirm the current files match the installed manifest. Verify each backup against the baseline in [stage.json](../../Archive/Local/Brood/BroodQuality01/stage.json) and restore the nine files from Before under Content at the same relative paths. Recheck the 51 baseline hashes. To undo only the colour increase, restore just the three T_*_Color packages and verify the baseline plus the six-mesh plan.
