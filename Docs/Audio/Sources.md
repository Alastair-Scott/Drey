# Audio rights and sources

Blackpine audio, 13 December 2026. Total acquisition cost £0. The movement, weather and flight log passes reuse the same 49 waves. Rain and boot spray use filtered and retimed portions of Creek_Loop, which includes the three CC0 water loops credited below. The flight log reuses the original Bay_Loop. The original composition, synthesis, arrangements and edits are project work in [Tools/Audio](../../Tools/Audio). No third-party music, instrument library, voice service or paid plug-in. The rhythm layers include the wood recording below. Pulse uses only original oscillator sweeps and filtered noise. TurnBreath combines original filtered noise, reversed snarl and mouth grains. Blood, HeadBurst and Goo use the same CC0 materials listed below.

## Original combat pass

13 December 2026, version 1. The 28 [combat waves](../../Assets/Audio/Waves/Combat) are original Drey project work. [Synthesis source](../../Tools/Audio/combat.py) uses seeded noise, oscillators, pitch curves, filtered vocal resonances and generated reflections. The role cues, hit confirmations, medkit, bites and heavy attacks use no samples or external recordings. Cost £0. No additional third-party licence, attribution or royalty applies to these cues. The project can modify and distribute the cooked SoundWaves with Drey. The [auditions](../../Tools/Audio/combat_mix.py) and Python tools stay outside the package.

## Earlier environmental, creature and score sources

All seven recordings or archives were downloaded directly from the linked OpenGameArt pages at £0 on that date. Each page designated the material [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), allowing edits and distribution in a packaged Windows game, including commercial use. No attribution, share-alike or separate redistribution fee required. These author names serve as optional credits. No upstream version numbers were listed. [SHA-256](../../Assets/Audio/CC0/SHA256.txt) identifies the exact downloads retained in this project.

| Author and listing | Download | Use |
| --- | --- | --- |
| isaiah658 · [Ambient Bird Sounds](https://opengameart.org/content/ambient-bird-sounds) | birds-isaiah658_0.ogg | Three distant phrases, filtered and retimed |
| Voltiment555 · [Rabbit Eating](https://opengameart.org/content/rabbit-eating) | RabbitEating.wav | Chewing, footfalls, jaw, breath, impacts and gear transients |
| TinyWorlds · [Different steps](https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud) | [kdd]DifferentSteps_0.zip | Leaves 01/02, gravel, wood 01–03 for movement, canopy, mill and percussion |
| rubberduck · [40 water, splash and slime effects](https://opengameart.org/content/40-cc0-water-splash-slime-sfx) | water-splash-slime-sfx.zip | Three water loops, slime 04 and splash 03 for creek, turn, blood and Gallnut |
| Zane Little Music · [Deep Bone Crack/Break SFX](https://opengameart.org/content/deep-bone-crackbreak-sfx) | deep_breaks.zip | Deep Break 2, 5, 7, 9 and 10 for the transformation, HeadBurst and breach |
| Darsycho · [Monster Snarls](https://opengameart.org/content/monster-snarls) | monster-snarl-attack.ogg and monster-snarls-2_0.ogg | Edited, repitched throats beneath original calls |

Ship the cooked assets referenced from /Game/Audio. Keep the CC0 downloads, WAV sources, offline Python dependencies, FFmpeg binary and auditions out of the game. The build tools decode to PCM offline and add no playback dependency.
