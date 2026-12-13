# Nibbler anatomy rebuild

This is the current clay anatomy study, saved separately from NibblerV2. The older model, rigs, textures and Unreal assets are preserved. This file has not yet replaced the playable asset.

Open `NibblerAnatomy.blend`. The source is `Tools/Creatures/Anatomy/build_anatomy.py` from the project root. Blender units are metres, Z up, -Y forward.

Revision 7 removes the rectangular cheek connector entirely. A single lofted skull, cheek and chin envelope is fused with the neck and body; the tapered oral cavity is cut into that volume. The lower muzzle retreats into an overbite and the chin rises into the rear cheek. The chest is deeper, the waist tucked, and the ears broader. The tail rises up and rearward, with its plume descending beyond the rump rather than curling back over the body.

`Tail_Fur_Envelope_GUIDE` is a solid volume used to judge the eventual fur silhouette. It is not fur, skin or an export mesh. The thinner tail core is part of the continuous body.

`Previews` contains actual Cycles renders of this Blender geometry. No generated image is presented as model output. Reference concepts remain in `Assets/ConceptReferences/SquirrelMutationStudy`.

`anatomy_validation.json` records mesh connectivity, boundary/nonmanifold counts and three oral-cavity ray probes. The body is one closed component. A single remesh speck at the tapering tail tip, with eight vertices and a maximum dimension under 0.34 mm, is recorded before removal. These checks establish mesh structure, not artistic quality.

This is still a clay study. The facial planes, paws, shoulder transitions and reference likeness need further refinement. The corrected geometry has no rig, shared normal/mutant topology, UV textures or fur yet; those must be rebuilt around the new anatomy before replacing the Unreal asset.
