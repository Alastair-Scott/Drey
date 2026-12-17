# Blackpine woodland | Overgrowth

**Installed in [Content/ThirdParty/PolyHaven/Forest](../../Content/ThirdParty/PolyHaven/Forest/).** Seven static meshes, four materials and 20 textures total 13,030,717 bytes of editor packages. [Verified assets](../../Assets/ThirdParty/PolyHaven/Forest/verified.json) and [installed SHA-256 hashes](../../Assets/ThirdParty/PolyHaven/Forest/verified-installed.json) cover all 31 packages.

[Near silhouettes](../../Assets/ThirdParty/PolyHaven/Forest/review.png) · [Distance silhouettes](../../Assets/ThirdParty/PolyHaven/Forest/review_far.png) · [Provenance and hashes](../../Assets/ThirdParty/PolyHaven/Forest/source.json)

The comparison sheets are Blender Cycles renders under studio light. Each row is framed for comparison. The ferns are at the top, grass and shrubs in the middle, and the log below. The materials in these previews use the original colour and cutout textures. Use the dimensions below for scale.

## Placement

All meshes live directly in `/Game/ThirdParty/PolyHaven/Forest/`. Use instanced static meshes with collision and navigation disabled. Each variant within a species shares the same material. Keep roots on the surface and align logs to the slope. Sink the log 3–5 cm for contact. The foliage has no wind animation or plugin dependency.

| Mesh | XYZ cm | Bottom Z cm | Triangles near / far | Far screen size | Suggested cull |
|---|---|---:|---:|---:|---:|
| SM_Fern_A | 96.9 × 86.9 × 47.0 | -3.36 | 460 / 189 | .095 | 40–45 m |
| SM_Fern_B | 90.5 × 78.0 × 40.4 | -3.37 | 392 / 165 | .095 | 40–45 m |
| SM_Grass_A | 56.3 × 57.1 × 37.8 | -1.40 | 378 / 108 | .085 | 28–32 m |
| SM_Grass_B | 54.4 × 56.3 × 44.1 | -1.40 | 322 / 90 | .085 | 28–32 m |
| SM_Shrub_A | 119.7 × 115.2 × 104.8 | -.99 | 2,034 / 864 | .12 | 55–65 m |
| SM_Shrub_B | 114.1 × 139.0 × 92.7 | -1.99 | 1,854 / 786 | .12 | 55–65 m |
| SM_Log_A | 305.0 × 27.6 × 28.7 | 0 | 2,788 / 527 | .145 | 65 m or more |

Plants pivot at the centre of their roots. The log's long axis is X and its pivot is the bottom centre. The ferns and paired shrub sprays use two-sided cutouts. The two grass tufts use opaque, tapered blades with 54 and 46 blades per tuft up close. Their lighter versions retain 36 and 30 wider blades. These avoid alpha testing on the densest layer. The original grass alpha mask was used as an offline guide to place UVs within individual scanned blades.

The opening forest budget proposed by mission was 2,000 ferns, 6,000 grass tufts, 1,000 shrubs and 100 logs. With an even split of variants and ignoring culling, all-near would submit 5.17 million triangles per pass and all-far 1.83 million. Actual counts depend on placement, region visibility, LOD transitions and shadows. Check grass darkening in distant mips, fern edges under a white suit torch, shrub density across both mutation views and woody obstacles along the four escape routes. Mission owns placement and integration owns performance tests.

## Terrain

Use the following textures under `/Game/ThirdParty/PolyHaven/Forest/Textures/`. All are 1K. There is no standalone ground material. Mission blends the terrain layers in its own shader.

| Layer | Colour, sRGB | DirectX normal | Linear Masks | Original tile |
|---|---|---|---|---|
| Wet forest mud | T_Mud_Color | T_Mud_Normal | T_Mud_ARM | 235 cm |
| Leaf litter | T_Litter_Color | T_Litter_Normal | T_Litter_ARM | 230 cm |

The ARM channels are ambient occlusion in red, roughness in green and metallic in blue. Normal textures use the DirectX convention without another green flip.

## Sources

All six Poly Haven sets were free on 13 December 2026, [CC0 1.0](https://polyhaven.com/license), with no required attribution. The source manifest pins each retained download by publisher MD5, local SHA-256, byte length, URL and author. Re-fetchable raw inputs stay under Saved to avoid duplicating the packaged imports in Git.

- [Fern 02](https://polyhaven.com/a/fern_02) by Rob Tuytel and Rico Cilliers. Reduced B and C clumps.
- [Grass Medium 02](https://polyhaven.com/a/grass_medium_02) by Rico Cilliers. Scanned blade texture set on original seeded geometry.
- [Shrub 02](https://polyhaven.com/a/shrub_02) by Rico Cilliers. Reduced B and D plants, each paired with a lower rotated spray.
- [Dead Tree Trunk](https://polyhaven.com/a/dead_tree_trunk) by Rob Tuytel. Two reductions from the 101,802 triangle scan.
- [Mud Forest](https://polyhaven.com/a/mud_forest) by eye-candy.xyz.
- [Forest Leaves 03](https://polyhaven.com/a/forest_leaves_03) by Rob Tuytel and Dimitrios Savva.

## Verification and reproduction

The [final import](../../Archive/Local/PackImport/Forest/Import-20261213-155459919.log) and [fresh reload](../../Archive/Local/PackImport/Forest/Check-20261213-155528709.log) ran in the isolated UE 5.9 project on D3D12 SM6. The initial commandlet could not access StaticMeshEditorSubsystem. The final script uses an offscreen editor process with ExecutePythonScript. Filtering coincident faces produced by reduction cleared the initial shrub normal warnings. The final logs have unrelated engine startup warnings for TextureGraph, ModelContextProtocol and Windows CPU statistics. There were no remaining asset warnings or material compilation errors.

On reload, both LOD triangle counts and thresholds, ground offsets, bounds, one material slot per mesh and zero simple and convex collision shapes matched. All four materials recompiled with instanced usage enabled, their expected maps, sampler settings and foliage modes. The installer checked each package after copy. No main editor launch, packaged build or gameplay run by the asset owner.

Use Python 3.12, Blender 5.2, Node 24 and the existing meshoptimizer 1.3 under Saved/Brood. Run from the project root with a fresh ForestStage folder. Coordinate the editor slot before the last two commands. They reuse existing staged packages, so a changed model requires a fresh stage.

~~~powershell
python -B Tools/Assets/Forest/fetch.py
node Tools/Assets/Forest/reduce.mjs
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Assets/Forest/export.py
& ./Tools/Assets/Forest/stage.ps1 Import
& ./Tools/Assets/Forest/stage.ps1 Check
~~~

The [installer](../../Tools/Assets/install.py) invocation for an empty destination was `python -B Tools/Assets/install.py Saved/PackImport/Forest/ForestStage/Content Forest/verified`. It refuses differing destination bytes. Preserve the verified source manifest and store any future revisions separately.
