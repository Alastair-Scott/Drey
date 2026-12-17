# Drey | Ash model comparison

15 December 2026. One completed generation per model. [Compare six views](compare.html) in a browser or open a model below. The source files are untouched.

**Use Hunyuan as the visual target and Meshy for the first rigging test.** Hunyuan gets closest to the third-person view. Meshy preserves more of the front markings at 6% of the triangle count. I would replace its pack, check the gloves and test a shoulder raise and crouch before committing to the other crew.

| Rank | Original model | Score / 100 | Est. USD | Points / $ | Triangles | Textures | Mean silhouette overlap |
| ---: | --- | ---: | ---: | ---: | ---: | --- | ---: |
| 1 | [Hunyuan 3D Pro 3.1](ash/hunyuan-pro/01/ash.glb) | 82 | $0.675* | 121 | 499,746 | 3 × 4K | 91.0% |
| 2 | [Meshy 6](ash/meshy-6/01/ash.glb) | 80 | $0.80 | 100 | 30,000 | 4 × 2K | 86.4% |
| 3 | [TRELLIS 2](../../Frontier/Originals/Ash.glb) | 63 | $0.35 | 180 | 480,358 | 2 × 2K | 85.9% |
| 4 | [TRELLIS](ash/trellis/01/ash.glb) | 45 | $0.02 | 2,250 | 10,168 | 1 × 1K | 85.0% |
| 5 | [Tripo H3.1](ash/tripo-h3.1/01/ash.fbx) | 42 | $0.65 | 65 | 91,568 | 4 × 4K | 80.4% |

Points per dollar divides the unrounded quality score by the estimated generation price. It rewards very cheap drafts. TRELLIS wins that ratio, but I would only use this result for blocking out a scene. No score includes price.

## What held up in 3D

| Model | Strengths | Weaknesses |
| --- | --- | --- |
| [Hunyuan](ash/hunyuan-pro/01/quarter.png) | Best [pack](ash/hunyuan-pro/01/back.png), including the handle, both latches and vent. Strong visor shape, cloth folds and profile. | Lost the two white knee stripes and softened the shoulder lamps. At 66.5 MB and nearly half a million triangles, it needs substantial reduction. |
| [Meshy](ash/meshy-6/01/quarter.png) | Best [front](ash/meshy-6/01/front.png). Retains collar lights, harness rings, belt clip and knee stripes. Clean, compact mesh. | Invented a [short pack with two large loops](ash/meshy-6/01/back.png), exposed the spine and added rear belt pouches. Glove fingers blend together. |
| [TRELLIS 2](ash/trellis-2/01/quarter.png) | Good chest plate shape, fabric creases and colour separation. Recognisable knee paint. | [Rear plate](ash/trellis-2/01/back.png) replaces the pack, belt clip is open and lights are missing. Heavy mesh with many disconnected pieces. |
| [TRELLIS](ash/trellis/01/quarter.png) | Readable overall pose, orange panels and dark visor in a 1.6 MB file. | Dark, soft textures, mitten-like hands, blocky pouches and an [oversized rear housing](ash/trellis/01/back.png). The white stripes merge. |
| [Tripo](ash/tripo-h3.1/01/quarter.png) | Strong paint wear, straps, pack vent and status light. 45,765 of 45,803 faces are quads. | [Rear three-quarter view](ash/tripo-h3.1/01/rear-quarter.png) reveals a second visor above the pack. Boots face away from the chest. The body needs structural repair before rigging. |

### Important limitation on the side views

I labelled the profile inputs backwards anatomically. [left.png](ash/references/left.png) faces screen right and [right.png](ash/references/right.png) faces screen left. The front has stripes on Ash's right knee, but the side art puts them on the opposite leg. Both multiview requests used the files as named. This could have contributed to Tripo's conflicting directions. It also weakens the evidence about Hunyuan's missing stripes. This is a ranking of these five outputs only.

The comparison matches profiles by camera side using the chest as the front. The rendered left side is compared to the left-facing reference, and vice versa. No output was mirrored. Before any further multiview run, correct the knee marking and verify each provider's camera convention. No paid reroll was made.

## Scoring

| Model | Front / 30 | Rear and profiles / 30 | Materials / 20 | Mesh / 20 |
| --- | ---: | ---: | ---: | ---: |
| Hunyuan | 25 | 28 | 17 | 12 |
| Meshy | 28 | 17 | 18 | 17 |
| TRELLIS 2 | 24 | 17 | 15 | 7 |
| TRELLIS | 16 | 10 | 7 | 12 |
| Tripo | 21 | 4 | 15 | 2 |

These are judgement scores for Drey. The front covers identity, proportions and markings. The rear and profiles cover the pack, stance and consistent orientation. Materials cover wear, clarity and separation of cloth, paint and metal. Mesh covers geometry, likely repair effort and triangle count. All five are unrigged single meshes. No deformation, Unreal frame time or cleanup time was measured.

I rendered each original in Blender 5.2.1 Cycles at 768 × 1152 with orthographic cameras, matched height, neutral lighting and the imported materials. Front and back three-quarter views reveal errors hidden by straight-on projections. The [front](ash/references/front.png) and [back](ash/references/back.png) references are based on the [lobby art](../../../mockups/Blackpine-v1/Art/crew.png) and [reference prompts](ash/prompts.md). The pack was inferred.

Silhouette overlap is a separate check. I thresholded foreground at mean linear RGB below 0.8 on white, aligned each bounding box by centre and scaled uniformly to 1,000 pixels high. The percentage is mean intersection over union across the four orthographic views. It measures outline only. A silhouette can match even if surface details are wrong.

| Model | Front | Back | Left side | Right side | Connected pieces | Boundary edges | Edges with >2 faces |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hunyuan | 90.45% | 91.43% | 90.93% | 91.13% | 1 | 0 | 0 |
| Meshy | 89.52% | 89.06% | 83.54% | 83.58% | 1 | 0 | 0 |
| TRELLIS 2 | 89.93% | 89.57% | 82.04% | 81.97% | 61 | 15 | 2,336 |
| TRELLIS | 87.21% | 87.57% | 82.58% | 82.69% | 1 | 0 | 0 |
| Tripo | 90.37% | 92.56% | 69.66% | 68.97% | 8 | 168 | 17 |

Connectivity uses triangle edges after grouping vertices at identical positions to ignore split UV seams. This does not test self-intersections or animation readiness. Each model folder contains the original, six renders, `measurements.json` and `request.json` with fal ID, submitted options, any returned seed and SHA-256. Reference names replace temporary upload URLs.

## Cost and inputs

Estimated total **$2.495 (about $2.50)** before tax. fal MCP returned no per-job charges and did not support request estimates for these endpoints. The figures use the product pages linked below. The four references were already available.

- [Hunyuan Pro 3.1](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d) used all views with PBR and default face count. *The page lists $0.375 base plus $0.15 each for PBR and multiview. MCP reported $0.02 per unit versus $0.015 in the original rate table. At 45 units and exactly $0.02, Hunyuan would cost $0.90, or 91 points per dollar, and the batch $2.72. The actual debit is unverified.
- [Meshy 6](https://fal.ai/models/fal-ai/meshy/v6/image-to-3d) used the front with textures and PBR.
- [TRELLIS 2](https://fal.ai/models/fal-ai/trellis-2) used the front at 1536 resolution. An initial rejection had no job ID. Only the successful submission ran.
- [TRELLIS](https://fal.ai/models/fal-ai/trellis) used the front with defaults.
- [Tripo H3.1](https://fal.ai/models/tripo3d/h3.1/multiview-to-3d) used all views with detailed textures and geometry, PBR and quad output.

Multiview models saw the pack design. The other three had to infer it. Scores reflect the usefulness of each workflow for Ash, with one sample each.
