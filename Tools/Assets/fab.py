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

# Start only from the pieces placed in Blackpine or loaded by the crew.
# Pull materials, skeletons and blend-space clips through the registry below.
def select(path):
    name = path.rsplit('/', 1)[-1]
    if batch == 'FactoryEnvironmentCollect':
        return path.startswith('/Game/Meshes/') and name in {
            'SM_Crane01', 'SM_Boiler_01', 'SM_ElectricalPanel_01', 'SM_Pallet01'}
    if batch == 'DerelictCorridorMegascans':
        if not path.startswith('/Game/DerelictCorridor/Assets/Fab/Megascans/'):
            return False
        return name in {'SM_Ind_Ware_Light_Bulkhead_Metal_Caged_01_A',
                        'SM_Ind_Ware_Light_Bulkhead_Metal_Caged_01_B'} or (
            name.startswith(('T_Ind_Floor_Concrete_16_', 'T_Ind_Sheet_Metal_Corroded_27_',
                             'T_Ind_Unf_Floor_Concrete_Dirty_02_')) and name.endswith(('_B','_N')))
    if batch == 'Crew':
        return path.startswith('/Game/RetroFuturisticSoldier/') and name in {
            'SKM_Soldier_Manny', 'BS_Idle_Walk_Run', 'MM_Fall_Loop', 'MM_Jump', 'MM_Land', 'MI_Soldier_10'}
    if path.startswith('/Game/PN_interactiveSpruceForest/'):
        return name in {'spruce_full_01_low', 'spruce_full_02_low', 'spruce_full_03_low',
                        'spruce_half_01_low', 'spruce_half_02_low', 'Moss_A'}
    if path.startswith('/Game/Laboratory/StaticMeshes/'):
        return name in {'SM_Ventilation', 'SM_control_panel', 'SM_laptop', 'SM_sensor', 'SM_switch', 'SM_wires'}
    if path.startswith('/Game/SciFI_Lite_Assets/'):
        return name in {'SM_Containers_01', 'SM_Fence_01', 'SM_GasTankHolder_01', 'SM_Pipe_Straight_3m_02',
                        'SM_Satelite_02', 'SM_Satelite_03', 'T_DirtGrungeMask_01'}
    return False

options = ue.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=True)
todo = [k for k in assets if select(k)]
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
        info['materials']=[s.material_interface.get_path_name() if s.material_interface else None for s in slots]
    checked[path]=info
(stage/'fab-verified.json').write_text(json.dumps(checked,indent=2))
