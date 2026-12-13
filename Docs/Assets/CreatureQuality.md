# Creature quality | Offline import candidates

**The [quality import](QualityImport.md) is installed.** This study uses the original single-LOD packages as its baseline. The installed upgrade uses close, original, medium and far geometry, except Gallnut which stops at medium. Both Nibblers and Matriarch now allow 4K colour. See the import handoff for UE counts, final thresholds, verified hashes and remaining gameplay checks.

## What changes on screen

Each link in the first column opens a folder with four self-contained GLBs and measurement files. The first two renders use the same camera, lights, original full-resolution images and tint. They isolate mesh and normal differences. The pose column shows the exported close GLB reopened in Blender. These are offline Cycles images, so the comparison excludes UE texture compression, fog, reveal and lighting.

| Source folder | Existing | Close | Pose | Distant mesh | What to inspect |
|---|---|---|---|---|---|
| [Base Nibbler](../../Assets/Creatures/Rigged/Quality/nibbler_base/) | [Face](../../Assets/Creatures/Rigged/Quality/nibbler_base/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/nibbler_base/close.png) | [Flee](../../Assets/Creatures/Rigged/Quality/nibbler_base/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/nibbler_base/far.png) | Clearer cheek ridges, ear folds and eye rim. Detached source whisker fragments remain. |
| [Mutated Nibbler](../../Assets/Creatures/Rigged/Quality/nibbler_mutated/) | [Face](../../Assets/Creatures/Rigged/Quality/nibbler_mutated/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/nibbler_mutated/close.png) | [Attack](../../Assets/Creatures/Rigged/Quality/nibbler_mutated/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/nibbler_mutated/far.png) | Sharper incisors, jaw spikes and ear edges. Inspect hook tips and ribs on transitions. |
| [Springheel](../../Assets/Creatures/Rigged/Quality/springheel/) | [Face](../../Assets/Creatures/Rigged/Quality/springheel/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/springheel/close.png) | [Vault](../../Assets/Creatures/Rigged/Quality/springheel/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/springheel/far.png) | White muzzle strands, eyelids and shoulder tufts read better. |
| [Bulwark](../../Assets/Creatures/Rigged/Quality/bulwark/) | [Face](../../Assets/Creatures/Rigged/Quality/bulwark/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/bulwark/close.png) | [Pursuit](../../Assets/Creatures/Rigged/Quality/bulwark/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/bulwark/far.png) | Strong improvement in brow plates and cheek layers. Inspect inner hind legs in motion. |
| [Gallnut](../../Assets/Creatures/Rigged/Quality/gallnut/) | [Face](../../Assets/Creatures/Rigged/Quality/gallnut/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/gallnut/close.png) | [Heave](../../Assets/Creatures/Rigged/Quality/gallnut/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/gallnut/far.png) | Better separation of eye, cheek and sac edges. Bright sac highlights remain. Thin features simplify early. |
| [Matriarch](../../Assets/Creatures/Rigged/Quality/matriarch/) | [Face](../../Assets/Creatures/Rigged/Quality/matriarch/current.png) | [Face](../../Assets/Creatures/Rigged/Quality/matriarch/close.png) | [Pursuit](../../Assets/Creatures/Rigged/Quality/matriarch/pose.png) | [Profile](../../Assets/Creatures/Rigged/Quality/matriarch/far.png) | Fine muzzle and neck layers, clearer eye. Check the overlap between the lower walking paws and arms. |

## Geometry

Triangle counts from source accessors, baseline UE asset registry tags and candidate accessors. UE vertices include import splits. All baseline meshes had one LOD, Nanite disabled, a single material slot and four maximum bone influences. The standard variant retains the baseline topology and weights, changing only normals. Candidate vertex counts in each audit are glTF values before UE splits.

| Creature | Source triangles | UE triangles | UE vertices | Close | Mid | Far |
|---|---:|---:|---:|---:|---:|---:|
| Base Nibbler | 4,976,170 | 69,303 | 70,118 | 164,334 | 29,526 | 14,823 |
| Mutated Nibbler | 5,000,000 | 89,904 | 59,513 | 194,933 | 28,371 | 7,350 |
| Springheel | 5,000,000 | 89,780 | 59,046 | 189,798 | 31,757 | 8,684 |
| Bulwark | 5,000,000 | 109,863 | 67,638 | 234,887 | 42,398 | 11,847 |
| Gallnut | 5,000,000 | 94,649 | 71,510 | 179,458 | 29,522 | 8,646 |
| Matriarch | 4,975,418 | 169,842 | 111,847 | 339,913 | 81,823 | 23,659 |

**44-mutant illustration**

The integration run reached 44 nearby Nibblers. For 44 visible mutants the original single LOD submits 3,955,776 triangles per geometry pass before culling. An illustrative split of 1 close, 7 standard, 12 mid and 24 far gives 1,341,113, down 66.1%. All far would be 323,400. All close would cost 8,577,052. Actual view coverage, shadows, overdraw, animation cost and GPU time remain unmeasured. Each additional visible body still incurs skinning and draw work. During the reveal both forms can be present.

## Surface fidelity

Each pair is current / close, in millimetres except the final column. Lower is closer to the original. The head region includes ear roots and muzzle and excludes most limbs. Normals are measured against area-weighted normals reconstructed on each dense original. The source has positions and UVs only. Current GLBs have smooth working-mesh normals. Installed import settings retain normals and recompute MikkTSpace tangents.

| Creature | Whole surface p95 | Head p95 | Side outline p95 | Median normal angle |
|---|---:|---:|---:|---:|
| Base Nibbler | 1.12 / 0.67 | 1.09 / 0.47 | 1.95 / 1.15 | 38.3° / 16.7° |
| Mutated Nibbler | 0.52 / 0.37 | 0.52 / 0.31 | 1.00 / 0.54 | 22.2° / 8.9° |
| Springheel | 0.87 / 0.67 | 0.84 / 0.54 | 1.45 / 0.95 | 21.1° / 9.7° |
| Bulwark | 3.13 / 1.34 | 2.88 / 1.10 | 4.60 / 1.90 | 23.9° / 9.5° |
| Gallnut | 1.07 / 0.91 | 1.07 / 0.70 | 1.77 / 1.22 | 26.5° / 12.9° |
| Matriarch | 3.90 / 2.68 | 4.04 / 2.52 | 5.80 / 4.33 | 18.9° / 7.7° |

The standard normal-only variant reduced median angle by 0.76° to 1.50°. Retain existing meshes for that tier unless a direct comparison in motion justifies a change. The close variants prioritise normal variation around the face and sculpted tail, retain source UV corners and use an orientation-dependent blend of original and reduced normals. No normal map was supplied or fabricated.

Measurements use 90,000 deterministic surface-area samples per original. Distances run from the grounded, uniformly scaled original to the nearest triangle in the rest mesh. Side outline compares the two outer intersections across 1,024 columns. It cannot measure internal holes, every viewing angle or self-occlusion. The first 9,038-triangle base trial lost 116 mm at the 95th percentile. The retained 14,823 version reduced this to 12.77 mm. Gallnut far has a 26.83 mm p95 and a 199.52 mm p99, so defer that tier. The mutant far p95 is 10.04 mm, about 0.84 pixel at 70 pixels long.

## Texture and materials

All six use the original matched 8192 × 8192 RGB JPEG pairs. The baseline textures used the World group, allowed streaming and had a 2048 cap. Baseline registry tags reported DXT1 on both Nibblers, Gallnut and Matriarch. Springheel and Bulwark report B8G8R8A8 on both maps despite the same TC_Default and TC_Masks settings. Confirm actual Win64 cooked formats and residency before raising either cap. If uncompressed, each 2K map with full mips costs about 21.33 MiB. Base colour uses sRGB, masks are linear, roughness uses G and metallic uses B × 0.15. R has a median of 255 on each creature. No authored occlusion or tangent normal texture. The Nibblers use the two masked reveal materials, with a narrow emissive edge on the mutant. The heavy materials are opaque. Keep tint, mask, roughness, metallic and lighting decisions unchanged for comparison.

| Creature | Linear colour multiplier | Roughness G median / 255 | Face colour error at 2K / 4K |
|---|---|---:|---:|
| Base Nibbler | 0.88, 1, 0.95 | 191 | 1.69 / 0.85 |
| Mutated Nibbler | 0.88, 0.96, 1 | 201 | 2.02 / 0.98 |
| Springheel | 0.82, 0.97, 1 | 219 | 2.04 / 1.01 |
| Bulwark | 0.86, 0.95, 1 | 199 | 2.68 / 1.28 |
| Gallnut | 0.87, 1, 0.98 | 208 | 1.97 / 0.96 |
| Matriarch | 1, 0.96, 0.94 | 201 | 2.17 / 1.06 |

Colour error is mean absolute RGB code difference out of 255 between original face samples and 4 × 4 or 2 × 2 source-texel block averages. It excludes engine mip filtering, BC compression and screen magnification. Every mask's G and B mean error at 2K was below one code value. Keep masks at 2K. Trial streamed 4K colour on the first reveal and boss before extending it to others. At BC1 with full mip chains a 2K texture uses roughly 2.67 MiB and a 4K texture 10.67 MiB. Raising colour only on both Nibblers and the boss adds up to 24 MiB fully resident, shared across instances.

## Original import proposal

See the [actual import](QualityImport.md) for the final decisions.

1. Stage copies separately. Use each form's own skeleton and bind pose. Import close as LOD0, the current mesh as LOD1, mid as LOD2 and far as LOD3 on the same skeletal mesh. Use mesh-only LOD import. Keep one material slot, reuse existing animations and physics assets, and suppress duplicate textures, clips and skeletons. Verify import splits and bounds, source normals retained, tangents recomputed and actor alignment unchanged.
2. Start the mutant trial at projected body lengths above 500 px for close, 220–500 for current, 70–220 for mid and below 70 for far at 1080p. For the base use 500, 120 and 50 px. Translate to UE bounds-based screen size using the actual camera and add hysteresis. Check the two overlapping Nibbler skins at 1.4, 2.4, 4.4 and 4.8 seconds. Keep the paired reveal at a common tier where thresholds would otherwise disagree. Review fast attacks and check for shading flicker.
3. Compare the same views at the existing colour cap before trying the 4K option. Profile the 44-mutant pad sequence with the boss and specials. Record per-tier counts, game and render thread time, GPU base and shadow cost, streaming pool pressure and frame-time percentiles. If animation dominates, review always-refresh bone ticking and masked overdraw with integration. Preserve host head targeting, replication and authoritative action clocks.
4. Inspect movement outliers before promotion. Weights project onto each animated donor surface. Where four weights would lose more than 0.2% total weight, a nonnegative fit uses nine poses per clip to select four contributors. The offline check uses 17 evenly spaced frames per clip including the fit frames. Worst pose p95 displacement residuals for all close meshes were below 0.82 mm. Isolated maxima reached 11.89 mm on the base and 36.16 mm on the boss. Close floor-height changes were under 3.7 mm. The metric compares motion relative to the closest rest surface and includes the effect of finer protrusions. Inspect limb creases and ankles throughout the full clips in game.

## Reproduction

[Tools](../../Tools/Creatures/GLBs/Quality/) read [originals](../../Assets/Creatures/GLBs/) and the [Nibbler](Mutation.md) and [heavy](HeavyStudies.md) animation exports. Each [output folder](../../Assets/Creatures/Rigged/Quality/) contains audit.json with hashes, registry tags, measurements and texture statistics, motion.json with per-action residuals, and GLBs with the donor skeleton, animation bytes and embedded images. [Khronos results](../../Assets/Creatures/Rigged/Quality/validation.json) list errors and warnings for all 24 variants. The GLBs duplicate maps for portability. The import uses the close, mid and selected far GLBs alongside the existing animation donors.

Use the [rig prerequisites](README.md), Python 3.12, existing meshoptimizer 1.3 and gltf-validator under Saved/Brood, plus the isolated libigl wheel. Run serially at the project root. These commands replace generated Quality outputs. The registry audit reads the original Nibbler and HeavyPhase2 staged packages and installation manifests.

~~~powershell
python -m pip install --only-binary=:all: --no-deps --target Saved/Brood/Quality/lib libigl==2.6.3
$tools = 'Tools/Creatures/GLBs/Quality'
node "$tools/reduce.mjs"
python -B "$tools/geometry.py"
node "$tools/check.mjs"
python -B "$tools/audit.py"
python -B "$tools/motion_check.py"
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b -t 4 --factory-startup --python-exit-code 1 -P "$tools/review.py" --
& $blender -b -t 4 --factory-startup --python-exit-code 1 -P "$tools/pose_review.py"
~~~
