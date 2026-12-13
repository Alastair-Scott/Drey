# Squirrel mutation modelling reference

Six PNG images generated with the built-in image generation tool. These are art-direction and anatomy references for 3D modelling, not renders of the current game asset.

## Reference images

- [Normal cat-sized squirrel](01-unmutated.png)
- [Early mutation onset](02-onset.png)
- [Mid-mutation with emerging scythes](03-emergence.png)
- [Fully mutated squirrel predator](04-mutated.png)
- [Normal form: side, front and rear study](05-unmutated-turnaround.png)
- [Mutated form: side, front and rear study](06-mutated-turnaround.png)

## Design intent

- The original animal is an anatomically natural red squirrel enlarged to domestic-cat scale. Target body length is about 55 cm excluding a 45 cm tail, and shoulder height about 28 cm. These are modelling targets, not measurements recovered from the images.
- Use the same chestnut coat, cream underside, tufted ears, narrow rodent nose and single broad curling tail across the sequence.
- The mature mutation has four primary walking legs plus one symmetrical pair of shoulder-rooted scythe arms, six limbs in total. The auxiliary pair develops from buds behind the original forelegs.
- The final torso elongates and lowers, with exposed muscle and tendon, grown dark burgundy chitin, patchy retained fur and segmented armour beneath the single tail.
- Use the four three-quarter images to guide the progression and materials. Use the two turnaround sheets as additional shape guides.
- Generated views are approximately consistent rather than exact orthographic construction drawings. Resolve differences in limb attachment, jaw/teeth and proportions while building one coherent 3D mesh and rig. Preserve squirrel incisors as an identity cue instead of copying every generated tooth literally.
- The main modelling work should establish the underlying anatomy, then add fur, tissue transitions and chitin. The reference pack does not imply a topology-changing transformation can be reproduced through one simple morph target.

## Exact generation prompts

Each PNG has a same-named `-prompt.txt` file with the exact prompt used. The baseline was generated from text. Stage 02 referenced stage 01. Stage 03 referenced stages 02 and 01. Stage 04 referenced stages 03 and 01. The normal turnaround referenced stage 01; the mutated turnaround referenced stage 04.

All images were generated using the built-in image generation tool with an opaque charcoal studio background. No existing game meshes or modelling scripts were changed to create this pack.
