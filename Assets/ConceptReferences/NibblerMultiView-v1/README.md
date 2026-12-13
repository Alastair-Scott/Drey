# Nibbler multi-view reference pack v1

Eight separate 1536 x 1024 PNG references generated with the built-in imagegen tool from the six original sidechat concepts in `../SquirrelMutationStudy`. These are concept illustrations for modelling and image-to-3D input, not renders of the Blender asset.

## Files and view convention

| Form | Animal's left side, nose left | Animal's right side, nose right | Facing camera | Facing away |
|---|---|---|---|---|
| Normal | normal-left.png | normal-right.png | normal-front.png | normal-back.png |
| Mutant | mutant-left.png | mutant-right.png | mutant-front.png | mutant-back.png |

Each final image has an exact same-named `-prompt.txt`. `manifest.json` records image dimensions, SHA-256 hashes, generation input lineage and the prompt files. The reference gallery compares matching views. Do not upload a screenshot of the gallery or a collage as a single-image input unless the service explicitly supports character sheets.

## How to use

If the service offers multi-view image input, upload ONE form's four individual files into the corresponding view slots. Never mix normal and mutant references in one reconstruction. Some services name camera directions differently; use the actual image preview to confirm which flank belongs in each slot.

If the service accepts only one image, use a clear three-quarter image. The original `../SquirrelMutationStudy/01-unmutated.png` remains a useful single-image normal reference. A matching new mutant three-quarter image is included under `Supporting/mutant-threequarter.png`; it is supplementary and does not replace the four selected views.

The two forms should be generated separately as source assets. Independently generated meshes will not share vertex topology, UVs or rigs. A controlled mutation animation still needs retopology/deformation work to connect them. Body size is set later by uniform scaling in Blender or the exporter, not by image pixel size.

## Design decisions settled before generation

- Natural red squirrel ancestry: chestnut/copper coat, cream underside and muzzle, dark animal eyes, narrow rodent nose, tufted ears, clawed mammalian paws and one broad bushy tail.
- Tail sweeps up and rearward, away from the rump. Its free plume hangs behind the body rather than folding forward over the spine. In the rear elevation the plume naturally occludes parts of the head and back; do not invent hidden geometry from that occlusion.
- Neutral grounded quadruped stance and plain charcoal studio background, with no environment or loose objects that could become stray geometry.
- Mutant has four walking legs plus one bilateral pair of auxiliary scythe arms, six limbs total. The scythes attach just behind the shoulders, hang outboard and have clear elbow/forearm/blade structure. Their tips are above the floor. The far scythe is naturally occluded in strict profile.
- Mutant mandible is slim, curved and connected inside the head. Enclosed oral floor and rear cheek/hinge replace the disconnected jaw construction. Paired enlarged rodent incisors remain the signature teeth, with smaller side teeth.
- Burgundy organic plates, integrated rib relief and exposed crimson muscle retain the original mutant identity. Fur transitions are restrained enough to read the underlying joints. Final game fur should be built as its own groom/cards over clean anatomy, rather than depending on every generated hair fragment.

## Limits

The images were inspected for facing direction, overall identity, major limb arrangement, tail direction and framing. Generated views are approximately consistent art references, not measurement-perfect orthographic projections of a single underlying mesh. Small differences remain in fur, toes, teeth, scales and proportions. Resolve those while cleaning one coherent 3D creature; do not automatically combine inconsistent geometry.

Both the normal rear view and mutant profile received a targeted correction pass before selection. Prompts reference their input images in order. The source lineage records the intermediate inputs so the selected files are not mistaken for unedited first generations.
