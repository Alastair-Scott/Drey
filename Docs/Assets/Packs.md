# Blackpine and Orbital asset handoff

See the [woodland additions](Forest.md) for six more CC0 sets, 31 additional packages, precise mesh bounds and terrain texture paths. The inventory below covers the original batch.

Alastair approved £0 Fab licences including eligible Personal tiers. All 16 [Fab listings](Shortlist.md) are in My Library as of 13 December 2026. No paid tiers or purchases. The original six Poly Haven sets are CC0. See the shortlist for publishers, links and highest advertised versions. Search the [mesh inventory](Meshes.csv) for exact package paths, bounds, material slot counts, LOD0 triangles for static meshes and skeletons for characters.

## Ready in Drey

Installed art from 14 Fab listings and all six Poly Haven sets. The selection totals 1,749 Unreal packages, 5.49 GB on disk, including 429 static meshes, four skeletal meshes, 83 animation sequences and one blend space. The two remaining Fab listings are staged separately.

On 13 December 2026, every installed package matched its SHA-256 receipt. A clean UE 5.9 project containing only the selected packages loaded all 1,749 assets with matching classes, zero errors and zero warnings. No unresolved package references were found in the hard and soft dependency check. This was a headless reload. Engine and script references use the engine installation. UE's Fab and ACLPlugin assets must remain available. See Saved/PackImport/selection.log and the per-batch manifests. During the earlier factory sample test the engine retried an SM5 debug wireframe shader through intermediate HLSL. The commandlet reported success and no vendor material compilation failures were logged.

Use the Content Browser at the indicated /Game paths. Native UE folders retain their original names so references remain intact. Start with a disposable test level and scale 1.0. Bounds are in centimetres, including projecting trim.

| Content | Starting points and size | Notes |
|---|---|---|
| /Game/PN_interactiveSpruceForest/Meshes | 13 spruce variants. full/high/spruce_full_01 is 10.52 m tall. Use low variants for distance. | Project Nature 5.4. Seven small trees and high full_03 have missing Pivot Painter references upstream and were skipped. No example levels or interaction blueprints. Check wind and snow dressing in location. |
| /Game/ThirdParty/PolyHaven | SM_PH_Fir_A through C and Pine_A through C are 14–20 m tall. Three saplings are 0.71–1.30 m. M_PH_snow_02 is a separate surface. | CC0. Masked two-sided twig cards. No wind or snow canopy. Fir C trunk had no UVs and uses a cylindrical wrap. |
| /Game/ThirdParty/PolyHaven | SM_PH_Pipe_01 through 08, SM_PH_Microscope | Eight pipe modules with 21 cm outside diameter and one 46 cm high microscope. No generated collision or LOD chain on Blender imports. |
| /Game/ThirdParty/Fab/Sawmill | SM_QX_LogWall_01 is 3.36 m wide. WoodBeam_01 and 02 are 1.5 and 2 m. MetalBeam_01 through 03 give a 1 m and two 3 m sections. | Three Quixel medium glTF sets. One near-collinear triangle under 1 square millimetre was removed from the shorter wood beam. |
| /Game/ThirdParty/Fab/FactoryProps | 15 pieces including two 1.725 m pillar drills and a damaged 2.30 m variant, time clock and card rack, high bay lamp, hook, carts, safety board, pallet and anvil. | AssetsFactory v1.0 GLB. Use floor, wall or ceiling pivots as appropriate. Lamp has an emissive texture. Add an actual light separately. |
| /Game/Meshes | SM_IndustrialPlatform01 is 700 x 300 x 72. SM_ElectricalPanel_01 is 106 x 55 x 159. SM_Boiler_01 is 5.34 m tall. Crane/SM_Crane01 spans 26.89 m. | Factory Environment Collection 5.6. 177 meshes with dependencies under /Game/Materials and /Game/Textures. No truck line logic or example maps. |
| /Game/DerelictCorridor/Assets | 55 meshes including cables, vents, utility boxes, lamps, switches, service cabinets and damaged ceiling sections. | Quixel sample. 145 packages plus 13 stock /Fab references, including M_MS_Base_VT. UE 5.9 staging reported virtual texture support enabled. Check these materials during cook. |
| /Game/Laboratory/StaticMeshes | 108 meshes including SM_control_panel, SM_switch, SM_laptop, SM_sensor, SM_rotor, SM_reactor_room, SM_gates, SM_wires and SM_petri_dish | ARK.KRA 5.5, Personal. The delivered static mesh folder contains one fewer than the advertised 109. SM_cell has an empty first material slot named 3 in the vendor asset. Set an override on the placed component before use. |
| /Game/Sci_fi_hallway/Models | 19 modules. SM_Doorway_01 measures 341 × 90 × 332. SM_floor_tile_01 is 106 cm square. Both SM_Comm_Terminal variants are 333 cm tall. | Apoc 5.6. The floor, wall and doorway bounds do not imply a common snap grid. Check seams and pivots before repeating. |
| /Game/SciFI_Lite_Assets/StaticMeshes | SM_Door_Frame_01 is 787 x 84 x 565. SM_WorkStation_01 is 115 x 76 x 276. Includes a bench, tanks, pipes, two doors, containers and satellite parts. | Lumax Studio 5.7. All 18 meshes. Seven optional dirt instances refer to missing SciFiContainers materials and were omitted. No dedicated galaxy table. |
| /Game/RetroFuturisticSoldier/Meshes | SKM_Soldier_Manny, 182 cm tall. 16 presets in DemoAssets/Materials plus the player material. 21 unarmed clips and BS_Idle_Walk_Run. | Red Mallet Studio 5.8. Preview references on the skeleton and 16 locomotion clips now point to the included soldier. Omitted attacks and wall jump with missing source sequence links. Uses UE's stock ACLPlugin. |
| /Game/SciFiSoldier02/Meshes and /Game/SciFiSoldier03/Meshes | SK_SciFiSoldier02 is 183.58 cm tall and SK_SciFiSoldier03 is 183.06 cm tall. | RAISOR 4096 5.2 Personal. Separate UE4 skeleton assets, physics, five and six sets of material instances respectively. No demo assets. |
| /Game/SciFiCharacter/Meshes | SK_SciFiCharacter, 185 cm tall, UE4_Mannequin_Skeleton, physics, three material regions | RAISOR 4096 5.2 Personal. The delivered pack has 62 AnimSequence assets despite the catalogue description. Check poses, retargeting and weapon-free locomotion separately. |

No Drey map, build rule, plugin setting, player pawn or gameplay change. These are reusable assets. They have not been placed, playtested or cooked for Windows. Check collision, physics and LODs before placement. Verify the final maps in the packaged game.

## Staged separately

Quixel Norway Spruce and Baltic Pine both downloaded to DreyFabStage under Megaplant_Library. Both complete tree assemblies use ProceduralVegetation and DynamicWind. Their foliage instances depend on /ProceduralVegetationEditor/SampleAssets/Materials/MasterMaterials/MA_Foliage_Trees. Keep these private in staging for a separate conversion or an experimental branch. No experimental settings enabled in Drey.

## Acquisition and rebuild

- Fab Standard, no attribution required. Keep source packages and working projects private. Distribute only as part of the packaged game under the [Fab licence](https://www.fab.com/eula). The laboratory and three RAISOR models use the free Personal option. All others offered Free directly. The AssetsFactory GLB archive also includes its Asset License v2.0, which permits use in finished games, requests no mandatory credit and forbids distributing easily extractable assets. Keep raw sources private and protect cooked content in distribution.
- Poly Haven [CC0](https://polyhaven.com/license). Rob Tuytel and Rico Cilliers made the conifers, Rob Tuytel the snow, Jorge Camacho the pipes and Lukas Walzer the microscope. Each folder under [Assets/ThirdParty/PolyHaven](../../Assets/ThirdParty/PolyHaven/) includes source.json with provenance, source links and verified hashes.
- Epic Launcher discovered the content-only DreyFabStage under Documents/Unreal Projects. In Unreal Engine Library refresh the Fab Library, use Add to Project, Show all projects, choose DreyFabStage, and pick the closest supported version via the red version number. Create separate projects for full samples. For the three Quixel sawmill sets select original GLTF, Medium and Download only.
- [Tools/Assets](../../Tools/Assets/) uses the isolated 5.9 Python commandlet. The installer checks destination conflicts and SHA-256 before and after copying. Inspect the verified manifests, omitted dependencies and commandlet log for each batch before installing. Use fresh scratch projects when changing import options. The intermediate files, logs and machine-specific manifests are under Saved/PackImport.

From the project root, in PowerShell with Python 3.12, Blender 5.2, Node 24, meshoptimizer 1.3 and UE 5.9 installed, the CC0 rebuild is

~~~powershell
npm.cmd install --prefix Saved/Brood meshoptimizer@1.3.0
node Tools/Assets/prepare.mjs fir_tree_01 fir_sapling pine_tree_01 modular_industrial_pipes_01 industrial_microscope
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --python-exit-code 1 --python Tools/Assets/export.py
./Tools/Assets/stage.ps1 -Project Sprigs
./Tools/Assets/stage.ps1 -Project Sprigs -Script verify
~~~

The 77 saved CC0 packages passed an independent reload, bounding-box and material-slot checks, colour space, mask and two-sided checks. The importer uses diffuse sRGB, packed linear AO/roughness/metallic and DirectX normals. The 18 meshes retain the source proportions. The mesh reducer bakes texture transforms and removes duplicate two-sided foliage faces and slivers.

For the Quixel pieces and AssetsFactory props, choose the original glTF medium sets and Free Factory Props Sample GLB respectively in Epic Launcher. The scripts use the default FabLibrary VaultCache. Run in PowerShell from the project root.

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python Tools/Assets/sawmill.py
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python Tools/Assets/props.py
foreach ($pack in 'Sawmill','FactoryProps') {
    $env:DREY_IMPORT = $pack
    ./Tools/Assets/stage.ps1 -Project QuixelBeam
    ./Tools/Assets/stage.ps1 -Project QuixelBeam -Script verify
}
Remove-Item Env:DREY_IMPORT
~~~

The Blender imports use UE normal conversion by flipping the green channel of the glTF maps. The sawmill maps contain ambient occlusion, roughness and metallic. The workshop maps supply only roughness and metallic. The importer keeps the five glass or clear plastic slots separate and multiplies the lamp emission by the source factor of 2.5.

For native packs run ./Tools/Assets/stage.ps1 -Project DreyFabStage -Script fab. For individual sample projects use ./Tools/Assets/sample.ps1 -Project DerelictCorridorMegascans or FactoryEnvironmentCollect. The selection starts at art assets, follows hard and soft package dependencies and skips incomplete selections and examples. The checks load meshes, measure bounds, list material slots and inspect skeleton references. The tool reads these assets without resaving them.

The Red Mallet soldier uses a separate copy to preserve the vendor files. Run the following from the project root. The preview repair checks that the missing mannequin links are soft references before redirecting them. The final check uses a new UE process with only the installed selection and no renderer. Recreate the disposable sample content copies with sample.ps1 and the final test copy with inventory.py --stage. The original Epic samples and staging project remain under Documents/Unreal Projects.

~~~powershell
$stage = 'Saved/PackImport'
$native = "$HOME/Documents/Unreal Projects/DreyFabStage/Content"
robocopy "$native/RetroFuturisticSoldier" "$stage/Crew/Content/RetroFuturisticSoldier" '*.uasset' /S /R:1 /W:1
if ($LASTEXITCODE -ge 8) { throw 'Crew copy failed' }
./Tools/Assets/stage.ps1 -Project Crew -Script crew
./Tools/Assets/stage.ps1 -Project Crew -Script fab
~~~

After reviewing each successful batch, install the selection. Rebuilding UE imports may change package bytes. The installer stops on any mismatch instead of overwriting work.

~~~powershell
python Tools/Assets/install.py "$stage/Sprigs/Content" verified
python Tools/Assets/install.py "$stage/QuixelBeam/Content" Sawmill/verified
python Tools/Assets/install.py "$stage/QuixelBeam/Content" FactoryProps/verified
python Tools/Assets/install.py "$stage/DerelictCorridorMegascans/Content" DerelictCorridorMegascans/fab-verified
python Tools/Assets/install.py "$stage/FactoryEnvironmentCollect/Content" FactoryEnvironmentCollect/fab-verified
python Tools/Assets/install.py "$stage/Crew/Content" Crew/fab-verified
python Tools/Assets/install.py "$native" fab-verified
python Tools/Assets/inventory.py --stage
./Tools/Assets/stage.ps1 -Project Selection -Script selection
~~~
