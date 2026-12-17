# Spillway Mill

Both approaches lead to the same yard. Relay A is on the northwest edge. B is just south of the bridge. Press the interact key (E by default) within 2.5 m with a clear view of the front panel. Either order works and one person can operate both switches.

| Crew at first press | Time to reach the other switch |
| --- | --- |
| Solo | 20 s |
| Two | 14 s |
| Three or four | 8 s |

The first press fixes the deadline for that attempt, excluding spectators. Repeat presses on the same switch do nothing. If time runs out, both switch lamps come back on, the mill checkpoint stays active and the squad can retry from either side. A late press can start the next attempt. Hold Interact beside a fallen teammate for three seconds to revive them. A full wipe here returns the crew to the checkpoint.

The second press starts the 60-second descent. Both 19 m leaves rotate from 68 degrees to level. The [host](../../../Source/Drey/DreySpillway.cpp) controls the deadline and opens the crossing. Clients derive the pose and HUD countdown from server time. The invisible barrier covers the deck, river and banks and blocks pawns only. The archive and east-bank encounters also require the open state. The crossing stays open once the leaves meet.

The [three waves](../../Blackpine/Encounters.md#wave-sheet) start 6, 24 and 42 seconds into the descent. Nibblers approach through the log stacks, turbine yard and both incoming trails. Springheels can flank from the approaches. Advance to Station 09 as soon as the bridge locks down. No kill quota or requirement to stand on a switch.

## Host checks

Use the [editor positions](../../Blackpine/README.md#host-checks) to reach the mill. Try crossing before touching a switch. Activate A, press it again, let the link expire and start over at B. Check the other player sees the countdown, then activate A. Attempt to jump or roll over the hinge during the descent. Run east from (29300, -2800, 710) through (33800, -2800, 710) after the signal. Check the climb, then recover the archive. A fresh game resets the crossing.

## Local verification, 13 December 2026

- The [saved level](../../../Archive/Local/Blackpine/Phase7/verified.json) passed 48 navigation paths, 60 reveal rays and 21 heavy clearance checks. The route measures 50.86 m from A to B and 50.08 m in reverse.
- The [solo sprint](../../../Archive/Local/Integration/Spillway/Route/solo.log) linked A to B in 6.57 game seconds including the delay before starting to run. The player used ordinary forward and sprint input between the switches. The test used scripted alignment and cleared Nibblers to measure the unobstructed run. Approach the front of each panel. A straight sprint into the side can leave the player without line of sight.
- The [solo game](../../../Archive/Local/Integration/Spillway/Final/solo.log) timed out A despite a repeated press, then linked B to A. A jump while raised and a roll during lowering both stopped at the west approach. The archive refused an early interaction. All three waves started on schedule, the host opened at 60.00 s with both leaves level, and the player sprinted across to X 351.98 m before the climb and archive tests. The core could then be collected.
- [A](../../../Archive/Local/Integration/Spillway/Final/First.png), [B](../../../Archive/Local/Integration/Spillway/Final/Second.png), [raised bridge](../../../Archive/Local/Integration/Spillway/Final/Raised.png), [halfway](../../../Archive/Local/Integration/Spillway/Final/Half.png) and [crossing](../../../Archive/Local/Integration/Spillway/Final/Down.png) are offscreen game captures after clearing the obstructing spruce and the terrain at the hinges.
- In the [two-player test](../../../Archive/Local/Integration/Spillway/Duo/host.log) the host received 14 s and a client linked B 1.62 s after A. A [four-player timeout](../../../Archive/Local/Integration/Spillway/Squad/host.log) left B untouched and the server reset A after 8.07 s.
- The [four-player host](../../../Archive/Local/Integration/Spillway/Live4/host.log) started an 8 s window and a client linked B 1.12 s later. All three waves ran with four living crew at each wave start. The host opened the crossing at 60.08 game seconds and all three clients logged level leaves within 47 ms of the host in wall time. The [rendered client](../../../Archive/Local/Integration/Spillway/Live4/peer1.log) received the turbine loop and latch sound. Its pawn stopped at X 295.28 m before opening and passed X 335.71 m afterwards.

Both Win64 Development builds passed ([editor](../../../Archive/Local/Integration/Spillway/DreyEditor.log), [game](../../../Archive/Local/Integration/Spillway/Drey.log)). These are local editor game sessions with scripted positions and inputs, accelerated waits, some invulnerability and periodic enemy removal to exercise reinforcement turnover. They verify mechanics and timing. Combat difficulty still needs human playtesting. Steam and packaged multiplayer were outside these checks.
