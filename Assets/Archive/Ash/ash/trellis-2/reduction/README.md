# Ash | TRELLIS 2 reduction and rigging

[Compare the six views and two rigs](compare.html) · [Watch the 30k jog from both sides](blender-30k/ash-jog.mp4) · [Measurements](measurements.json)

**Use 30k for the first playable test.** At the same height in frame it retains the orange wear, dark sleeves, helmet recess and recognisable belt. The 80k version keeps the small rings and creases a little sharper. Reserve that one for close lobby shots if the difference survives the game camera. Hyper3D makes a useful distant figure, but the hip plates and gloves get angular and breaks show around the waist and knees.

| Static model | Triangles | Reduction | GLB size | Silhouette overlap | RGB error ↓ | Open / crowded edges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Original](../../../../../Frontier/Originals/Ash.glb) | 480,358 | 0% | 19.55 MB | 100% | 0 | 15 / 2,336 |
| [Blender 80k](blender-80k/ash.glb) | 80,000 | 83.3% | 17.52 MB | 99.76% | 2.24 | 0 / 0 |
| [Blender 30k](blender-30k/ash.glb) | 30,000 | 93.8% | 14.67 MB | 99.40% | 3.65 | 0 / 0 |
| [Hyper3D](hyper3d/ash.glb) | 9,533 | 98.0% | 13.30 MB | 96.85% | 11.37 | 61 / 57 |

The Blender variants were made locally at no additional service cost. One [Hyper3D Low Poly](https://fal.ai/models/hyper3d/lowpoly/mesh-to-3d) request returned both static and [rigged](hyper3d/ash-rigged.glb) files. Its listed generation price was $0.20. fal did not return a quote for the rigging-enabled request or an itemised charge. [Request settings and hashes](hyper3d/request.json).

### How to read the comparison

- The reference is the original TRELLIS 2 model. I rendered all four at the same height in Blender 5.2.1 Cycles using matching lights, orthographic cameras and 768 × 1152 output. Each figure has six views. The rig tests are separate from the static measurements.
- Silhouette overlap averages foreground intersection divided by union across the views. Foreground means average sRGB below 95% on white. RGB error averages absolute per-channel differences over the union of both silhouettes, on a 0–255 scale. Neither metric measures animation quality.
- Edges were counted after matching identical vertex positions across UV seams. Open edges touch one triangle. Crowded edges touch more than two. This check cannot rule out intersections or poor joint loops.
- Locally I rebuilt the surface on a 0.0011-unit voxel grid, kept the main connected shell, reduced each mesh independently, unwrapped fresh UVs and baked 2K colour, roughness/metallic and tangent normals from the original. The additional normal map and UV splits keep disk size relatively high.
- Hyper3D received the same GLB with texture transfer, Basic 2K, Quad mode, 10,000 target faces and human/core rigging. The GLB contained 9,533 triangles. An editable quad cage was not supplied.

### Rig checks

| Result | [Blender 30k on Manny](blender-30k/ash-manny.glb) | [Hyper3D human](hyper3d/ash-rigged.glb) |
| --- | ---: | ---: |
| Weighted bones / joints in Blender | 23 / 161 | 52 / 52 |
| Unweighted vertices | 0 | 0 |
| Maximum bone influences per vertex | 4 | 8 |
| Edges changing length by over 25% in reach | 2.48% | 1.48% |
| Edges changing length by over 25% in step | 3.43% | 2.25% |
| Evidence | [Reach](blender-30k/reach.png) · [Step](blender-30k/step.png) · [Data](blender-30k/rig-check.json) | [Reach](hyper3d/reach.png) · [Step](hyper3d/step.png) · [Data](hyper3d/rig-check.json) |

The two Blender tests applied the same rotations relative to each rig's own rest pose. Reach turns the head 24°, raises one arm 38° and bends the opposite elbow 65°. Step bends the hip 57° and knee 78°. The edge test excludes edges shorter than 0.025% of standing height. Different starting poses and tessellation affect these figures. Hyper3D showed less extreme stretch in both tests, but its hand and finger bones cannot separate fingers fused in the source geometry. It includes no animation clips and would need retargeting for Drey.

For the local rig I fitted Ash to the project's Manny rest pose, assigned regional weights, smoothed transitions across mesh edges and limited each vertex to four influences. The gloves move with the hands. Individual fingers and corrective bones still need work. I tested the existing MF_Unarmed_Jog_Fwd clip in Blender, following the root motion from two angles. The video repeats the same cycle three times. Check elbow and thigh compression, glove clearance, suit attachments and roll poses in game before adopting it.

### Unreal handoff

[30k FBX for Unreal](blender-30k/ash-manny.fbx) · [Base colour](blender-30k/base-colour.png) · [Normal](blender-30k/normal.png) · [Roughness G, metallic B](blender-30k/metallic-roughness.png)

The FBX is the mesh and skin. Use UV0, sRGB for base colour, linear packed data, and invert the green channel of the Blender tangent normal for Unreal's DirectX convention. The GLB has embedded textures for inspection. Keep the rigged assets private with the project.

The initial Blender FBX needed a frame-zero rebind. I round-tripped the mesh through UE 5.9 and restored the smooth face group. The final FBX imported in an isolated project with the existing SK_Mannequin skeleton, 162 bones including root, zero added bones, 30,000 triangles, one material slot and height 182.15 cm. The check finished with zero errors and zero warnings. MikkTSpace logged a zero-length normal at display level. Check the material under moving light. The import test excluded materials, physics, animation playback in Unreal and packaging. No playable assets changed.
