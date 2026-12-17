# Blackpine creature sizes

The first four [Squirrels](../../Source/Drey/DreyNibbler.h) at Pod Hollow use the existing base model, forage and flee. They never turn or count as enemies. A separate trail subject still starts on the base rig, watches for 1.4 s and grows into a Nibbler over 3.4 s. Both reveal skins share the ground pivot and size curve. Wave Nibblers start fully grown.

These are full rest-pose dimensions from the [rigged GLBs](../Assets/README.md) multiplied by the runtime scale. Length includes tails and height includes ears. Follow each name for an in-game capture.

| Creature | Reference | Scale | Width x length x height (m) | Capsule radius / half-height (cm) |
|---|---|---:|---|---|
| [Squirrel](../../Archive/Local/Integration/Scale/Route/Flee.png) | Original base | 1.00 | 0.26 x 0.72 x 0.46 | 18 / 24 |
| [Nibbler](../../Archive/Local/Integration/Scale/Trail/Chase.png) | Small dog | 1.05 | 0.38 x 0.88 x 0.55 | 18.9 / 25.2 |
| [Springheel](../../Archive/Local/Integration/Scale/View/Springheel.png) | Large dog | 1.10 | 0.95 x 1.60 x 0.90 | 37.4 / 45.1 |
| [Gallnut](../../Archive/Local/Integration/Scale/View/Gallnut.png) | Horse | 2.25 | 1.07 x 2.88 x 1.93 | 54 / 96.75 |
| [Bulwark](../../Archive/Local/Integration/Scale/View/BulwarkNear.png) | Hippo | 1.23 | 2.11 x 3.26 x 1.91 | 79.95 / 95.94 |
| [Matriarch](../../Archive/Local/Integration/Scale/View/MatriarchNear.png) | At least 6 m tall | 1.75 | 9.59 x 10.50 x 6.55 | 245 / 327.25 |

[Heavy scales](../../Source/Drey/DreyHeavy.h) drive the mesh, pursuit stride, capsule, spawn height and Springheel lift correction. Original assets, movement speeds, attack clocks, health, damage and wave budgets are unchanged. Collision covers the body. Extended arms and tails can pass through scenery.

## UE 5.9 verification, 13 December 2026

- [Solo route](../../Archive/Local/Integration/Scale/Route/solo.log) confirmed four non-hostile Squirrels with one visible rig each. The ridge Nibbler reached full scale and attacked 4.8 s after the stop. The Matriarch entered at dock +50 s, crossed the 9 cm step onto the pad and reached the crew through the active swarm. [Creek and 14 unique special placements](../../Archive/Local/Integration/Scale/Sites/solo.log) included both boss entrances.
- [Station entrance](../../Archive/Local/Integration/Scale/Trail/solo.log) and [service doorway](../../Archive/Local/Integration/Scale/Rear/solo.log) both admitted the Bulwark. Nibblers emerged from the rear climb point near (367, -35, 7) m. The [staged pad run](../../Archive/Local/Integration/Scale/View/solo.log) isolated each heavy. Springheel returned to its initial floor height after the [leap](../../Archive/Local/Integration/Scale/View/SpringheelLeap.png).
- The [listen host](../../Archive/Local/Integration/Scale/Peer/host.log) and [loopback client](../../Archive/Local/Integration/Scale/Peer/peer.log) reported matching visual scales for all six creatures. The client logged a disconnect when the scripted host quit first. Both processes exited normally. Tests used offscreen rendering and scripted placements. No remote internet or packaged session was tested.
- [Offline measurements](../Assets/HeavyStudies.md) of all four Matriarch detail levels at 10 ms intervals found heights of 6.31 to 6.69 m through pursuit and roar. The far mesh can clear the ground pivot by up to 3.52 cm. Terrain and Unreal animation compression may affect contact.

The temporary measurement command was removed before the final Win64 Development builds. See [DreyEditor](../../Archive/Local/Integration/Scale/DreyEditor.log) and [Drey](../../Archive/Local/Integration/Scale/Drey.log).
