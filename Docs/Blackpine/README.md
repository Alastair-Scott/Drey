# Blackpine mission

Open `/Game/Blackpine/Maps/L_Blackpine` in UE 5.9. Keep the level GameMode unset. The shared prefix selects DreyGameMode.

## Recovery facilities, 15 December 2026

See [Frontier](Frontier.md) for the runtime Pod Hollow, mill, laboratory and extraction visuals, rebuild commands and inspection points. The original level retains the collision and navigation.

## Forest, mist and spillway, 13 December 2026

The [Phase 9 handoff](Weather.md) covers the replacement spruce stands, moving volumetric mist, open gates and the new waterfall.

## Industrial remnants, 13 December 2026

The [trail lighting pass and gameplay capture positions](Remnants.md) cover removed signboards, guide posts, interrupted chain-link fencing, slack cables and caged lights. Follow the wet tyre tracks at the fork. The two relay letters, building and exit markings remain. Earlier screenshots below document the map before this pass.

## Spillway drawbridge, 13 December 2026

The mill has two 19 m leaves with integral rails, steel ribs and amber deck markings. The fixed banks carry the bearings, work lights and red warning columns. The level saves both leaves flat with unit scale and zero rotation. Locate the movable StaticMeshActors by **actor tag**. Use world pitch with yaw and roll zero.

| Label | Tag | Hinge in world cm | Raised pitch |
| --- | --- | --- | --- |
| BridgeWest | Blackpine.BridgeWest | 29600, -2800, 600 | +68 degrees |
| BridgeEast | Blackpine.BridgeEast | 33400, -2800, 600 | -68 degrees |

The tips meet at X 31500. Width is 900 cm. The hidden static deck and side rails provide collision and navigation even when raised. Runtime must block the full crossing until the descent ends. For host tests face east at (29300, -2800, 710), then walk through (31500, -2800, 710) to (33800, -2800, 710). The [host checks](#host-checks) below give the new switch positions. Earlier gameplay logs predate the move.

**Editor checks.** The [fresh reload](../../Archive/Local/Blackpine/Phase7/verified.json) passed 48 navigation paths, 60 reveal sightlines, 21 heavy clearances and the forest instance checks. The Phase 7 navmesh measured 50.86 m from A to B and 50.08 m in reverse. The straight crossing between test points is 45 m. A second, capsule-swept route between cabinets goes south around A, past (264, -39) and (271, -39) in metres, then east to B. Both switches have a clear line to their marker. The editor checks cover geometry and clearance. Integration owns the moving gate, multiplayer timing and gameplay tests. The [raised pose](../../Archive/Local/Blackpine/Phase7/Raised.png) and [flat pose](../../Archive/Local/Blackpine/Phase7/Down.png) were captured at the mill. The [visual terrain](../../Tools/Blackpine/watershed.py) sits at least 4.5 cm below both fixed plates. An offline comparison of the two FBXs found 110 adjusted heights under the aprons and no change to the other 506,356 vertices. The collision mesh and hinges stayed fixed. See the [east bank](../../Archive/Local/Blackpine/Phase7/East.png).

The [A shoulder view](../../Archive/Local/Blackpine/Phase7/AtA.png) previously crossed a cosmetic spruce at (245.8431, -51.0488) m. Phase 7 removes that one instance, leaving 15,795. The [B shoulder view](../../Archive/Local/Blackpine/Phase7/AtB.png) needed no tree removal. These editor cameras use the 2.6 m boom with 60 cm shoulder offset and face east. Check both again with the player present.

**Reproduction.** Start from the existing forest pass and its generated inputs. The [Blender script](../../Tools/Blackpine/bridge_geometry.py) exports five FBXs and an assembly manifest to Saved/Blackpine/Spillway. The [editor pass](../../Tools/Blackpine/spillway.py) changes the existing mill and beacon mesh assignments, relocates the cabinets and rebuilds navigation. Apply backs up the map and any existing Spillway packages. On a map that already has the drawbridge, use Phase 7 Trim to clear only the camera tree. The apron relief is part of the saved Phase 5 visual terrain package and its generator. Verify opens a fresh editor, captures both poses and exits without saving.

~~~powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python-exit-code 1 -P "$PWD\Tools\Blackpine\bridge_geometry.py"
& .\Tools\Blackpine\Phase1.ps1 Apply -Phase 7
& .\Tools\Blackpine\Phase1.ps1 Verify -Phase 7
~~~

## Opening forest, 13 December 2026

The [overgrowth pass](Overgrowth.md) surrounds the pods and both western approaches with spruce, grass, ferns and deadfall. It added muddy tracks with broken reflections. The later industrial pass removed the signs. The saved map passed a separate UE 5.9 reload with all 42 paths and 60 reveal sightlines intact. See the [test results and handoff](Overgrowth.md#saved-and-checked-on-13-december-2026) for screenshots, backups, limits and reproduction steps.

## Squirrels and creature sizes, 13 December 2026

The four Hollow foragers now spawn as `ADreySquirrel`. The occupied-trail turns and waves still spawn `ADreyNibbler`. The director tests cover at 53 cm for a mutant, 100 cm for Springheel and 200 cm for Gallnut or Bulwark. The [offline size checks and gameplay handoff](Encounters.md#creature-scale-and-clearance) cover the changed capsules, Station thresholds and pad entry. All Unreal evidence below predates this resize. The mission pass changed no map packages and ran no builds or Unreal sessions.

## Creek, outcrops and terrain, 13 December 2026

The map keeps the original valley and outcrop collision below a new visual surface. The earlier box stream, old faceted meshes and raised snow discs are hidden. The creek occupies the south side of the trail between x=30 and 233 m. Water runs from both grades into the low pool near x=130 m. The same material runs over the five spillway gates and along the tailrace. Two layers of travelling normals, small vertical displacement, moving crest highlights and foam at 367 stone positions break up reflections. The opaque surface uses the existing scene lighting and a sky tint at grazing angles. It adds no swimming, buoyancy, footstep handling or simulated fluid contact.

The new Nanite terrain follows the original floor through the walking lanes. The mesh blends gravel, moss and basalt, with half-metre samples around the stream. Irregular, weathered crags and scree replace the original 1,275 boulders. There are 469 additional rock placements along the trail walls and banks. They are decorative. The visible shapes and underlying collision can differ near the banks and steep slopes. Preserve the original collision proxies when editing the level.

The final [editor reload](../../Archive/Local/Blackpine/Phase5/Verify-20261213-040515-365.log) reported zero map warnings or errors. The [verification results](../../Archive/Local/Blackpine/Phase5/verified.json) match the previous map's 42 path lengths, 60 reveal traces, five interaction distances and seven heavy clearances. All 2,739 capsule samples passed. On reload the new meshes and all 469 extra stones had collision disabled. Nanite usage was saved on both geological materials.

Check [the creek approach](../../Archive/Local/Blackpine/Phase5/Creek.png), [ridge](../../Archive/Local/Blackpine/Phase5/Ridge.png), [mill spillway](../../Archive/Local/Blackpine/Phase5/Spillway.png) and [lower bank](../../Archive/Local/Blackpine/Phase5/Lower.png). Compare [bank frame one](../../Archive/Local/Blackpine/Phase5/Bank.png) and [frame two](../../Archive/Local/Blackpine/Phase5/BankLater.png) to see the current. The second revision exposed water through low ground. The final skirt slopes down beyond each bank and the overrun is gone from both checked views. To reproduce the bank view, use camera (10200, 4900, -460) looking toward (11200, 5580, -600) in cm. Packaged performance and multiplayer visibility still need a gameplay check.

**Rebuild** using Blender 5.2 in background mode with [watershed.py](../../Tools/Blackpine/watershed.py) from the project root. This replays the original [valley seed](../../Tools/Blackpine/valley.py) and writes three FBXs and a placement manifest under Saved/Blackpine/Phase5. With the editor slot clear, run `Tools/Blackpine/Phase1.ps1 -Phase 5 -Action Apply`, then `-Action Verify`. Apply backs up the map and Wilds packages and imports FBXs newer than their packages. Verify reloads the saved map and renders nine views without the gameplay torch or rain. For a water mesh adjustment only, append `-- --water-only` to the Blender invocation. The [pre-pass map](../../Archive/Local/Blackpine/Phase5/L_Blackpine-20261213-035750-104.umap) preserves the previous playable build.

The rock and texture inputs came from Epic Games Starter Content in the installed auto_40k project at no additional cost. SM_Rock, T_Rock_Basalt_D/N, T_Rock_Slate_D, T_Ground_Gravel_D/N and T_Water_N are under Content/Blackpine/Wilds. The copied mesh uses M_Schist locally. Source copies remain untouched. Unreal Engine EULA Starter Content terms apply, including distribution as part of the packaged project and standard Unreal credits if credits are provided. The original Starter Content version is unknown. Target engine is 5.9. See the [asset notes](../Assets/Packs.md) for the installed Project Nature pack.

## Moonlit level, 13 December 2026

The [saved level](../../Content/Blackpine/Maps/L_Blackpine.umap) uses fixed manual exposure at -0.75 EV with physical camera exposure disabled. The [night pass](../../Tools/Blackpine/night.py) replaces flat vertex tint with world-projected colour and normal maps. The tint preserves the painted route and deck markings. A larger dirt mask breaks up roughness, so wet surfaces catch the work lights. Three new material packages live under `/Game/Blackpine/Materials/Night`. They use the installed Derelict Corridor concrete and corroded metal, Project Nature moss and Sci-Fi Lite grunge. See [asset notes](../Assets/Packs.md). No source pack was edited.

The mill, bridge, station and pad use amber and red inverse-square practicals, up to 340 cd, with cooler light on the archive and service exit. The [canopy pass](../../Tools/Blackpine/moon.py) uses a 1.25 lux blue key, skylight intensity 1.55, 12 angled volumetric spots and local mist behind the trees. The turn pools use 95 cd with 160 cd behind each subject. A total of 320 silhouette trees gained spruce overlays while retaining collision. Another 54 cosmetic spruces sit outside the southern entrance. Integration owns white torches and rain. The editor views exclude those effects, crew, enemies, HUD and objective lamps.

**Canopy trim.** Kept direct light intensity, shadow settings and exposure fixed. Reduced volumetric scatter on 19 canopy lights from 0.54 to 0.03 and on 12 shafts from 2.15 to 0.645. Local mist emission is 20% of the first canopy pass on all 18 banks. The [trim report](../../Archive/Local/Blackpine/Phase4/CanopyTrim.json) records all 49 changes, 42 complete Recast paths, 60 clear reveal traces, five interactions within 250 cm and seven heavy clearance checks. The shared sweep also checked four starts, six markers and 2,739 samples. The [save log](../../Archive/Local/Blackpine/Phase4/Trim-20261213-033001-328.log) records the package write. The nine editor shots and verified.json in Phase4 predate the trim. The trim changed atmospheric scattering after the first captures showed bright patches over the pad.

**Combined solo review before the three-light correction.** Compare the [earlier Breach view](../../Archive/Local/Blackpine/Phase4/Breach.png) with the [trimmed pad](../../Archive/Local/Integration/Night/Final/Pad.png) and [Matriarch fight](../../Archive/Local/Integration/Night/Final/Fight.png). The two outer halos are much fainter and the spruce silhouettes are clearer. A central blue glow remains above the Matriarch. Similar smaller glows are visible on the [ridge](../../Archive/Local/Integration/Night/Final/Ridge.png) and [creek](../../Archive/Local/Integration/Night/Final/Creek.png). The original 350 cd blue pad light and the trail lights used 0.36 volumetric scatter during these captures. The [turn subject](../../Archive/Local/Integration/Night/Final/Reveal.png) is visible in the crew torch at close range. The [mill](../../Archive/Local/Integration/Night/Final/Mill.png) and [station](../../Archive/Local/Integration/Night/Final/Station.png) retain warm reflections. These images show one solo run. The 28 m traces verify clear geometry only.

**Three-light correction.** The [saved map](../../Archive/Local/Blackpine/Phase4/Trim-20261213-033519-516.log) now has zero volumetric scattering on both trail lights (PointLight_44 and PointLight_45) and the blue pad light (PointLight_83). [Property checks](../../Archive/Local/Blackpine/Phase4/apply.json) confirmed unchanged surface intensities of 95, 95 and 350 cd and exposure of -0.75 EV. The [backup](../../Archive/Local/Blackpine/Phase4/L_Blackpine-20261213-033519-516.umap) predates these three adjustments. No new capture was requested for this correction.

The [daylight map backup](../../Archive/Local/Blackpine/Phase3/L_Blackpine-20261213-032105-881.umap) and [pre-trim backup](../../Archive/Local/Blackpine/Phase4/L_Blackpine-20261213-033001-328.umap) preserve earlier states. The first night pass was inspected in the editor and [with the player torch](../../Archive/Local/Integration/Night/First/Start.png). The lighting uses unshadowed local sources. Wet reflections depend on graphics settings. No packaged performance or visibility guarantee for every viewing angle.

## Phase 3 pacing, 13 December 2026

[Encounter director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) and [wave sheet](Encounters.md#wave-sheet) updated. The pacing pass preserves four foragers and both branch turns. Tactical groups at the mill build into a rolling defence across three flanks at Freight Pad. The four-player ceiling is 394 wave Nibblers across the mission with 32, 36, 40 then 44 nearby on the pad. Solo has a budget of 100 and a target peak of ten. Read the [test budget and constraints](Encounters.md#test-budget) before comparing kills to releases.

The [combined Win64 editor build](../../Archive/Local/Integration/Phase3/DreyEditor.log) passed after the director signature fix. Integration's [listen host and three local peers](../../Archive/Local/Integration/Phase3/Swarm/host.log) reached 32, 36, 40 and 44 nearby Nibblers at dock +15, +27, +50 and +73 s. Four ordinary specials were still active when the Matriarch spawned at +50 s. The squad completed the bonus. The final roster expired at +87 s and boarding succeeded at +93.40 s.

That run used accelerated time, an invulnerable host and scripted travel. It placed the host on the pad while teammates remained elsewhere. All living players counted for scaling. A lone runner can therefore draw squad pressure before the others arrive. The log recorded 44 total wave releases, so sustained replacement under active clearing, the 394 budget, solo difficulty, visible pop-in and rendered performance at peak still need testing. The evidence below predates this pacing change.

## Phase 2 baseline

The [saved map](../../Content/Blackpine/Maps/L_Blackpine.umap) has static navigation from Pod Hollow to Freight Pad. The eastern route now has spruce, low fog, station dishes, lab consoles, overhead pipes, suspended cables, emergency lighting and pad cargo. The cyan service exit leads south. The pad's lit trim has no collision so the Matriarch can cross it.

**Verified in UE 5.9.** A fresh editor load matched the pre-save report. All four starts, six marker locations, 2,739 route samples and 60 reveal sightlines passed. All 42 navigation queries returned complete paths, including the mill to the archive, service exit, descent, boarding, breach and wave origins. Seven heavy capsule checks passed, including a 12 m sweep from the southern marker at radius 140 cm, half-height 187 cm. The editor map check reported zero errors and warnings. These checks use static geometry and the default Recast mesh. Large agents still need a playtest around moving players and cover.

See [reload results](../../Archive/Local/Blackpine/Phase2/verified.json), [route sweeps](../../Archive/Local/Blackpine/routes.json) and [editor log](../../Archive/Local/Blackpine/Phase2/Verify-20261213-020422-970.log). Inspected views cover the [climb](../../Archive/Local/Blackpine/Phase2/Climb.png), [station gate](../../Archive/Local/Blackpine/Phase2/Gate.png), [archive](../../Archive/Local/Blackpine/Phase2/Archive.png), [service door](../../Archive/Local/Blackpine/Phase2/Service.png), [pad](../../Archive/Local/Blackpine/Phase2/Freight.png) and [southern gap](../../Archive/Local/Blackpine/Phase2/Breach.png).

**Integration.** The [server director](../../Source/Drey/Blackpine/BlackpineEncounters.cpp) reads the shared GameState and requests Nibblers and heavies. The placement data and wave counts were cross-checked offline. Master owns combined builds, playtests, objectives, heavy movement, health, networking, HUD and boarding. See [Phase 1 integration](../Archive/FirstEncounter.md) for the previous solo and four-player runs. The [Phase 2 Win64 editor build](../../Archive/Local/Integration/Phase2/DreyEditor.log) passed.

**Runtime evidence.** The [scripted solo log](../../Archive/Local/Integration/Phase2/Optional/solo.log) shows relay B then A, core pickup, docking and extraction at +91 s while the Matriarch was alive. The opening mill released 3 then 1. All eight follow-up events fired once. All seven heavies spawned, with one Matriarch at X 62000, Y 9900 at exactly +50 s. The pad events fired at +4, +27, +50 and +73 s. Four living Nibblers filled the solo cap, so the final two events added no Nibblers. The last unspent budget expired at +85 s. A [second run](../../Archive/Local/Integration/Phase2/Kill/solo.log) completed the Matriarch bonus and still started the last event at +73 s before extraction at +91 s. Both tests used scripted teleports and the God command. They verify event order and interaction access.

The [wipe run](../../Archive/Local/Integration/Phase2/Wipe/solo.log) ended at +15.90 s after only the first hold wave. All three logs had no releases after the mission ended. See the [Phase 2 host and peer results](../Campaigns/Blackpine/Valley.md) for squad play. A continuous walk and difficulty still need testing.

## Host checks

Use the editor-only host console in a Blackpine session. The table gives capsule centres in centimetres for crew index 0. Press E at the five measured positions in sequence. Each passed a static player capsule check and an unobstructed trace to its marker. The other rows trigger waves by proximity. Move other crew members separately to test regrouping and simultaneous arrivals.

| Step | Console command | Marker distance or expected event |
| --- | --- | --- |
| Relay A | `Drey.PlaceCrew 0 24700 -5100 710 0 0` | 109.5 cm |
| Relay B | `Drey.PlaceCrew 0 28900 -2400 710 0 0` | 109.5 cm |
| Climb | `Drey.PlaceCrew 0 37093 -4211 922 0 -61` | Gallnut |
| Lab approach | `Drey.PlaceCrew 0 50263 -15168 3710 0 -55` | Bulwark |
| Archive | `Drey.PlaceCrew 0 53700 -16400 3717 0 0` | 214.3 cm |
| Service door | `Drey.PlaceCrew 0 55000 -15100 3717 0 60` | Springheel |
| Dock | `Drey.PlaceCrew 0 62950 6500 819 0 0` | 140.1 cm |
| Board | `Drey.PlaceCrew 0 62000 6500 822 0 0` | 100.0 cm |

Try timing out the first switch, then complete both in either order. Allow 20 s solo, 14 s for two and 8 s for three or four players. Check the gate from both edges during the 60 s descent, including a late join. Expect attacks at +6, +24 and +42 s. Wait until the leaves settle before crossing to the climb and lab. Pick up the core and take the service door. Test dropping and recovering the core without repeating the exit wave. After docking, expect `hold`, `breach`, `siege` and `last` at +2, +30, +78 and +134 s, each within a director tick. Check one Matriarch at the southern gap, no new releases at +180 s, and boarding while she lives. In a separate run wipe the crew during the hold and check releases stop. Skipping directly to later gates should retire unfinished upstream budgets.

### Opening and split trails

For a two-player editor run use the host console on a fresh drop. Coordinates below are capsule centres in cm.

```text
Drey.PlaceCrew 0 3800 -6450 890 3 -26.565
Drey.PlaceCrew 1 7110 3218 -320 -6 28.855
Drey.PlaceCrew 0 27000 -4100 710 0 -90
Drey.PlaceCrew 1 26900 -3800 710 0 -90
```

Watch each turn before moving to the yard. Expect one Ridge turn and one Creek turn in the host log. Together on one trail expect only one. Delay the second arrival by over 12 s and check that returning cannot repeat the mill warning. Look for `Blackpine: mill released` across four pulses. Unused budget expires if players block spawn points. The warning lasts 1.5 s. Ordinary Nibbler spawns avoid players within 10 m. A delayed player on the same trail can miss that trail's reveal.

## Walkthrough

1. Start Play from a default Player Start. Four starts face +X at Pod Hollow, with 5 m between adjacent players. Look back for four pods. Follow the left wheel ruts for the high ridge and cache or the right ruts alongside the creek. Both routes end in the mill yard.
2. Find A at the northwest edge of the yard and B just south of the bridge entrance. Activate both before the timer expires. Hold the yard while the bridge descends for 60 seconds. Cross east on the lit deck and follow the slope through the broken fences to the large 09 on the building.
3. Enter through the west opening. Walk to the orange core below the examination lamp. Turn right at the far end through the cyan EXIT / PAD opening. Follow the service track downhill to the circular landing surface. The red mast is the dock.
4. Repeat along the other branch. At 5 m/s, uninterrupted walking takes roughly three minutes. Measure a full session including combat and the three-minute hold against the 12 to 15 minute target.

## Encounter data

[Encounter plan](Encounters.md) and [placement data](encounters.json) cover the two trail warnings, the shared mill wave and extraction. The JSON is an offline design and verification input. Runtime values live in the director.

## Gameplay handoff

Find the six ATargetPoint actors by Actor Tag. Coordinates are metres in Unreal axes. Multiply by 100 for centimetres.

| Tag | X, Y, Z | Purpose |
| --- | --- | --- |
| Blackpine.Relay_A | 248.08, -51, 7.28 | Yard breaker |
| Blackpine.Relay_B | 290.08, -24, 7.28 | Spillway switch |
| Blackpine.ArchiveCore | 539, -164, 37.94 | Pickup above pedestal |
| Blackpine.Beacon | 630.9, 65, 8.15 | Dock west of red mast |
| Blackpine.Matriarch | 620, 99, 8.3 | Boss approach from south |
| Blackpine.Shuttle | 620, 65, 7.22 | Touchdown centre |

The map supplies static tags and scenery. GameState handles the five interactions. The sixth marker locates the Matriarch spawn, with ground projection by the shared heavy actor. The drawbridge gate is controlled at runtime. The valley edges and river have no recovery logic.

## Reproduce and verify

Coordinate editor access with master. From the project root, run Geometry only if Saved/Blackpine/scene.json is missing. Verify captures nine views and reruns the checks without saving. Apply and Trim hash a timestamped map backup first and restore a changed map on a reported editor failure. The Phase 3 pass also writes three material packages, which the map rollback does not restore.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Blackpine/Blackpine.ps1 Geometry
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/Blackpine/Phase1.ps1 Verify -Phase 4
```

On an existing Phase 2 level run `Phase1.ps1 Apply -Phase 3` for the wet materials and night lights, then `Phase1.ps1 Apply -Phase 4` for the final canopy. The latter already includes the trim. To correct only the volumetric settings of an earlier canopy pass use `Phase1.ps1 Trim -Phase 4`. The older `Blackpine.ps1 Build` replaces generated assets and removes all four passes. Back up hand edits before full regeneration, then run Apply for phases 1 through 4 in order.

The map now references [installed packs and licences](../Assets/Packs.md). The western pass replaced 148 nearby fir stand-ins with Poly Haven firs and pines and Project Nature spruce. The eastern pass extends the spruce forest along the climb and descent. Snow patches, saplings, static fog, warm trail lighting, sawmill beams, log faces, crane, boiler, panels and pallets supplement the blockout. Simple trunk, cargo and console proxies supplement existing structures. Smaller details are visual only. Some tree bases and mill trim need closer seating on steep slopes and edges. Ground, rocks, distant trees, creek, main hall, station and pad remain blockout art. No staging or performance claim.
