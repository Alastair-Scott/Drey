# Matriarch at Freight Pad

The Matriarch roars from the south 24 seconds after docking. At 30 seconds she charges straight into the arena. The hold lasts 180 seconds. She has 13,200 HP for each connected pilot at spawn. She walks upright and normally pursues the nearest living player. If a teammate stands farther away and a ranged move is ready, she can turn to face them instead. Her facing and aim lock when the warning starts. The boss bonus remains optional, credits the squad, and never delays boarding.

| Move | What to watch and listen for | How to avoid it |
| --- | --- | --- |
| Swipe | A shoulder pulls back with a claw scrape. At 1.05 s the claw sweeps a 140-degree arc up to 6 m in front of her. | Get behind her, leave the arc or time a roll through the hit. She can hit several players at once. |
| Brood | Her head lifts and her chest opens with a deep inhale. A roar at 1.60 s sends living Nibblers from her mouth, one every 0.18 s. | Move away from the original landing fan. The airborne mutants are vulnerable and cannot bite until at least 0.35 s after landing. |
| Charge | She lowers her head and stamps before rushing straight ahead at 1.50 s. | Move across her path. A roll protects for its first 0.24 s. A wall or the first damaging contact stops her. She cannot carry a player like a Bulwark. |

The [five clips](../Assets/Matriarch.md) include a breathing idle and a two-footed walk. The [server](../../Source/Drey/DreyHeavy.cpp) chooses the action and replicates its start time. [Animation](../../Source/Drey/Brood/HeavyVisualComponent.cpp) and [audio](../Audio/README.md) follow that clock. A swipe costs 35 health and a charge costs 45. She starts a swipe within 5.2 m, a charge at 7.5 to 18 m and a brood attack at 7 to 26 m. Charge speed is 12 m/s for up to 1.5 s. The minimum intervals between charge warnings and between brood warnings are 10 and 13 seconds respectively. A brood volley takes priority over a charge when both are available.

The [encounter director](../Blackpine/Encounters.md#matriarch-brood) limits volleys to two, three, four or five animals according to living crew and available swarm slots. One remaining slot allows a single Nibbler. No slots means no roar. A blocked trajectory, invalid landing or elapsed extraction timer can cancel individual launches. Once she has fired, the Nibblers survive their parent.

## UE 5.9 checks on 13 December 2026

The Win64 Development [editor](../../Saved/Integration/Queen/DreyEditor.log) and [game](../../Saved/Integration/Queen/Drey.log) builds passed. Test evidence under Saved is local. The play sessions used editor game mode, scripted positions and inputs, without Steam. Solo used accelerated time to reach the encounter and invulnerability to isolate parts of the fight.

- [Extraction](../../Saved/Integration/Queen/Check-normal/solo.log) started the boss in the south lane. From the shuttle the player saw her approach, spit two Nibblers, charge and swipe. Both Nibblers reached the pad. Boarding succeeded with the boss alive.
- [Contact](../../Saved/Integration/Queen/Check-hurt/solo.log) cleared smaller enemies to isolate damage. Charge stopped on contact, taking health from 100 to 60. The [next wind-up](../../Saved/Integration/Queen/Check-hurt/Contact778.png) started at 4.31 m, and the swipe took health to 20. Her arms extend ahead of her body, so the server checks 1.55 m ahead during a rush without widening the path.
- A scripted [move behind her](../../Saved/Integration/Queen/Check-behind/solo.log) after the warning avoided the swipe. The [timed roll](../../Saved/Integration/Queen/Check-dodge/solo.log) also avoided it. A [lateral roll](../../Saved/Integration/Queen/Check-chargeRoll/solo.log) avoided the charge but the following swipe connected.
- The [solo mixer capture](../../Saved/Integration/Queen/Final/solo.log) triggered each attack cue and two launch pops. The 28.59 s stereo recording peaked at -9.27 dBFS with zero full-scale samples. The later contact test peaked at -10.07 dBFS. These are offline Unreal mixer outputs.
- At normal speed with three local clients, the [listen host](../../Saved/Integration/Queen/Live4/host.log) launched and landed all five Nibblers, reaching 40 nearby wave enemies. The [audio client](../../Saved/Integration/Queen/Live4/peer3.log) arrived at the pad mid-volley, joined the roar 2.14 s in and played three launch pops. Its subsequent charge and swipe cues started within 60 ms of the server clock. The boss switched targets to that client and stopped on contact. All four processes exited cleanly.
