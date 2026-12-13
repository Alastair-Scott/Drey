# Blackpine movement and survival

Use the [launch instructions](README.md) and [mission route](Phase2.md). The [night and flight log update](BlackpineNight.md) adds the selected lighting, new creature detail levels and mission results. The [comparison](../../mockups/Blackpine-Horror/Directions.html) uses illustrative stats and concept art.

## Controls and damage

- WASD moves at 5 m/s. Hold Left Shift for 8 m/s. Space jumps. Sprint is unlimited in this pass.
- Tap Left Ctrl on the ground to roll along the movement direction, or forward from rest. The server accepts one roll per 1.1 s. Movement lasts 0.5 s at 9.5 m/s, subject to collision. A roll blocks incoming damage for the first 0.24 s. Jump and pulse resume after recovery. The camera widens briefly and restores the current focus.
- [Movement](../../Source/Drey/DreyCharacter.cpp) uses Unreal root motion. The server checks life, ground, cooldown, mission state and direction. Remote players wait for server acceptance. Try real network latency before tuning the dodge window.
- [Player state](../../Source/Drey/DreyPlayerState.h) replicates total kills, special kills and damage removed from the Matriarch over a single mission. Killing a Springheel, Bulwark or Gallnut adds one to both kill counters. A Matriarch kill contributes one total kill and the shared bonus. Damage is capped at remaining health. Respawns preserve the counters. Disconnects and return to Orbital discard that player state. The flight log now takes a snapshot at mission end and holds for 18 seconds.

## Pressure

The [encounter director](../Blackpine/Encounters.md) preserves the quiet opening and escalates from the mill to four overlapping waves on the pad. Full-team Nibbler budgets total 394 across the mission, including 248 on the pad. These are upper bounds. Wave windows close, groups need safe positions and new admissions slow when the nearby cap is reached. All living crew count, even if a player rushes ahead. [Audio](../Audio/README.md) protects warning calls and increases intensity with the swarm.

## Evidence from 13 December 2026

- [Editor](../../Saved/Integration/Phase3/DreyEditor.log) and [game](../../Saved/Integration/Phase3/Drey.log) Win64 Development builds passed. Existing engine Fab metadata warning on the editor build.
- [Rendered test](../../Saved/Integration/Phase3/Dodge/solo.log) measured 500, 800 and 500 cm/s as Shift was pressed and released. Right and forward rolls reached 950 cm/s. Attempts during recovery and in the air did not trigger a roll. An editor-only damage probe called Hurt(20) at +0.066 and +0.266 s. Health remained 100 then fell to 80. Removed the probe before the network and final builds. [Forward roll](../../Saved/Integration/Phase3/Dodge/Forward.png) and [focus recovery](../../Saved/Integration/Phase3/Dodge/Refocused.png) show the camera. The tuck is procedural and the lower body can still cross the bottom of frame.
- [Listen host](../../Saved/Integration/Phase3/Swarm/host.log) and [three](../../Saved/Integration/Phase3/Swarm/peer1.log) [local](../../Saved/Integration/Phase3/Swarm/peer2.log) [clients](../../Saved/Integration/Phase3/Swarm/peer3.log) saw three client rolls. The host alone travelled to the objectives using scripted placement. Four living players triggered 32, 36, 40 and 44 nearby Nibblers across the four surges. The last surge also had four specials alive. Each client observed one host kill, 115 Matriarch damage, the shared bonus and extraction. The [solo counters](../../Saved/Integration/Phase3/Stats/solo.log) recorded a Gallnut and Matriarch as two kills, one special and 55 boss damage.
- The [rendered solo pass](../../Saved/Integration/Phase3/Sound/solo.log) triggered the ridge turn, all nine wave events and extraction using fixed steps and scripted placement. The [offline mixer capture](../../Saved/Integration/Phase3/Sound/solo/Saved/Audio/Mixer-27408-36EEBF5C40FD46CA9FDF16B2953E82BB.wav) is 144.597 s, stereo at 48 kHz, peak -10.26 dBFS and RMS -29.09 dBFS with no full-scale samples. Listening balance on players' hardware is still open.
- The stress test used accelerated time, an invulnerable host, headless rendering and loopback networking. It measures concurrency and delivery. Survival at normal difficulty, sustained turnover, four-player graphics performance, Steam and packaging remain unverified.
