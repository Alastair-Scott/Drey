# Blackpine loadouts

Press **L** on the Orbital chart or in the bay. Click a column or press **1** through **4**. Changing role clears ready. Press **Esc** or **L** to return, then ready up. Roles can repeat. Every role can interact with every objective.

| Key | Role | In Blackpine |
| --- | --- | --- |
| 1 | Lead | Burst rifle. A tap completes three pulses. |
| 2 | Scout | Shotgun. A short, wide fan hits several creatures together. |
| 3 | Heavy | Heavy MG. Holding fire increases the cadence over the first 0.65 seconds. |
| 4 | Medic | Pulse carbine and **Q** for a medkit. |

Left mouse fires and right mouse focuses. Rebind these actions in **Esc > Keybinds**. Camera shake controls the shot kick. The host resolves hits, deaths, Flight Log credit, healing and cooldowns. Visuals and audio run locally. One Scout blast can count several victims but awards at most one critical bonus per victim.

The Medic HUD shows the selected injured teammate and their health. Face a living ally within 12 m with a clear line of sight. Inside 3 m a teammate can also be behind you. **Q** restores up to 60 HP, capped at 100. Only a successful heal starts the 18 second cooldown. Solo Medics can heal themselves. The kit does not revive a fallen player.

The [lobby](../Orbital/README.md) retains the illustrated lineup. In the mission, each role has different armour attachments, held gear and poses on the same animated body. Your slot gives you Ash orange, Finch green, Rook gold or Pip white. Slots and roles persist through travel within a hosted session.

## Creature encounters

- Hollow Squirrels and the natural stage of the reveal keep the original coat. The four orange mutants use the [grey materials](../Assets/Coats.md). The Matriarch stays unchanged. With UE closed, run `python -B Tools/Creatures/GLBs/Coats/styles.py Original --apply` from the project root to restore the backed-up materials.
- Nibblers rush and bite. Springheels try a flank, cry twice and leap at the position they saw when they warned. Gallnuts try to keep 9 to 18 m away and warn every 10 to 15 seconds with a clear shot. Each pool lasts six seconds independently of its caster. Bulwarks commit to a straight rush after a 1.61 second warning, carrying players until blocked or interrupted. Rolling can escape the push.
- See [attack timings](../Blackpine/HeavyAttacks.md) and [combat audio](../Audio/README.md). The 28 new sounds use SFX. Shot effects use [Niagara](CombatArt.md). Pools use [M_CombatGlow](../../Content/Effects/CreatureDeath/M_CombatGlow.uasset), a project material with instanced mesh support. The moving [surface film](../../Content/Effects/CreatureDeath/M_AcidFilm.uasset) uses the same normal map as Blackpine Creek. The [generator](../../Tools/Effects/build_combat_glow.py) uses the same Python commandlet as the [death effects](README.md#creature-death-effects).

## Verification on 13 December 2026

UE 5.9 editor game runs used isolated profiles and staged encounters on Freight Pad. After removing the temporary encounter driver, both [DreyEditor](../../Saved/Integration/Arsenal/DreyEditor.log) and [Drey](../../Saved/Integration/Arsenal/Drey.log) built successfully for Win64 Development. The editor build retains the existing Fab dependency warning. The captures show in-game presentation under the pad lighting.


- [Lead](../../Saved/Integration/Arsenal/Lead/solo.log), [Scout](../../Saved/Integration/Arsenal/ScoutFinal/solo.log), [Heavy](../../Saved/Integration/Arsenal/Heavy/solo.log) and [Medic](../../Saved/Integration/Arsenal/Medic/solo.log) each selected a role, lost readiness after a change, readied again and travelled. A Lead tap completed its burst. Heavy accelerated. Scout registered one [special kill](../../Saved/Integration/Arsenal/ScoutFinal/Impact.png) and two [Nibbler kills](../../Saved/Integration/Arsenal/ScoutFinal/PackHit.png) with three kills in total. Logs include the earlier passes before the final presentation changes.
- A [listen host](../../Saved/Integration/Arsenal/Net/host.log) and [client](../../Saved/Integration/Arsenal/Net/client.log) ran on one PC with sound off. Both selected Medic and kept their [distinct highlights](../../Saved/Integration/Arsenal/Net/Patient.png). The host healed the peer from 30 to 90. An immediate repeat did nothing. The peer healed the host from 40 to 100. Both processes tracked the acid pool after the caster was removed. This first run predates the instanced material fix. The client logged a disconnect on scripted host shutdown.
- [Solo](../../Saved/Integration/Arsenal/Final/solo.log) confirmed the 100 HP cap, successful reuse after 18 seconds, both relays, core handoff, docking, defeat and [return with Medic selected](../../Saved/Integration/Arsenal/Final/Returned.png). [Keybinds](../../Saved/Integration/Arsenal/Final/Keys.png) includes the medkit.
- In the [enemy run](../../Saved/Integration/Arsenal/Enemies/solo.log), two Gallnut warnings were 11.1 s apart. The [Springheel](../../Saved/Integration/Arsenal/Enemies/Spring634.png) moved sideways, launched at +0.867 s and landed at +1.633 s. A [roll](../../Saved/Integration/Arsenal/Pool/solo.log) escaped an active push. After fixing early stops on raised floor markings, the [beacon test](../../Saved/Integration/Arsenal/Seam/solo.log) carried the player 4.93 m before contact and stopped a second push on removal of the Bulwark. A new headless [host](../../Saved/Integration/Arsenal/Push/host.log) and [peer](../../Saved/Integration/Arsenal/Push/client.log) test saw one charge damage both players once, with matching final positions.
- UE's offline mixer loaded six Orbital and 68 Blackpine waves. Four solo role recordings and the [enemy recording](../../Saved/Integration/Arsenal/Profile-solo/Saved/Audio/Mixer-37740-D2A7EF1546794E2878B86EA5C589DC1F.wav) contained signal with zero full-scale samples. The [combat reel](../../Saved/Audio/Combat.wav) is a separate offline audition.
- The [last solo run](../../Saved/Integration/Arsenal/Last/solo.log) showed the [impact](../../Saved/Integration/Arsenal/Last/Splash.png) and [moving acid surface](../../Saved/Integration/Arsenal/Last/Pool.png) after the first-use material fix. The pool inflicted 20 on landing, then 5 per pulse, including after the Gallnut was removed. The [mixer recording](../../Saved/Integration/Arsenal/Profile-solo/Saved/Audio/Mixer-26184-79D65C1F4645D9955385518CA86F145E.wav) peaked at -12.74 dBFS with zero full-scale samples.

This pass covers solo and two local processes. Four-player combat balance, high-latency movement, separate PCs, physical audio output, a cooked build and Steam are still unverified.
