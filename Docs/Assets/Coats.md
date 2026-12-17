# Grey coats | Blackpine

**Installed and verified in [Content/Brood](../../Content/Brood/).** The treatment affects four materials. The four harmless Squirrels and pre-turn Nibblers still use the natural Base material. The [Matriarch](../../Assets/Creatures/Rigged/Quality/matriarch/pose.png) is the unchanged colour reference. All original textures, maps, GLBs, rigs, animation and game code are unchanged by this pass.

## Comparison

Matched Blender Cycles renders use the same close mesh, lighting, pose, original embedded images and material coefficients. They show the colour treatment independently of UE compression, fog and torch lighting. The mutant view shows the fully revealed form.

| Creature | Original | Grey | Surface over 50% mask | Features to inspect |
|---|---|---|---:|---|
| Mutated Nibbler | [Before](../../Assets/Creatures/Rigged/Coats/Review/MutantOriginal.png) | [After](../../Assets/Creatures/Rigged/Coats/Review/MutantGrey.png) | 55.3% | Burgundy ribs, hooked claws and red tissue under the tail |
| Springheel | [Before](../../Assets/Creatures/Rigged/Coats/Review/SpringheelOriginal.png) | [After](../../Assets/Creatures/Rigged/Coats/Review/SpringheelGrey.png) | 46.4% | Black face stripe, white muzzle and tail tip, exposed muscle |
| Gallnut | [Before](../../Assets/Creatures/Rigged/Coats/Review/GallnutOriginal.png) | [After](../../Assets/Creatures/Rigged/Coats/Review/GallnutGrey.png) | 64.2% | Glossy yellow-green cheek and spine sacs, ribs |
| Bulwark | [Before](../../Assets/Creatures/Rigged/Coats/Review/BulwarkOriginal.png) | [After](../../Assets/Creatures/Rigged/Coats/Review/BulwarkGrey.png) | 40.9% | Bronze plate edges, claws and dark tail bands |

The [material graph](../../Tools/Creatures/GLBs/Coats/materials.py) branches from the original tinted base colour. A square-root colour transform separates copper from deep red. Smooth hue and saturation thresholds select warm strands, then the existing roughness G channel suppresses the effect on wet surfaces. The selected areas blend towards a slightly cool grey derived from their linear luminance. Form-specific strengths of 91–94% retain some warm variation. No extra texture sample nodes. Roughness, metallic, the mutant's opacity wave and emissive rim keep their original connections. This adds pixel arithmetic. The mask relies on colour and roughness, so similarly coloured matte details can pick up some grey.

[Offline measurement](../../Tools/Creatures/GLBs/Coats/measure.py) uses 90,000 deterministic surface samples per close GLB. Coverage is the fraction with more than half of the grey treatment applied. The samples classified as deep red, neutral, glossy or yellow-green stayed unchanged, including all 2,023 glossy yellow-green Gallnut samples. This calculation uses the original full-resolution texels. Check distant mips, skin under the warm mill lamps, wet coat highlights under a white suit torch, and both skins during the first turn in game.

## Verified state

The [isolated write](../../Archive/Local/Brood/BroodCoats01/Write-20261213-123040793.log) and [fresh DirectX 12 SM6 check](../../Archive/Local/Brood/BroodCoats01/Check-20261213-123340673.log) completed in UE 5.9 with zero errors and warnings. The first attempt without a renderer stopped before saving. Recompilation with rendering enabled succeeded. The reload verified all four mesh bindings, colour and roughness inputs, and the mutant's masked mode, RevealCM, opacity and emissive outputs.

UE reported two pixel texture samples per material and 441 pixel shader instructions for the masked mutant, 362 for the three opaque materials. The four packages grew by 43,666 bytes in total. These are editor statistics. No Drey launch, gameplay test or frame-time measurement was performed here.

Both switches ran on the isolated project and matched all 51 hashes in each direction. After the approved copy, all [51 installed hashes](../../Assets/Creatures/Rigged/Coats/installed-grey.json) matched. Only M_Mutant, M_Springheel, M_Gallnut and M_Bulwark changed. The Original dry run also passed on the installed set.

## Restore either style

The original palette study above predates the [wound effect](../../Tools/Effects/build_wounds.py). For the live game, Grey restores the [four wound-enabled materials](../../Assets/Creatures/Rigged/Coats/GreyWounds/sha256.json) from the Playtest 5 tag. Original restores the pre-effect comparison materials, so use Grey again before packaging. The isolated palette study still uses its original pair of manifests. Fetch both tags with `git fetch origin tag project-baseline tag playtest-2026-12-15-3`.

The [project-baseline tag](https://github.com/Alastair-Scott/Drey/tree/project-baseline/Assets/Creatures/Rigged/Coats) stores the original and grey material packages. The working tree retains both SHA-256 manifests and the comparison renders. The live grey materials still use the original textures. Git LFS and the baseline tag are required to switch styles. If needed, run `git fetch origin tag project-baseline` from the repository first. The [style switcher](../../Tools/Creatures/GLBs/Coats/styles.py) verifies both sets and the current destination before writing. It refuses unexpected package hashes and active game/editor processes. Each file is replaced atomically and the prior set is restored on a caught transfer failure.

Run from the project root in a coordinated editor-free window. Omit `--apply` for a dry run. To restore the warm coats, run

~~~powershell
python -B Tools/Creatures/GLBs/Coats/styles.py Original --apply
~~~

To reapply the approved grey coats, run

~~~powershell
python -B Tools/Creatures/GLBs/Coats/styles.py Grey --apply
~~~

## Reproduction

[Palette constants](../../Tools/Creatures/GLBs/Coats/palette.py) drive the engine and Blender implementations. To repeat the offline checks from the project root, use the [quality study prerequisites](CreatureQuality.md) and run

~~~powershell
python -B Tools/Creatures/GLBs/Coats/measure.py
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Creatures/GLBs/Coats/review.py --
~~~

The original staging sequence used `styles.py prepare`, [isolated.ps1](../../Tools/Creatures/GLBs/Coats/isolated.ps1) with Write then Check, and `styles.py freeze`. It requires the [pre-coat hashes](../../Archive/Local/Brood/BroodQuality01/installed.json), a fresh isolated stage and a fresh grey archive. Use the baseline tag for normal restores. Use a new stage and archive for further edits.
