# Blackpine creek and Springheel

## Controls

Mouse up looks up. Unreal's viewport sends positive Y for upward movement. [LookUp](../../Config/DefaultInput.ini) now cancels the negative legacy pitch scale. Leave the per-axis invert flags off. A fresh [game process](../../Saved/Integration/Creek/Vault/solo.log) reported 0°, +11.568° and 0° after equal and opposite test inputs. See [up](../../Saved/Integration/Creek/Vault/Up.png) and [level](../../Saved/Integration/Creek/Vault/Straight.png). Horizontal look is unchanged.

## Pounce

[Watch the six-second gameplay clip](../../Saved/Integration/Creek/Leap/Springheel.mp4). Listen for two rising calls at the mill or freight pad. Move sideways during the warning. The [Springheel](../../Source/Drey/DreyHeavy.cpp) commits to the player's position at the first call, up to 10 m away. It leaps at 0.85 s. Unreal moves the capsule through the world under gravity. The [rig](../Assets/HeavyStudies.md) subtracts the baked lift from the pose. The nominal flight lasts 0.76 s. The [sound](../Audio/README.md) uses that clock for the rush and landing, so the thud can precede contact on uneven ground. The server requires ground contact to resolve a single impact near the actual landing. The usual roll immunity and line of sight checks apply.

Both [editor](../../Saved/Integration/Creek/DreyEditor.log) and [game](../../Saved/Integration/Creek/Drey.log) Win64 Development builds passed. During a scripted 30 Hz pad hold the [first vault](../../Saved/Integration/Creek/Vault/solo.log) began at 37.533 s, launched at 38.400 s and made one contact at action time 1.700 s. The capsule rose from 752.15 cm to a sampled 928.59 cm. [Apex](../../Saved/Integration/Creek/Vault/Arc1164.png). The [follow-up](../../Saved/Integration/Creek/Dodge/solo.log) shows a limitation of strafing in a swarm. The Nibblers completely surrounded the stationary player, preventing sideways movement. [Jumping and strafing](../../Saved/Integration/Creek/Sidestep/solo.log) cleared the swarm and produced zero contacts at the first landing. The player had damage disabled in these scripted checks. The log reports nearby targets, not health removed.

On the final map a [listen host](../../Saved/Integration/Creek/Network/host.log) and [loopback client](../../Saved/Integration/Creek/Network/peer.log) ran the two-player dock encounter without graphics or sound. The first Springheel jumped at 0.85 seconds and landed at 1.65. Host and peer sampled first-jump capsule heights of 923 and 921 cm in world coordinates. Client rendering, latency over the internet and full-squad difficulty remain untested for this change.

## Terrain and water

The [terrain pass](../../Tools/Blackpine/watershed.py) replaces the visible low-detail floor, outcrops and blue blocks. Nanite meshes add contoured banks and stone clusters. The [materials](../../Tools/Blackpine/wilds.py) use gravel, moss, projected basalt and a moving water surface with displacement, crossing ripples and foam around rocks. The original collision and navigation stay in place beneath this layer. Water is a visual effect. It does not drive buoyancy, push characters or respond to footsteps.

[Walk along the creek](../../Saved/Integration/Creek/Route/Creek.mp4) or inspect the [torchlit bank](../../Saved/Integration/Creek/Route/Creek.png) and [ridge](../../Saved/Integration/Creek/Route/Ridge.png). The clips use game frames and the corresponding Unreal offline mix at fixed 30 Hz. The capture repeats the previous frame on scripted keypress frames.

The [saved map checks](../../Saved/Blackpine/Phase5/verified.json) match the pre-save results for 42 paths, 60 sightlines, five interactions and seven heavy spawn clearances. The level uses 469 additional bank stones and 367 wake masks. Compare [the channel](../../Saved/Blackpine/Phase5/Run.png), [bank](../../Saved/Blackpine/Phase5/Bank.png), [ridge](../../Saved/Blackpine/Phase5/Ridge.png) and [spillway](../../Saved/Blackpine/Phase5/Spillway.png).
