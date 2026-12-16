# Audio rights and sources

## Industrial horror effects

On 15 December 2026 Alastair's free ElevenLabs account generated 32 effects via CLI 1.18.0 using eleven_text_to_sound_v3, MP3 44.1 kHz at 128 kbps. Eight auditions and 24 additional calls used 2,103 credits in total according to the account counter. No retries or purchases. The [take manifest](../../Assets/Audio/ElevenLabs/takes.json) records prompts, durations, influence and loop settings. Keep source MP3s outside the build. [The renderer](../../Tools/Audio/industrial.py) cuts and layers the takes with original synthesis and CC0 contacts, metal, gravel, voice and impact material listed below. Game PCM is 48 kHz, 16 bit.

Keep this build personal and non-commercial under the [ElevenLabs terms](https://elevenlabs.io/terms-of-use). Include [Audio-Credits.txt](Credits.txt) with the Windows build and credit elevenlabs.io in the title of any published free-plan material. Recheck permissions before wider distribution. The existing CC0 licences apply only to their respective recordings.

## Earlier sources

Blackpine audio, 13 December 2026. Total acquisition cost Â£0. The movement, weather and flight log passes reuse the same 49 waves. Rain and boot spray use filtered and retimed portions of Creek_Loop, which includes the three CC0 water loops credited below. The flight log reuses the original Bay_Loop. The original composition, synthesis, arrangements and edits are project work in [Tools/Audio](../../Tools/Audio). The procedural score predates the Suno mixes below. The rhythm layers include the wood recording below. Pulse uses only original oscillator sweeps and filtered noise. TurnBreath combines original filtered noise, reversed snarl and mouth grains. Blood, HeadBurst and Goo use the same CC0 materials listed below.

## Music for personal use

Music generated with [Suno](https://suno.com/) by Alastair Scott on the free tier, supplied on 13 December 2026. Cost GBP 0. Keep the Suno credit with the game. Use these tracks only for this personal, non-commercial project under the [Suno terms](https://suno.com/terms). The CC0 permissions for the recordings below do not extend to this music. No model version was supplied.

On 16 December 2026 Alastair supplied one additional Suno track, Drey - Exploration. The [separate archive](../../Assets/Audio/Exploration.zip) preserves the unmodified 48 kHz stereo Opus M4A, Suno ID `dce8bf03-bdba-4005-8d63-2ea8640b903a`, SHA-256 `800f5bc72246d5bbc282ccfc8a5faf256952a791e043c359e47199a973f9a5f2` for the M4A. Plan, model and download cost were unspecified. Keep the same personal-use scope and Suno credit. The [renderer](../../Tools/Audio/music.py) balances levels and crossfades the ending over the opening. No stem separation or additional generation was used.

The [original archive](../../Assets/Audio/Suno.zip) holds the six unmodified stereo Opus M4A downloads from 13 December. Its SHA-256 is `ee86fb78666a8a1a1146c6459a1ac102566f6a9465309bcf9255c0d0ebdc62ab`. The duplicate MP3 encodings are unnecessary. The original name maps to A and the (1) download maps to B. Orbital lobby maps to Orbital, Blackpine combat to Blackpine and Extraction and Matriarch to Matriarch. [Preparation](../../Tools/Audio/music.py) trims the combat openings, balances levels and fades loop boundaries. Keep the archive and WAVs out of the package. Only cook the [SoundWaves](../../Content/Audio/Music).

## Crew foley and the south gap

15 December 2026, version 1. [field.py](../../Tools/Audio/field.py) renders seven crew cues from Steel, wood02, leaves02, gravel and original synthesised contacts. The distant Matriarch call uses Grumble, Shriek, both monster recordings and an original simulated echo. All recordings are the existing CC0 sources below. No additional acquisition, fee or attribution is required.

## Matriarch attacks

13 December 2026, version 1. The [five attack cues](../../Assets/Audio/Waves/Matriarch) reuse CC0 recordings listed below, with original bass and air layers. [Edit source](../../Tools/Audio/queen.py) uses Steel and gravel for claw scrapes, breaks, wood and leaves for weight and contact, Wet and slime for mouth sounds, and Growl, Snarl, Grumble, Shriek and both monster recordings for the throat. No new downloads or fees. The CC0 recordings permit editing and distribution with the packaged game without required attribution. The cooked cues contain no music. Keep the [audition](../../Tools/Audio/queen_mix.py) with the private project as it includes both personal-use finale arrangements.

## Combat recordings

13 December 2026, version 2. The [28 combat waves](../../Assets/Audio/Waves/Combat) combine field recordings with original low-frequency accents and filtered air. All the third-party inputs below are marked [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) on their source pages. They cost £0 and permit edits and distribution in the packaged game without attribution. No subscription, Epidemic Sound recording or separate download by players is required.

[Combat edits](../../Tools/Audio/combat.py) use selected mono 48 kHz PCM16 excerpts in [CC0](../../Assets/Audio/CC0). They are peak normalised to 93% and start at the beginning of the listed source unless noted. The [SHA-256 manifest](../../Assets/Audio/CC0/SHA256.txt) identifies the exact inputs to the renderer. The source pages give no version numbers. Keep source recordings and [auditions](../../Tools/Audio/combat_mix.py) outside the build.

| Author and listing | Source selection | Input and use |
| --- | --- | --- |
| Ben Jaszczak and team, [The Free Firearm Sound Library](https://opengameart.org/content/the-free-firearm-sound-library) | [Prepared SFX Library.7z](https://opengameart.org/sites/default/files/Prepared%20SFX%20Library.7z), C_27P first 8.1 s, M_26P 0.96 s each from 1.134 / 6.101 / 10.739 s, G_33P 90 ms each from 0.288 / 0.392 / 0.492 s and W_24P 0.95 s each from 0.752 / 5.374 s | Outdoor, Timber, Snap and Valley, close reports and forest echoes |
| kurt, [Gunshots](https://opengameart.org/content/gunshots) | 22 Magnum.wav, Unkown.wav to 4.8 s, Black Powder.wav to 2.22 s | Crack, Boom and Thump, varied close reports |
| kyles, [metal impact](https://freesound.org/people/kyles/sounds/406197/) | [HQ MP3](https://cdn.freesound.org/previews/406/406197_612689-hq.mp3), first 2.6 s | Steel, impacts and armour |
| EricsSoundschmiede, [gore](https://freesound.org/people/EricsSoundschmiede/sounds/494688/) | [HQ MP3](https://cdn.freesound.org/previews/494/494688_1106446-hq.mp3), first 14 s | Wet, hits, bites and acid |
| qubodup, [Dog Snarl Grunt Grumble](https://opengameart.org/content/dog-snarl-grunt-grumble) | Three FLACs from dog_0.7z | Growl, Snarl and Grumble, throat layers |
| popthebubbles4 via qubodup, [Peacock Scream](https://opengameart.org/content/peacock-scream) | peacockscream.flac | Shriek, Springheel warning and Matriarch roar |

The mix also uses the existing CC0 breaks, gravel, leaves, water, slime and monster snarls below.

## Earlier environmental, creature and score sources

All seven recordings or archives were downloaded directly from the linked OpenGameArt pages at Â£0 on that date. Each page designated the material [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), allowing edits and distribution in a packaged Windows game, including commercial use. No attribution, share-alike or separate redistribution fee required. These author names serve as optional credits. No upstream version numbers were listed. [SHA-256](../../Assets/Audio/CC0/SHA256.txt) identifies the exact downloads retained in this project.

| Author and listing | Download | Use |
| --- | --- | --- |
| isaiah658 Â· [Ambient Bird Sounds](https://opengameart.org/content/ambient-bird-sounds) | birds-isaiah658_0.ogg | Three distant phrases, filtered and retimed |
| Voltiment555 Â· [Rabbit Eating](https://opengameart.org/content/rabbit-eating) | RabbitEating.wav | Chewing, footfalls, jaw, breath, impacts and gear transients |
| TinyWorlds Â· [Different steps](https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud) | [kdd]DifferentSteps_0.zip | Leaves 01/02, gravel, wood 01â€“03 for movement, canopy, mill and percussion |
| rubberduck Â· [40 water, splash and slime effects](https://opengameart.org/content/40-cc0-water-splash-slime-sfx) | water-splash-slime-sfx.zip | Three water loops, slime 04 and splash 03 for creek, turn, blood and Gallnut |
| Zane Little Music Â· [Deep Bone Crack/Break SFX](https://opengameart.org/content/deep-bone-crackbreak-sfx) | deep_breaks.zip | Deep Break 2, 5, 7, 9 and 10 for the transformation, HeadBurst and breach |
| Darsycho Â· [Monster Snarls](https://opengameart.org/content/monster-snarls) | monster-snarl-attack.ogg and monster-snarls-2_0.ogg | Edited, repitched throats beneath original calls |

Ship the cooked assets referenced from /Game/Audio. Keep the CC0 downloads, WAV sources, offline Python dependencies, FFmpeg binary and auditions out of the game. The build tools decode to PCM offline and add no playback dependency.
