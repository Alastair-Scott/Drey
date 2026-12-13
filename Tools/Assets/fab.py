"""Select only art and dependencies from the isolated Launcher project. Never save vendor packages."""
from pathlib import Path
import json
import unreal as ue
from collections import Counter

stage = Path(__file__).resolve().parents[2]/'Saved/PackImport'
batch = Path(ue.Paths.project_dir()).resolve().name
if batch != 'DreyFabStage':
    stage /= batch
registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(['/Game','/Fab','/ACLPlugin'],force_rescan=True)
assets = {str(a.package_name):str(a.asset_class_path.asset_name) for a in registry.get_assets_by_path('/Game',recursive=True)}
(stage/'fab-inventory.json').write_text(json.dumps(assets,indent=2))
def select(path, kind):
    if batch=='FactoryEnvironmentCollect' and path.startswith('/Game/Meshes/'):
        return kind=='StaticMesh' and path.split('/')[-1].removeprefix('SM_').startswith((
            'Boiler_', 'CableBox_', 'Column_', 'Concrete', 'ControlTowerStairs', 'Crane', 'Door_A_',
            'ElectricMotor', 'ElectricalPanel_', 'ElectricalSupply_Switchboard', 'FactoryFloor', 'FloorDrainage',
            'Gate', 'HeavyArch', 'HeavyPlatform', 'IndustrialPlatform', 'Ladder', 'Lamp', 'LargeRoof',
            'LargeInnerWall', 'LargeWindow', 'MetalBeam', 'MetalFarm_', 'MetalFrame_', 'MetalWall',
            'Pallet0', 'Pillar', 'Platform', 'RoofFrame', 'Sign0', 'Sign1', 'Sign2', 'Sign3', 'Stair_',
            'WallPart_', 'WireSet', 'RedButton', 'GreenButton', 'YellowButton'))
    if path.startswith('/Game/Megaplant_Library/'):
        # Try only complete trees. An unmounted PVE parent material disqualifies the entire assembly.
        return kind in ('StaticMesh','SkeletalMesh') and path.split('/')[-1].startswith('Tree_')
    if path.startswith('/Game/DerelictCorridor/Assets/'):
        return kind=='StaticMesh' and path.split('/')[-1].startswith((
            'SM_Bracket_', 'SM_Cables_', 'SM_WallFan_', 'SM_Light_', 'SM_Lightbulbs_', 'SM_CeilingVent_',
            'SM_Vent_', 'SM_WallVent_', 'SM_Switch_', 'SM_Ind_Ware_Light_Bulkhead_',
            'SM_Urb_Street_ElectricalBox_', 'SM_Urb_Road_Cabinet_', 'SM_Ind_Ware_Storage_Cabinet_',
            'SM_Ind_Ware_Storage_Shelf_', 'SM_Urb_Street_Hatch_', 'SM_Collapsed_Floor_', 'SM_Ceiling_'))
    if path.startswith('/Game/PN_interactiveSpruceForest/Meshes/'):
        # These vendor variants refer to missing Pivot Painter textures.
        return kind=='StaticMesh' and '/small/' not in path and not path.endswith('/spruce_full_03')
    if path.startswith(('/Game/Laboratory/StaticMeshes/','/Game/Sci_fi_hallway/Models/')):
        return kind=='StaticMesh'
    if path.startswith('/Game/SciFI_Lite_Assets/'):
        return kind in ('StaticMesh','MaterialInstanceConstant')
    if path.startswith(('/Game/SciFiSoldier02/','/Game/SciFiSoldier03/')):
        return '/Demo/' not in path and kind in ('SkeletalMesh','PhysicsAsset','MaterialInstanceConstant')
    if path.startswith('/Game/RetroFuturisticSoldier/'):
        if batch!='Crew' or '/Attack/' in path or path.endswith('MM_WallJump'):
            return False
        return '/DemoAssets/Materials/MI_Soldier_' in path or kind in ('SkeletalMesh','PhysicsAsset','AnimSequence','BlendSpace')
    if path.startswith('/Game/SciFiCharacter/'):
        return kind in ('SkeletalMesh','PhysicsAsset','MaterialInstanceConstant','AnimSequence','BlendSpace','AimOffsetBlendSpace')
    return False

options = ue.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=True)
todo = [k for k,v in assets.items() if select(k,v)]
# Avoid pulling in editor-only content and incomplete examples from vendor projects.
external = set()
def closure(seed):
    result = set()
    queue = [seed]
    while queue:
        path = queue.pop()
        if path in result:
            continue
        result.add(path)
        for ref in registry.get_dependencies(path,options) or []:
            name=str(ref)
            if name.startswith(('/Script/','/Engine/')):
                continue
            if name.startswith(('/Fab/','/ACLPlugin/')) and registry.get_assets_by_package_name(name):
                external.add(name)
                continue
            if name not in assets or assets[name] in ('World','Blueprint','AnimBlueprint'):
                ue.log('Skipping '+seed+' due to '+name)
                return None
            queue.append(name)
    return result

picked = {}
excluded=[]
for seed in todo:
    deps=closure(seed)
    if deps is None:
        excluded.append(seed)
    else:
        picked.update({k:assets[k] for k in deps})
(stage/'fab-excluded.json').write_text(json.dumps(excluded,indent=2))
(stage/'fab-external.json').write_text(json.dumps(sorted(external),indent=2))
ue.log('Virtual texture support '+str(ue.SystemLibrary.get_console_variable_int_value('r.VirtualTextures')))
ue.log('Selected '+str(Counter(picked.values())))
assert picked
checked={}
for path,kind in sorted(picked.items()):
    info=dict(kind=kind)
    if kind in ('StaticMesh','SkeletalMesh'):
        obj=ue.load_asset(path)
        assert obj,path
        size = obj.get_bounds().box_extent*2
        info['dimensions_cm']=[round(x,2) for x in (size.x,size.y,size.z)]
        if kind=='SkeletalMesh':
            info['skeleton']=obj.get_editor_property('skeleton').get_path_name()
            slots=obj.get_editor_property('materials')
        else:
            info['triangles']=obj.get_num_triangles(0)
            slots=obj.get_editor_property('static_materials')
        if path.endswith('/SM_cell'):
            ue.log('Cell slots '+str([(str(s.material_slot_name),str(s.get_editor_property('imported_material_slot_name'))) for s in slots]))
        info['materials']=[s.material_interface.get_path_name() if s.material_interface else None for s in slots]
    checked[path]=info
(stage/'fab-verified.json').write_text(json.dumps(checked,indent=2))
