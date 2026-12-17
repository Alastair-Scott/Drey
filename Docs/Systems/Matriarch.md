# Matriarch at Freight Pad

The Matriarch roars from the south 24 seconds after docking. At 30 seconds she charges straight into the arena with two Nibblers per pilot. One Springheel joins her for one or two pilots, and two for three or four. If players cover the gap, the escort tries wider approaches within the live limits. The shuttle lands after 180 seconds. Retrieve the core from the beacon and board with it. If she is still attacking, perimeter packs and brood volleys continue until the squad repels her, boards or wipes.

She has [25,000 HP per connected pilot at spawn](Loadouts.md#matriarch-timing). At 40% she abandons her attack and runs for a gap in the perimeter. Advance the next pack within the existing caps. The server caps damage at the retreat point and awards the squad bonus once. No kill, corpse or death effect. Keep the retreat threshold off the HUD and flight log. The ordinary hold still lasts 180 seconds.

She walks upright and normally pursues the nearest living player. If a teammate stands farther away and a ranged move is ready, she can turn to face them instead. She commits to a target at the warning. Her swipe direction locks immediately. Later charges and brood volleys track that player. The boss bonus remains optional, credits the squad, and never delays boarding.

| Move | What to watch and listen for | How to avoid it |
| --- | --- | --- |
| Swipe | A shoulder pulls back with a claw scrape. At 1.05 s the claw sweeps a 140-degree arc up to 6 m in front of her. | Get behind her, leave the arc or time a roll through the hit. She can hit several players at once. |
| Brood | Her head lifts and her chest opens with a deep inhale. A roar at 1.60 s sends living Nibblers from her mouth, one every 0.18 s. | The fan leads a circling player. Reverse or cut across it after launch. The airborne mutants are vulnerable and cannot bite until at least 0.35 s after landing. |
| Charge | She lowers her head and stamps before rushing at 1.50 s. She can turn up to 14 degrees per second with more than 6 m ahead of her. | Delay the sidestep until she commits. A roll protects for its first 0.24 s. A wall or the first damaging contact stops her. She cannot carry a player like a Bulwark. |

The [five clips](../Assets/Matriarch.md) include a breathing idle and a two-footed walk. The [server](../../Source/Drey/DreyHeavy.cpp) chooses the action and replicates its start time. [Animation](../../Source/Drey/Brood/HeavyVisualComponent.cpp) and [audio](../Audio/README.md) follow that clock. A swipe costs 35 health and a charge costs 45. She starts a swipe within 5.2 m, a charge at 7.5 to 18 m and a brood attack at 7 to 26 m. Charge speed is 12 m/s for up to 1.5 s. Both she and the Bulwark predict half the travel time, capped at 0.5 s. They hold their heading for the final 0.18 s of the warning before steering during the rush. Springheels still predict their full 0.76 s flight at takeoff. The minimum intervals between charge warnings and between brood warnings are 10 and 13 seconds respectively. A brood volley takes priority over a charge when both are available.

The [encounter director](../Blackpine/Encounters.md#matriarch-brood) limits volleys to two, three, four or five animals according to living crew and available brood slots. Up to two volleys can be alive at once in addition to a full wave. One remaining slot allows a single Nibbler. No slots means no roar. A blocked trajectory, invalid landing or full brood roster can cancel individual launches. Once she has fired, the Nibblers survive their parent.

## Retreat and core checks on 17 December 2026

Both Win64 Development targets built after removing the temporary editor probe. Local UE 5.9 checks used accelerated defence time, scripted positioning, invulnerability and injected boss damage. The captures and logs are in the local archive.

- The [solo retreat](../../Archive/Local/Integration/Retreat/visualx/solo.log) crossed 40% with an oversized hit, stopped at 15,000 credited damage and counted zero kills. The [health bar](../../Archive/Local/Integration/Retreat/visualx/370.png) has no threshold mark. The run reached the east apron. In this pass the pilot was pushed out of pickup range. A [separate solo run](../../Archive/Local/Integration/Retreat/solo/solo.log) extracted with the Matriarch still active.
- The [listen host](../../Archive/Local/Integration/Retreat/net3/host.log) recorded 29,999 damage before retreat and 30,000 after. A subsequent hit added nothing. The [second player](../../Archive/Local/Integration/Retreat/net3/peer.log) saw the retreat, squad bonus and successful extraction before the host quit. Empty-handed boarding failed. After a scripted drop, the second pilot recovered the core and boarded for both. The original dock time stayed fixed.
- For a live playtest, compare concentrating on her with covering the carrier. Try dropping the core by disconnecting after landing. Check both the return to the mast and the sprint to the ramp under normal pressure. Fight duration, retreat routes around cover and four-player balance still need human play.

## Boarding check on 15 December 2026

Offline checks covered one to four players and up to 44 live Nibblers. With the last wave budget spent, ship arrival still allowed packs within the live cap while the Matriarch remained active. For a live check, clear ordinary enemies after +180 s and watch the host log for more pad packs. For the current encounter, repel her and check that releases stop after landing. Repeat and board with the core while she is still attacking.

## Charge and brood checks on 15 December 2026

In [solo editor game mode](../../Archive/Local/ChargeArc/Final/solo.log), both heavies changed heading during a rush. The entrance stayed straight. All four brood landed alongside ten ordinary Nibblers. In a [scripted sprint around the pad](../../Archive/Local/ChargeArc/Orbit/solo.log) the two landings bracketed the runner's direction of travel. The [listen host with three local clients](../../Archive/Local/ChargeArc/Team/host.log) reached 40 ordinary Nibblers plus ten brood before the final tight-circle aim adjustment. Both volleys landed. These checks used scripted positioning and invulnerability without Steam.

For a playtest, compare holding a constant strafe with reversing just after a charge starts. Try circling in both directions during a roar. Check that the outer landings cut across your route and that you can still evade by changing direction. The feel of the late dodge needs a human playtest.

## UE 5.9 checks on 13 December 2026

The Win64 Development [editor](../../Archive/Local/Integration/Queen/DreyEditor.log) and [game](../../Archive/Local/Integration/Queen/Drey.log) builds passed. Test evidence is in the local archive. The play sessions used editor game mode, scripted positions and inputs, without Steam. Solo used accelerated time to reach the encounter and invulnerability to isolate parts of the fight.

- [Extraction](../../Archive/Local/Integration/Queen/Check-normal/solo.log) started the boss in the south lane. From the shuttle the player saw her approach, spit two Nibblers, charge and swipe. Both Nibblers reached the pad. Boarding succeeded with the boss alive.
- [Contact](../../Archive/Local/Integration/Queen/Check-hurt/solo.log) cleared smaller enemies to isolate damage. Charge stopped on contact, taking health from 100 to 60. The [next wind-up](../../Archive/Local/Integration/Queen/Check-hurt/Contact778.png) started at 4.31 m, and the swipe took health to 20. Her arms extend ahead of her body, so the server checks 1.55 m ahead during a rush without widening the path.
- A scripted [move behind her](../../Archive/Local/Integration/Queen/Check-behind/solo.log) after the warning avoided the swipe. The [timed roll](../../Archive/Local/Integration/Queen/Check-dodge/solo.log) also avoided it. A [lateral roll](../../Archive/Local/Integration/Queen/Check-chargeRoll/solo.log) avoided the charge but the following swipe connected.
- The [solo mixer capture](../../Archive/Local/Integration/Queen/Final/solo.log) triggered each attack cue and two launch pops. The 28.59 s stereo recording peaked at -9.27 dBFS with zero full-scale samples. The later contact test peaked at -10.07 dBFS. These are offline Unreal mixer outputs.
- At normal speed with three local clients, the [listen host](../../Archive/Local/Integration/Queen/Live4/host.log) launched and landed all five Nibblers, reaching 40 nearby wave enemies. The [audio client](../../Archive/Local/Integration/Queen/Live4/peer3.log) arrived at the pad mid-volley, joined the roar 2.14 s in and played three launch pops. Its subsequent charge and swipe cues started within 60 ms of the server clock. The boss switched targets to that client and stopped on contact. All four processes exited cleanly.
