# Matriarch movement and launch handoff

Installed 13 December 2026. [HeavyVisualComponent](../../Source/Drey/Brood/HeavyVisualComponent.cpp) selects five new sequences on the existing 31-joint skeleton. Her small front paws fold up against her body, the long arms stay free and the two hind feet carry the walk. Only the Matriarch skin weights changed. Vertex positions, indices, UVs, normals, section count, screen thresholds, skeleton, physics asset, material and textures are preserved. The retired Pursuit and DockRoar packages are in Git history at `777c06a`. Their source animations still feed the rigging tools.

## Playback

Use the shared server action clock from the warning, including late joins. All clips are in place. The character supplies facing, translation and capsule ground offset. Scale remains 1.75. Each linked render is a local Blender review frame from the regenerated working GLB.

| Sequence suffix | Length | Visual cues | Peak height above feet across four LODs |
|---|---:|---|---:|
| [Sentinel](../../Archive/Local/Brood/Queen/Sentinel0_-0.25.png) | 3.20 s | Breathing idle with a slow head scan | 6.83 to 6.97 m |
| [Biped](../../Archive/Local/Brood/Queen/Biped30_-0.6.png) | 1.20 s | Alternating hind feet, opposite arm swing, delayed tail motion. A cycle advances 371 cm at game scale | 6.78 to 7.04 m |
| [Swipe](../../Archive/Local/Brood/Queen/Swipe105_-1.png) | 1.90 s | Shoulder pulls back, [scrape](../../Archive/Local/Brood/Queen/Swipe38_-1.png) nearest the floor at 0.38, arm crosses the front at 1.05, recovery | 6.05 to 7.12 m |
| [Brood](../../Archive/Local/Brood/Queen/Brood160_-0.12.png) | 3.10 s | [Inhale](../../Archive/Local/Brood/Queen/Brood132_-0.7.png) with neck swelling, mouth opens at 1.60, pulses every 0.18 through 2.32 | 6.23 to 7.47 m |
| [Charge](../../Archive/Local/Brood/Queen/Charge163_-0.8.png) | 3.00 s | [Head down](../../Archive/Local/Brood/Queen/Charge100_-0.32.png), stamps at 0.49, 0.94 and 1.35, then three 0.50 s strides from 1.50 at 12 m/s. Leaving the action interrupts the rush | 6.14 to 6.91 m |

The lowest sweeping claw at 1.05 s is about 6.32 m forward, 0.28 m off centre and 1.48 m up. Gameplay determines hit area. GetHeadLocation still uses the live head bone. GetMouthLocation takes the moving jaw position plus 89 cm forward and 19 cm down in unscaled rig units. On a dedicated server or if the jaw pose is stale by over 35 game cm, the fallback is 500.5 cm ahead and 414.75 cm above the feet. The five launch centres measured 500.7 to 501.2 cm forward and 414.2 to 416.4 cm up. The minimum distance to the skinned triangles at those instants was 64.5 cm for the animated point and 63.6 cm for the fallback.

## Checks and remaining integration

- [Offline measurements](../../Archive/Local/Brood/Queen/measure.json) cover every vertex on all four LODs every 10 ms. Both loops close. The closest walking mesh clears the floor by up to 3.8 mm and the far mesh by up to 4.4 cm. The rush includes short airborne steps. Khronos validation found zero errors and warnings on the animation GLB and all four geometry inputs.
- [Fresh isolated UE 5.9 reload](../../Archive/Local/Brood/Queen/Check-20261213-161746377.log) finished with zero errors and warnings. All five lengths, four LODs, original material and rig links passed. [Ten bone positions](../../Archive/Local/Brood/Queen/ue.json) at every one of 1,245 sampled times matched the offline reference to within 0.001 cm at game scale. Set Interchange to 100 Hz explicitly. Default resampling missed a fast foot position by 6.8 game cm. The import warnings about missing materials are expected on stripped scratch GLBs.
- Integration's [editor](../../Archive/Local/Integration/Queen/DreyEditor.log) and [game](../../Archive/Local/Integration/Queen/Drey.log) builds succeeded. Integration owns playtests. Check upright idle, pursuit on slopes, swipe contact, release from the incisors on host and peer, interrupted charges and mid-action joins. Direct sequence changes can snap on interruption. Walking uses configured maximum speed, so turns and acceleration can cause sliding. The capsule does not cover the extended claws or tail. The isolated pose check excludes cooked compression and terrain.

## Reproduction

The [source generator](../../Tools/Creatures/GLBs/Queen/) uses the existing [HeavyRuntime rig](../../Assets/Creatures/Rigged/HeavyRuntime/matriarch.blend) and [quality derivatives](../../Assets/Creatures/Rigged/Quality/matriarch/). The original GLB remains read-only. The small paws originally shared hind foot weights. The script separates them onto the existing stride bones with a smooth transition at the belly. Generated files stay under Saved/Brood/Queen.

Run from the repository root with the existing quality Python dependencies (NumPy, SciPy and libigl) and Blender 5.2. Reserve the editor slot for the last three commands. Start with fresh QueenBake and QueenCheck scratch project directories by archiving any previous copies.

~~~powershell
$tools = 'Tools/Creatures/GLBs/Queen'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
python -B "$tools/paws.py"
& $blender -b -t 4 --factory-startup --python-exit-code 1 -P "$tools/author.py"
python -B "$tools/measure.py"
& $blender -b -t 4 --factory-startup --python-exit-code 1 -P "$tools/review.py"
powershell -NoProfile -ExecutionPolicy Bypass -File "$tools/isolated.ps1" -Mode Import
powershell -NoProfile -ExecutionPolicy Bypass -File "$tools/isolated.ps1" -Mode Weights
powershell -NoProfile -ExecutionPolicy Bypass -File "$tools/isolated.ps1" -Mode Check
~~~

The scripts stop at isolated verification. With editors closed, the only packages to promote from QueenCheck are SK_Matriarch and its five new sequences in [SkeletalMeshes](../../Content/Brood/Matriarch/SK_Matriarch/SkeletalMeshes/). The [installation hashes](../../Archive/Local/Brood/Queen/installed.json) cover these six files. The [previous mesh backup](../../Archive/Local/Brood/Queen/BeforeQueen/Brood/Matriarch/SK_Matriarch/SkeletalMeshes/SK_Matriarch.uasset) matches the Matriarch mesh digest in [installed-grey.json](../../Assets/Creatures/Rigged/Coats/installed-grey.json). For rollback, restore the previous mesh and previous component selection together. The old skeleton and clips are unchanged.
