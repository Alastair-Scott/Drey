# Fallen creatures and Gallnut warning

## Integration

Call `UNibblerVisualComponent::LeaveBody(FinalWound, KickDirection)` or `UHeavyVisualComponent::LeaveBody()` on each receiving machine immediately before the enemy is destroyed. Both death multicasts do this. [ABroodBody](../../Source/Drey/Brood/BroodBody.cpp) is a local, transient actor with no replication. Each client simulates its own fall. Poses can differ across machines and players joining later will only see subsequent deaths. Dedicated servers do no visual work.

Each drop uses the living skin's world transform, scale, single-node clip and current clip time. This includes the Springheel offset in flight. During mutation the two rigs have incompatible topology, so one intact body is chosen using the head's 30 cm reveal threshold. An independent material instance holds the corresponding fully natural or fully changed mask.

On a lethal kick, the host sends the suit's forward direction with the Nibbler death cue. Each peer launches the local ragdoll at 9 m/s forward and 5.5 m/s upward, replacing its incoming velocity. Each body starts with the corresponding velocity for a tumble around the centre of mass. A zero direction keeps the usual fall. Heavy enemies keep their original death behaviour.

Chaos runs against WorldStatic only. The live ragdoll ignores pawn, projectile, camera and trace queries. After 1.85 seconds (3 seconds for kicked Nibblers and the Matriarch), the local bone pose is copied to a non-ticking poseable mesh. The ragdoll is destroyed. The frozen mesh has no collision, navigation, shadows or animation and skips LOD 0 when a cheaper LOD exists. A trace checks the pelvis against the floor. If the fall missed the ground or stopped prematurely it can project to the ground, including a side roll for immediate fallback. No supported ground within 50 m of either the fallen pelvis or the initial drop means the cosmetic is discarded.

Six bodies may simulate per world. A seventh settles the earliest immediately. Up to 48 bodies stay until level travel, with the oldest retired first. The cap includes active bodies. Frozen bodies do not follow later changes to scenery.

## Gallnut

The warning uses two shadowless lights attached to `pouch_1_L` and `pouch_1_R` in [HeavyVisualComponent.cpp](../../Source/Drey/Brood/HeavyVisualComponent.cpp). The existing skin and its veins remain visible. No extra material, orb or asset is required. The lights are created on first charge and hidden between attacks. Intensity per side reaches 2.62 cd halfway through the warning and 15 cd at 1.12 s, fading out by 1.33 s. Interrupting the action hides both lights immediately. The projectile and pool own their separate effects.

A surface sample of the original-colour close derivative placed the glossy yellow-green cheek at about 13.5 cm lateral, 50.4 cm forward and 40.9 cm high before the runtime scale. The lights sit just beyond the surface at +/-21, 59, 41 cm in reference mesh space. The inverse bind transform converts each point to pouch-local space. Radius is 63 cm in the world.

## Checks

The six installed mesh packages reference matching physics assets with pelvis, skeletal bodies and constraints. The installed Gallnut skeleton contains both pouch names. The charge and fade were sampled offline. No editor asset changes or additional build modules.

On the [Freight Pad](../../Archive/Local/Integration/Phase10/ArtFinal/solo.log), the two pouches brightened at about 25 m and dimmed as the projectile left. Gallnut, Springheel, Bulwark and three Mutants simulated and [stayed on the ground](../../Archive/Local/Integration/Phase10/ArtFinal/Near.png). An earlier floor check had pushed two Nibblers down at freeze. The revised check preserves normal falls, including the 20.3 cm hip height in this run.

The [stress run](../../Archive/Local/Integration/Phase10/StressFinal/solo.log) recorded 56 Nibbler drops, 48 retained with six active, then 48 retained with none active. Adding the Matriarch kept the count at 48 and she settled at 3.03 seconds. In a separate two-player run the [host](../../Archive/Local/Integration/Phase10/Guest/host.log) and [guest](../../Archive/Local/Integration/Phase10/Guest/peer.log) both logged a Springheel and a Mutant settling after 1.90 seconds. Each kept two resting bodies.

For the next combined run, check a sloped bank, a mid-vault Springheel and a close pack on host and client. Watch for sinking, jitter and pose changes at freeze. With LogTemp Verbose, `Brood settled` reports the mesh name, age, physics flag and pre-correction pelvis height. Check that movement and traces pass through the bodies. Watch Gallnut from the front and side with the torch off and on, including a charge interrupted by death.
