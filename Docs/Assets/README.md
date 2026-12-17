# Brood rig handoff

Six independent working rigs are in [Assets/Creatures/Rigged](../../Assets/Creatures/Rigged/). Each folder has a packed Blender 5.2 source, a rest-pose skinned GLB, two Cycles renders and a report with source and export hashes, scale, texture hashes, material factors and measured displacement. [Free asset shortlist](../Archive/AssetShortlist.md) covers environments and crew. See [installed packs](Packs.md) for UE packages, versions, checks and remaining work. Blender sources and GLB exports remain separate from Unreal packages.

See [First turn](Mutation.md) for the two animated Nibbler GLBs, timed reveal, sound sync and integration notes. See [heavy creature studies](HeavyStudies.md) for the four action and pursuit sets, UE checks and runtime paths. The [quality import](QualityImport.md) covers the installed detail levels, colour caps, verification and backups. The [grey coat pass](Coats.md) covers the current four material changes, matched renders and one-command restore. The rest rigs below are unchanged.

## Review

| Rig and rest render | Flex | Width x length x height (m) | Input triangles | Export triangles | Joints |
|---|---|---|---:|---:|---:|
| [Base Nibbler](../../Assets/Creatures/Rigged/nibbler_base/rest.png) | [Pose](../../Assets/Creatures/Rigged/nibbler_base/flex.png) | 0.26 x 0.72 x 0.46 | 4,976,170 | 69,303 | 29 |
| [Mutated Nibbler](../../Assets/Creatures/Rigged/nibbler_mutated/rest.png) | [Pose](../../Assets/Creatures/Rigged/nibbler_mutated/flex.png) | 0.36 x 0.84 x 0.52 | 5,000,000 | 89,904 | 37 |
| [Springheel](../../Assets/Creatures/Rigged/springheel/rest.png) | [Pose](../../Assets/Creatures/Rigged/springheel/flex.png) | 0.87 x 1.45 x 0.82 | 5,000,000 | 89,780 | 29 |
| [Bulwark](../../Assets/Creatures/Rigged/bulwark/rest.png) | [Pose](../../Assets/Creatures/Rigged/bulwark/flex.png) | 1.71 x 2.65 x 1.56 | 5,000,000 | 109,863 | 29 |
| [Gallnut](../../Assets/Creatures/Rigged/gallnut/rest.png) | [Pose](../../Assets/Creatures/Rigged/gallnut/flex.png) | 0.48 x 1.28 x 0.86 | 5,000,000 | 94,649 | 31 |
| [Matriarch](../../Assets/Creatures/Rigged/matriarch/rest.png) | [Pose](../../Assets/Creatures/Rigged/matriarch/flex.png) | 5.48 x 6.00 x 3.74 | 4,975,418 | 169,842 | 29 |

The first-pass lengths include tails and projecting claws. The boss is 6 m along its long axis. Check her 5.48 m reach across the pad separately from navigation collision. The root is at the floor below the centre of the horizontal bounds. The input and exported glTF face +Z with +Y up. Blender faces -Y with +Z up. Scale is uniform and baked into the rig and mesh. No per-axis reshaping.

Open a blend and scrub frames 1 to 49 at 24 fps. Frame 1 is rest. Frame 13 tests the jaw, head, ear, raised forelimb, opposite hind leg and tail together. Select the stick armature in Pose Mode for isolated tests. The QA action stays in Blender. Use Material Preview or a render to see the colour factors. Solid texture mode shows the raw colour map.

## What was checked

- Inspected the source bounds, maps and anatomy against both multi-view packs and the Blackpine board. Both Nibblers have independent topology and weights. The mutant adds four joints per scythe, Gallnut one per cheek pouch. Each rig has six tail joints. Matriarch hands move as units.
- Reviewed all twelve rest and flex renders. The copper and cream base, burgundy mutant ribs, Springheel tail markings, Bulwark plates, yellow-green Gallnut sacs and dark Matriarch remain legible. The base has a few stray whisker fragments. The Bulwark has flat material under its paws. Sculpted fur, fused details and baked sac highlights are retained. No groom or cosmetic geometry pass.
- Each of 32 isolated tests rotated a joint 12 degrees. All displaced the nearest 100 vertices to the bone tip by over 1 mm at the median. Remote control regions stayed within 0.1 mm. For the mutant left scythe, peak displacement was 54.716 mm and the lower front leg control region measured 0 mm. The opposite Gallnut pouch also measured 0 mm. See each report for the actual values and [build.py](../../Tools/Creatures/GLBs/build.py) for the masks.
- Khronos glTF Validator gave zero errors and warnings on all six exports. Reopened each blend and reimported each GLB independently. Verified bone and triangle counts, UV layer, dimensions, embedded 8192 x 8192 JPEG hashes and maximum joint displacements within 0.05 mm of the build. These are small-angle checks. Extreme poses and game animation still need review.

## Rebuild

Run in PowerShell at the project root. Tested with Python 3.12.6, Node 24.2.0 and Blender 5.2.1 LTS on Windows. Dependencies live under Saved. The Blender path can be overridden with -Blender.

~~~powershell
python -m pip install --target Saved/Brood/lib numpy==2.5.5 scipy==1.18.1
Copy-Item Tools/Creatures/package*.json Saved/Brood/
npm.cmd ci --prefix Saved/Brood --ignore-scripts
.\Tools\Creatures\GLBs\build.ps1 -Creature nibbler_base
.\Tools\Creatures\GLBs\build.ps1 -CheckOnly
~~~

Omit -Creature to regenerate all six serially, Nibblers first. CheckOnly reopens existing sources and exports using Blender alone. A rebuild replaces generated files for the selected rigs, so save manual edits as a separate copy. Intermediate data and logs go to Saved/Brood per creature.

1. [proxy.mjs](../../Tools/Creatures/GLBs/proxy.mjs) reads Alastair's original [GLBs](../../Assets/Creatures/GLBs/) and performs UV-aware edge collapses with meshoptimizer. Each retained vertex uses source coordinates and UVs. The six originals remain untouched and unrigged. Input GLB metadata identifies trimesh as exporter. Upstream generation service and redistribution terms are not recorded in those files.
2. [bind.py](../../Tools/Creatures/GLBs/bind.py) shares coincident positions while retaining corner UVs, removes duplicate working faces from seam collapse, and diffuses segment weights over connected edges. Four normalized influences maximum. Edit [fits.py](../../Tools/Creatures/GLBs/fits.py) for measured landmarks, lengths and tints. No correspondence or morph between Nibblers.
3. [build.py](../../Tools/Creatures/GLBs/build.py) builds the FK armature, measures deformation and renders the packed source. Colour adjustments multiply linear base colour, attenuating excess red on the smaller forms and warming the boss. Packed green supplies roughness, blue supplies metallic at 0.15 strength. No invented normal or AO map.
4. [package.mjs](../../Tools/Creatures/GLBs/package.mjs) embeds both original JPEG streams without recompression, applies the same material factors, removes the identity wrapper and validates the rest GLB. [check.py](../../Tools/Creatures/GLBs/check.py) tests both files from disk.

## Integration

The two Nibblers now have animated UE packages and a runtime component. See [First turn](Mutation.md) for the current timing and checks. The four heavies now have separate [Phase 2 packages and a visual component](HeavyStudies.md). Keep collision around the body and separate from reach. Test retargeting, terrain, LODs, streaming and the cooked game before release.
